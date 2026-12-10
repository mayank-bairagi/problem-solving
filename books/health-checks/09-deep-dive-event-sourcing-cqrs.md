# Chapter 9 — Deep Dive: Event Sourcing and CQRS

Part I explained why Checkwell event-sources its checks and how the pieces fit together. This chapter goes back over the same ground at interview depth: the choices an experienced panel will push on, the failure modes they have seen, and the follow-up questions they ask once you have given the textbook answer.

## The technology in one page

**Event sourcing** stores every change to an entity as an immutable event in an append-only **stream**, one stream per aggregate. Current state is a left fold of the stream. Writes are decided by a pure function over that state and appended with a concurrency check.

**CQRS** separates the model you write to from the models you read from. Read models (**projections**) are built by consuming events in order and are disposable: they can always be rebuilt from the events.

What it promises:

- A complete, ordered history that is the source of truth, not a side table.
- State at any past moment, by folding up to that point.
- New read models from old data, by replay.
- Natural integration: other systems consume the same events.

What it does not promise:

- **Consistency between write and read sides.** Read models lag. You design for it.
- **Easy schema change.** Events outlive code. Versioning is a permanent cost.
- **Cross-aggregate transactions.** One append changes one stream. Anything wider is a saga.
- **Deletion.** Immutability and the right to be forgotten conflict, and you must design for both.
- **A fit for everything.** CRUD data with no meaningful history (user settings, reference data) gains nothing from it.

## Topic 1: where to keep events

![Four places to keep events](diagrams/09-stores.svg)

There are four common choices:

- **A relational table** (Postgres, as in Chapter 3). One table, `UNIQUE (stream_id, version)` for concurrency, a global position for subscriptions. Cheap, transactional with read models in the same database, familiar to everyone. You build subscriptions, and you must handle the commit-order gap (Chapter 4). Libraries exist that do much of this: Marten on .NET, Axon Framework's JDBC store on the JVM, and several smaller ones.
- **KurrentDB** (named EventStoreDB until a November 2024 rebrand; the first release under the new name was 25.0). A database built for event sourcing. Appends take an expected revision. Streams are first-class, with per-stream metadata such as maximum age or count. It offers **catch-up subscriptions** (the client tracks its own position, like Chapter 4's projector) and **persistent subscriptions** (the server tracks positions for a group of competing consumers). There is also a global `$all` stream for reading everything in order.
- **Akka Persistence.** An actor per entity (`EventSourcedBehavior`), with events written to a pluggable **journal** (JDBC, R2DBC on Postgres, Cassandra and others). Every event gets a sequence number per **persistence id**, and the journal rejects duplicates. Akka Cluster Sharding keeps one live actor per entity across the cluster. **Akka Projections** builds read models from the journal, using tags or slices to split the work. Two ecosystem facts are worth knowing: Akka moved to the Business Source Licence in 2022, and **Apache Pekko** is the open-source fork of the last Apache-licensed version. And **Lagom**, the microservice framework built on Akka Persistence, reached end of life on 1 July 2024.
- **Kafka on its own.** Tempting, because the events are already there. It is a poor event store, for three reasons that interviewers expect you to know.

**What interviewers probe**

- *"Why not use Kafka as the event store?"* No conditional append per key: you cannot say "append to C-81 only if it is at version 5," so you lose optimistic concurrency. Reading one entity's history means scanning a partition shared with thousands of others. Compaction keeps only the latest record per key, which is the opposite of what an event store needs. Kafka is excellent for **distributing** events after they are decided. The usual design is an event store plus a relay to Kafka (Chapter 4's outbox).
- *"When would you move off Postgres?"* When writes reach a rate where serialising appends or index maintenance hurts, when many independent subscribers poll the same table, or when the team spends more time on subscription plumbing than on the domain. Not before there is evidence; record the trigger in an ADR.
- *"Would you start a new project on Lagom today?"* No. It is end of life and no longer receives security patches. The patterns it taught (persistent entities, read-side processors) carry over to Akka or Pekko directly, or to a plain library over Postgres.

## Topic 2: designing streams and events

The hardest part of event sourcing is not storage. It is choosing what an event is.

- **One stream per aggregate instance.** `check-C-81`, not `checks`. The stream is the consistency boundary from Chapter 2.
- **Events are domain facts, in the past tense, in the domain's language.** `ReviewOutcomeRecorded`, not `CheckUpdated` and not `StatusChangedTo4`. A CRUD-shaped event (`FieldXChanged`) records *what* changed but not *why*, and the why is what the audit needs.
- **One event per decision, not per field.** If a clinician overrides a risk with a reason, that is one `ReviewOutcomeRecorded {risk, reason, reviewer}`, not three events.
- **Include what the decision depended on.** `AnalysisCompleted` carries the model version and the thresholds used. Without them, you cannot later explain why HIGH was HIGH.
- **Metadata on every event**: event id, correlation id, causation id, actor, recorded time, schema version.
- **Domain events stay inside; integration events go out.** Chapter 4's rule. Internal events can be detailed and change with the model. Published events are small, stable and versioned like an API.

**Fat or thin integration events?** A **thin** event (`ResultReady {checkId, version}`) forces consumers to call back for details, which couples them at runtime. A **fat** event (`ResultReady` with the full result) lets consumers work alone, but every field becomes part of your public contract. The middle ground most teams land on: include what consumers need to act, and nothing they would only need to display.

**What interviewers probe**

- *"How do you decide event granularity?"* By decisions and invariants. An event records one decision the aggregate made. If two pieces of data always change together for one reason, one event. If they can change independently, separate events.
- *"What is the most common mistake?"* Events that mirror database columns. They look fine for a month, then nobody can answer why anything happened, and every schema change becomes an event version.
- *"Should events carry the whole state?"* No. That is a snapshot pretending to be an event, and it hides which part changed and why.

## Topic 3: consistency on the write side

Two strategies, from Chapter 3, now in more depth.

**Optimistic concurrency.** Load, decide, append with the expected version, retry on conflict. Stateless servers, any node can handle any command. Works well while conflicts on one stream are rare.

**Single writer.** Route every command for an entity to one owner that handles them one at a time.

![Single writer per entity, with the journal as the safety net](diagrams/09-single-writer.svg)

In Akka, Cluster Sharding hashes the entity id to a shard and keeps each shard on one node. The entity actor keeps state in memory, so commands do not reload the stream. It looks like this:

```scala
EventSourcedBehavior[Command, Event, CheckState](
  persistenceId = PersistenceId("Check", checkId),
  emptyState = CheckState.empty,
  commandHandler = (state, cmd) => decide(state, cmd) match {
    case Right(Nil)    => Effect.reply(cmd.replyTo)(Accepted)          // idempotent no-op
    case Right(events) => Effect.persist(events).thenReply(cmd.replyTo)(_ => Accepted)
    case Left(reason)  => Effect.reply(cmd.replyTo)(Rejected(reason))
  },
  eventHandler = (state, event) => state.evolve(event)
).withRetention(RetentionCriteria.snapshotEvery(numberOfEvents = 100, keepNSnapshots = 2))
```

Note that `decide` and `evolve` are the same pure functions as in Chapter 3. The framework only changes where they run.

Single writer is not a guarantee. During a network partition, or a slow failover, two nodes can briefly both believe they own C-81. Akka's split-brain resolver exists to end that state quickly, but the last line of defence is the journal: both copies will try to write the same sequence number, and the unique constraint rejects one. **Single writer makes conflicts rare. The storage constraint makes them harmless.**

**Idempotent commands.** Retries from clients and workflows (Chapter 5) mean the same command can arrive twice. Two techniques: make `decide` return no events when the command's effect already holds (the `Right(Nil)` case), or keep recent command ids in the aggregate state and ignore repeats. The first is better when it applies, because it needs no extra state.

**What interviewers probe**

- *"Optimistic or single writer: which do you prefer?"* Optimistic for low-contention aggregates and stateless deployments. Single writer when an entity receives many commands in a short time, when loading the stream per command is too slow, or when you are already running an actor cluster. Either way, keep the unique constraint.
- *"What happens to in-memory state if the actor's node dies?"* Nothing is lost: the state is rebuilt from the journal (or a snapshot plus the tail) when the entity starts on another node. Only commands in flight need retrying, which is why commands are idempotent.
- *"How do you handle a hot aggregate?"* Usually by redrawing it. A hot aggregate means an invariant is drawn too wide. If it is truly one invariant, single writer with in-memory state and batching of persisted events.

## Topic 4: versioning and serialisation

Chapter 3 introduced the four tools (optional field, upcaster, new event type, copy-transform). The operational discipline matters as much as the tools.

![Every event version ever written stays readable](diagrams/09-golden.svg)

- **Serialisation format.** JSON is readable and forgiving; nothing checks it. Avro or Protobuf enforce compatibility rules and are compact, at the cost of schema tooling. Either works. What does not work is Java serialisation of classes, because a class rename breaks every stored event. Store a **schema version** with every event regardless.
- **Upcasters as a chain.** Each upcaster lifts one version by one step. Reading v1 runs v1→v2→v3. The domain code only knows the latest version.

  ```scala
  val steps: Map[(String, Int), Json => Json] = Map(
    ("AnalysisCompleted", 1) -> addField("model", "unknown-pre-v3"),
    ("AnalysisCompleted", 2) -> renameRiskToLevel(scale = 3)
  )
  def upcast(t: String, v: Int, j: Json): Json =
    steps.get((t, v)).fold(j)(f => upcast(t, v + 1, f(j)))
  ```
- **Event type names are data.** Store a stable type name (`check.analysis-completed`), not a class name. Renaming a class must not change the stored name.
- **Golden files.** CI keeps one real stored sample of every version of every event type and checks it still deserialises and upcasts. A golden file is deleted only when no event of that version exists anywhere, which you check by query.

**What interviewers probe**

- *"An event's meaning changed. Do you upcast?"* No. Upcasting is for shape. A new meaning is a new fact, so a new event type, and `evolve` handles both. Upcasting a meaning change silently rewrites history.
- *"When would you copy and transform a whole stream?"* Rarely: when old versions have become so numerous that the upcaster chain is a maintenance burden, or a bug wrote wrong events that must be corrected. Write the new stream, validate it against the old, keep the old, and record the migration as evidence.
- *"How do you fix an event that was written wrong?"* You do not edit it. You append a **compensating** or **correcting** event (`AnalysisCorrected`) that records the fix and its reason. History shows both.

## Topic 5: snapshots and long-lived streams

Snapshots (Chapter 3) are a cache. Two more ideas matter at depth.

**When to snapshot.** Measure stream length and load time first. A common policy is every N events (Akka's `snapshotEvery`), taken after the events are persisted. Keep a couple of old snapshots, version them by state schema, and discard them on schema change. A snapshot failure must never fail a command.

**Closing the books.** Some entities live for years: a clinician's workload, a subscription, an account balance. Rather than snapshot an ever-growing stream, split it by period.

![Long-lived entity? Close the books and start a new stream](diagrams/09-close-books.svg)

At month end, the aggregate appends a closing event with the summary the next period needs (open reviews, running totals), and a new stream starts from that summary. Replays stay short, old streams can be archived to cheaper storage, and the domain often gains something real: a month-end that clinicians and finance already think in.

**What interviewers probe**

- *"Snapshots or closing the books?"* Snapshots are a technical cache, invisible to the domain. Closing the books is a domain event that the business recognises. Prefer closing the books when the domain has natural periods. Use snapshots when it does not.
- *"Can you delete events after a snapshot?"* Technically yes (Akka can delete events older than a retained snapshot). In an audited domain, usually no: the events are the record. Archive them instead.

## Topic 6: projections at scale

Chapter 4 covered one projector with one checkpoint. Real systems need more.

**Catch-up and live.** A projector starts from its checkpoint, reads history as fast as it can (**catch-up**), and then follows new events as they arrive (**live**). The switch must be seamless: no gap, no duplicate. Most libraries handle this. Home-grown ones often get it wrong at exactly the moment of switching.

**Parallelism without losing order.**

![Scaling a projection without losing per-check order](diagrams/09-parallel.svg)

Order matters within a stream, rarely across streams. So partition the work by stream id: worker *n* handles streams whose hash modulo the worker count is *n*. Each worker has its own checkpoint. Akka Projections calls the partitions **slices**; Kafka does the same with partitions keyed by aggregate id. Changing the worker count is a rebalance, so do it deliberately, not by autoscaling.

**Exactly-once effect.** If the read model and the checkpoint live in the same database, write both in one transaction. Otherwise, at-least-once plus idempotent writes (rows carry the last applied version).

**Poison events.** An event that a projector cannot handle (a bug, an unexpected shape) stops the projection. Options: retry with backoff, then **park** the event in a dead-letter table and continue, or stop and alert. For a safety-relevant projection like the clinician queue, **stop and alert**: skipping an event silently is how a HIGH check goes missing. For an analytics projection, parking is fine.

**What interviewers probe**

- *"How do you know a projection is healthy?"* Lag (time since the newest processed event's timestamp, and position difference), error count, and, for important views, a reconciliation check against the event store (Chapter 4).
- *"A rebuild takes eight hours. What do you do?"* Bulk mode for catch-up (batch writes, disable per-event side effects, build indexes after loading), parallel workers by stream hash, and start from a read-model snapshot taken at a known position instead of from zero.
- *"Should projectors call other services?"* Avoid it. A projection that calls out is slow to rebuild and not repeatable. If it needs other data, project that data too, or enrich the event at write time.

## Topic 7: privacy, deletion and retention

Immutability meets the right to erasure. There are three tools, best used together.

![Crypto-shredding: erase by destroying a key](diagrams/09-crypto-shred.svg)

- **Keep personal data out of events.** Events carry a pseudonym (Chapter 2). Names and contact details live in a separate, mutable store. Most erasure then becomes an ordinary delete in that store.
- **Crypto-shredding** for personal data that must be in events (free-text clinical notes, for example). Encrypt those fields with a per-subject key held in a key store. To erase, delete the key. The events stay, and the encrypted fields become unreadable. The catch: backups of the key store must follow the same deletion policy, or the key comes back from a restore.
- **Stream deletion** where the store supports it. KurrentDB can soft-delete or hard-delete (tombstone) a stream and reclaims disk during scavenging. Projections must handle a deleted stream, and audit requirements may forbid it.

The real difficulty is not technical. Health records often have **retention obligations**: they must be kept for a minimum period. A user's erasure request can conflict with them. The engineering job is to make both answers possible and let the clinical, legal and privacy leads decide per data category: what is erased, what is anonymised, what is retained and why.

**What interviewers probe**

- *"How does GDPR's right to erasure work with event sourcing?"* Design so that personal data is either outside the events or encrypted per subject. Erasure deletes the external record and the key. What remains is anonymous. Then confirm backups, read models, logs and analytics copies follow the same policy, because those are where erased data usually survives.
- *"Is crypto-shredding really deletion?"* It is accepted practice when keys are managed properly, but treat it as a decision with the privacy lead, not an engineering assumption. And it only covers fields that were encrypted from the start.

## Topic 8: testing and operating

**Tests.**

- **Given / when / then** on `decide`: given past events, when a command, then new events or a rejection. Pure, fast, readable by clinicians. Tag each with its requirement (Chapter 6).
- **Property tests** on `evolve`: for any valid sequence of events, it never throws and certain invariants hold (for example, "released implies reviewed if HIGH").
- **Golden files** for every event version (Topic 4).
- **Projection tests**: feed events, assert rows. Include replays of the same event (idempotency) and out-of-order streams.
- **Replay in CI**: periodically rebuild key projections from an anonymised copy of production events and compare with the live views.

**Operations.**

- Monitor append latency, conflict rate (a rising rate means an aggregate is drawn too wide), projection lag, parked events, store size growth.
- Plan for growth: archive closed streams, partition the events table by time if it gets large, keep the `global_position` index lean.
- Back up the event store like the crown jewels it is. Read models can be rebuilt. Events cannot.

## Rapid-fire questions

1. **Event vs command?** A command can be refused; an event already happened.
2. **What does `evolve` do with an odd old event?** Applies it. It never decides.
3. **Source of the audit trail?** The events and their metadata. Not a separate table.
4. **Global order across all streams?** Available in most stores, rarely needed by the domain; per-stream order is what correctness depends on.
5. **What makes a read model safe to delete?** It holds nothing that is not in the events.
6. **Eventual consistency window at Checkwell?** Typically under a second; the UI waits for a version where it matters.
7. **Two events for one command?** Fine, in one atomic append.
8. **Event sourcing without CQRS?** Possible for tiny systems; in practice almost every event-sourced system needs read models.
9. **CQRS without event sourcing?** Common: read models fed by change data capture or the outbox from a normal database.
10. **Why not store the state too?** Then you have two sources of truth again. Snapshots are a cache, clearly marked as one.
11. **Where do invariants across aggregates go?** In a saga or process manager, with compensation; or redraw the aggregate.
12. **Event id vs stream version?** The id is globally unique (for deduplication downstream); the version orders events within a stream (for concurrency).
13. **What breaks first as volume grows?** Usually projections and rebuild time, not appends.
14. **Fix a wrong event?** Append a correcting event. Never edit.
15. **Biggest hidden cost?** Event schema evolution, for ever.

## At Checkwell

| Choice | Setting at Checkwell | Why |
|---|---|---|
| Event store | One Postgres table, `UNIQUE (stream_id, version)` | Volume is low; transactions with read models; team knows Postgres |
| Concurrency | Optimistic, expected version | Stateless servers; small aggregates; conflicts rare |
| Ordering for subscribers | Appends serialised with an advisory lock; transaction-id watermark documented | Avoids the commit-order gap (Chapter 4) |
| Snapshots | None for checks; per-month streams for clinician workload | Checks have about 8 events; workload is long-lived |
| Serialisation | JSON with stored type name and schema version; upcaster chain; golden files in CI | Readable, auditable; compatibility checked by tests |
| Projections | Same database, view + checkpoint in one transaction; stop-and-alert for the clinician queue | Exactly-once effect; never skip a safety-relevant event |
| Integration | Subscription relays small `ResultReady` events; Kafka only if subscribers exceed ten (ADR-031) | Outbox without dual writes |
| Personal data | Pseudonyms in events; per-subject keys for free-text notes; key backups follow deletion policy | Erasure without rewriting history |

## In Kleppmann's book

| Topic | Where in *Designing Data-Intensive Applications* (1st ed.) |
|---|---|
| Event sourcing, commands and events | Ch. 11, "Databases and Streams": "Event Sourcing" |
| State as a fold over immutable events; several views from one log | Ch. 11, "State, Streams, and Immutability" |
| Concurrency control and limits of immutability (deletion) | Ch. 11, "State, Streams, and Immutability": "Concurrency control", "Limitations of immutability" |
| Logs as storage; append-only files and compaction | Ch. 3, "Data Structures That Power Your Database"; Ch. 11, "Change Data Capture" ("Log compaction") |
| Partitioned logs and per-partition ordering | Ch. 11, "Transmitting Event Streams": "Partitioned Logs" |
| Schema evolution and serialisation formats | Ch. 4, "Formats for Encoding Data" |
| Rebuilding derived views | Ch. 12, "Batch and Stream Processing": "Reprocessing data for application evolution" |
| Exactly-once effect, idempotence | Ch. 11, "Processing Streams": "Fault Tolerance" |
| Single owner per key, fencing a stale owner | Ch. 8, "The Truth Is Defined by the Majority": "The leader and the lock", "Fencing tokens" |
| Privacy and erasure | Ch. 12, "Doing the Right Thing": "Privacy and Tracking" |
