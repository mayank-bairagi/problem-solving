# Chapter 3 — Remembering Every Change

## The story

Chapter 1 made a promise: store every fact about a check, in order, and never change it. Chapter 2 drew a border around the Check aggregate and its one rule. Now the promise has to survive a real Saturday.

At 11:39:58, Dr Rao signs her review of Asha's check: MEDIUM. At 11:40:00, two seconds later, a timer fires. Its job is to escalate any HIGH check that has waited more than two hours for review to the on-call doctor. Both pieces of code read check C-81 at the same moment. Both see "awaiting review". The review code records the outcome and releases MEDIUM. The timer code records an escalation and pages the on-call doctor, who opens a check that is already finished and, unsure what happened, calls Asha.

Nothing was lost. Something was *added* that should never have been added, because two writers made decisions from the same old picture of the check.

This chapter is about how an event store works: how a command becomes events, how current state is rebuilt, how two writers are kept from stepping on each other, and how you change events that you have promised never to change.

## Idea 1: commands ask, events tell

There are two kinds of messages in an event-sourced system, and the difference matters.

- A **command** is a request: `ReleaseResult`, `RecordReviewOutcome`, `Escalate`. It is in the imperative. It **can be refused**.
- An **event** is a fact: `ResultReleased`, `ReviewOutcomeRecorded`, `CheckEscalated`. It is in the past tense. It **cannot be refused**, because it has already happened.

Handling one command always goes the same way:

![Handling one command](diagrams/03-command-flow.svg)

1. **Load** all events of the stream (for Checkwell, one stream per check: `C-81`).
2. **Replay** them to get the current state.
3. **Decide**: given this state, is the command allowed? If yes, which new events does it produce? If no, reject it with a reason.
4. **Append** the new events to the stream.

All the business rules live in step 3. That step is a pure function: state and command in, events (or a rejection) out. No database, no clock, no network. That is why event-sourced domains are pleasant to test: *given* these past events, *when* this command arrives, *then* expect these new events. A test for the release rule reads like the rule itself.

```scala
def decide(s: CheckState, c: Command): Either[Rejection, List[Event]] = c match
  case ReleaseResult(at) =>
    if s.released then Right(Nil)                               // already done: no-op
    else if s.modelRisk == High && s.reviewOutcome.isEmpty then Left(ReviewMissing)
    else Right(List(ResultReleased(s.finalRisk, wordingVersion, at)))
  case Escalate(at) =>
    if s.reviewOutcome.isDefined || s.released then Right(Nil)   // too late: nothing to do
    else Right(List(CheckEscalated(at)))
```

Notice the two `Right(Nil)` lines. Releasing an already-released check, or escalating an already-reviewed one, is not an error. It is a no-op. That makes retries safe, which Chapters 4 and 5 rely on.

## Idea 2: current state is a fold

Step 2, replay, is the heart of event sourcing. Start from an empty state, then apply each event in order. Each event moves the state one step.

![Current state is a left fold over the events](diagrams/03-replay.svg)

In functional terms this is a **left fold**: `events.foldLeft(Empty)(evolve)`. The `evolve` function must follow one strict rule: **it never refuses and never decides.** The event already happened. If an old event looks strange by today's rules, `evolve` still applies it. All judgment belongs in `decide`, and only for new commands.

Why so strict? Because replay must give the same state every time, today and in three years. If `evolve` checked today's rules, a rule change would make old checks impossible to load. If it read the clock or called a service, two replays could disagree. And "what was the state of this check at 11:35?" is answered by folding only the events up to 11:35. That question, **time travel**, comes free, as long as `evolve` stays pure.

## Idea 3: two writers, one stream

Back to Saturday. Both the review code and the timer loaded C-81 at version 5, decided, and appended. The fix is to make the append itself conditional.

![Optimistic concurrency with an expected version](diagrams/03-concurrency.svg)

Every append says: **"add these events, *expecting* the stream to be at version 5."** The store accepts the first append and moves the stream to version 6. The second append also expects 5, finds 6, and is rejected with a conflict. The timer then does the only sensible thing: reload, replay (now the state shows a review outcome), and decide again. `decide` returns `Nil`. Nobody is paged.

This is **optimistic concurrency**. No lock is held while anyone is deciding. Conflicts are detected at the moment of writing, and the loser retries with fresh state. It works well when conflicts on one stream are rare, which is exactly what small aggregates (Chapter 2) give you.

The alternative is a **single writer**: make sure only one piece of code at a time can ever handle commands for C-81. Actor frameworks such as Akka (with Cluster Sharding) do this by routing every command for one entity to one actor in the cluster, which handles them one at a time. Conflicts within the cluster become rare, but you still want the expected-version check in the store as a safety net, because during a network split or a slow failover two copies of the actor can briefly exist.

## Idea 4: the event store is just a table

You do not need a special product to start. At Checkwell's volume, an event store is one Postgres table.

![An event store can be one Postgres table](diagrams/03-event-table.svg)

```sql
CREATE TABLE events (
  global_position BIGSERIAL PRIMARY KEY,
  stream_id   TEXT NOT NULL,
  version     INT  NOT NULL,
  type        TEXT NOT NULL,
  data        JSONB NOT NULL,
  metadata    JSONB NOT NULL,
  recorded_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  UNIQUE (stream_id, version)
);
```

The `UNIQUE (stream_id, version)` constraint *is* the optimistic concurrency check. The command handler computes the next version (expected + 1) and inserts. If someone else already wrote that version, the insert fails, and that failure is the conflict.

Three columns deserve attention:

- **`metadata`** is where the audit lives: the actor (system, user, Dr Rao), a **correlation id** shared by everything that happened in one check, a **causation id** pointing at the event that caused this one, the model version, the wording version. Chapter 1's question, *"why did we tell her this?"*, is answered by following causation ids backwards.
- **`global_position`** gives one order across *all* streams, so readers can say "I have processed everything up to 1048" (Chapter 4). There is a trap here: in Postgres a sequence number is handed out when the insert happens, not when the transaction commits. Event 1048 can become visible before 1047. A reader that jumps past 1047 may never see it. Chapter 4 shows how to handle this.
- **`recorded_at`** is the server's time. The phone's time belongs in `data` as `occurred_at` (Chapter 2).

When would you use a dedicated event store instead, such as EventStoreDB, or Akka Persistence over Cassandra? When you need very high write rates, built-in subscriptions, or streams spread across many machines. Chapter 9 compares them. For a startup at one check every few seconds, Postgres is cheaper, familiar to everyone, and gives you transactions with your other tables.

## Idea 5: snapshots are a shortcut, not the truth

If a stream had thousands of events, replaying it on every command would be slow. A **snapshot** saves the state at some version, so the next load reads the snapshot and replays only the events after it.

![Snapshots: a shortcut, never the truth](diagrams/03-snapshot.svg)

Three rules:

- **A snapshot is a cache.** Delete every snapshot and nothing is lost: replay rebuilds them. It is never the source of truth and never appears in the audit.
- **A snapshot records the schema of the state.** When the state class changes shape, old snapshots are thrown away and rebuilt, not migrated.
- **Most aggregates do not need one.** A Checkwell check has about eight events and is finished within hours. Replaying eight rows is faster than reading a snapshot and then the tail. Snapshots matter for long-lived streams, such as a clinician's workload aggregate that receives an event per assignment for years.

If an interviewer asks "how did you handle snapshots?", the strongest first answer is often "we measured stream lengths and mostly did not need them." The second answer is the design: a snapshot every N events, written after the append, outside the transaction, so a failed snapshot never fails a command.

## Idea 6: changing events you can never edit

Events are kept forever, but the code that reads them changes every week. In 2025, Checkwell's `AnalysisCompleted` event had only `risk`. In 2026, the team adds `modelVersion`, because the audit needs it. Old events on disk do not have it. What now?

![Changing events you can never edit](diagrams/03-upcast.svg)

There are four tools, from cheapest to most drastic:

1. **Add an optional field.** New events carry `modelVersion`. Code treats it as optional. Fine for small additions. The cost: every reader handles the "missing" case forever.
2. **Upcast on read.** A small function, the **upcaster**, turns a v1 event into a v2 event *in memory* as it is loaded. The disk keeps v1, and the rest of the code only ever sees v2. Upcasters chain: v1 → v2 → v3.
3. **A new event type.** If the *meaning* changed, not just the shape, it is a new fact. When Checkwell moves from three risk levels to five, old `AnalysisCompleted` (three levels) and new `AnalysisCompletedV5Scale` are different facts, and `evolve` handles both.
4. **Copy and transform the stream.** Write a new stream with converted events and switch over. Expensive and risky. In a regulated system it also needs its own evidence: the old stream is kept, and the conversion is validated and recorded. A last resort.

One rule matters more than any of the tools: **an upcaster must never invent facts.** The 2025 events did not record a model version. The upcaster fills in `"unknown-pre-v3"`, not `"v2"` because "it was probably v2". An audit trail that guesses is worse than one that admits a gap.

And one habit prevents most of the pain: treat event schemas like a public API. Name events after domain facts, not database changes (`ReviewOutcomeRecorded`, never `CheckUpdated`). Review new event types the way you would review a new endpoint. They will outlive the code that wrote them.

## Decision points

| Decision | Option A | Option B | Checkwell's choice |
|---|---|---|---|
| Concurrency control | **Optimistic**: expected version on append, retry on conflict. Costs: retries under contention. | **Single writer**: one actor per aggregate (e.g. Akka Cluster Sharding). Costs: a cluster to run; still needs a safety net during failover. | Optimistic, enforced by the unique constraint. Volume is low and aggregates are small. |
| Where to store events | **Postgres table.** Familiar, transactional with other tables, cheap. Costs: you build subscriptions yourself; global ordering has a trap. | **Dedicated store** (EventStoreDB, Akka Persistence on Cassandra). Built-in subscriptions and scale. Costs: new operational skills for a small team. | Postgres. Revisit if writes grow by orders of magnitude. |
| Snapshots | **Always.** Costs: extra code and storage, schema handling. | **Only when measured.** Costs: none until a long stream appears. | Only for long-lived streams. Checks have none. |
| Evolving events | **Optional fields only.** Simple. Costs: "maybe missing" everywhere. | **Upcasters to the latest version.** Clean code. Costs: an upcaster chain to maintain and test. | Optional fields for additions, upcasters when the shape changes, new event types when the meaning changes. Never rewrite stored events. |
| What goes in metadata | **Minimal**: type and time. | **Rich**: actor, correlation, causation, model and wording versions. Costs: larger rows. | Rich. It is the audit trail. |

## In Kleppmann's book

| Idea in this chapter | Where in *Designing Data-Intensive Applications* (1st ed.) |
|---|---|
| Commands vs events; events as facts | Ch. 11, "Databases and Streams": "Event Sourcing" ("Commands and events") |
| Current state derived by replaying the log | Ch. 11, "Event Sourcing": "Deriving current state from the event log" |
| Immutable events; audit and recovery from bugs | Ch. 11, "State, Streams, and Immutability": "Advantages of immutable events" |
| Writers conflicting; conditional writes | Ch. 7, "Weak Isolation Levels": "Preventing Lost Updates" (compare-and-set) |
| Concurrency control in event-sourced systems | Ch. 11, "State, Streams, and Immutability": "Concurrency control" |
| Data that outlives the code reading it | Ch. 4, "Modes of Dataflow": "Dataflow Through Databases" |
| Schema evolution, old and new readers | Ch. 4, "Formats for Encoding Data" (Avro: "The writer's schema and the reader's schema") |
| When immutability gets in the way (deletion, growth) | Ch. 11, "State, Streams, and Immutability": "Limitations of immutability" |

## Check yourself

1. Why can a command be rejected but an event cannot? Where in the code does each kind of decision live?
2. `evolve` meets an old event that today's rules would not allow. What should it do, and why?
3. The review and the timer both load C-81 at version 5. Walk through what happens with an expected-version append. Why does the timer end up doing nothing?
4. Checkwell checks have about eight events. Should they have snapshots? Which aggregate might need one?
5. Old `AnalysisCompleted` events lack a model version. What should the upcaster put in that field, and why not a best guess?

## In the interview room

*The candidate answers as an engineer who designed Checkwell's system.*

**Interviewer:** Walk me through what happens when a clinician submits a review.

**Candidate:** The API turns it into a command, `RecordReviewOutcome`, for the check's stream. The handler loads the check's events, folds them into current state and calls `decide`. If the check is awaiting review and the clinician is the assigned one, `decide` returns `ReviewOutcomeRecorded`. If release is now allowed, it returns `ResultReleased` in the same append, with the wording version. We append both with the version we loaded as the expected version. If the append succeeds, the command is done. Notifying the user happens afterwards, triggered by the event, not inside the command.

**Interviewer:** What if two commands hit the same check at once?

**Candidate:** The append carries the version we loaded. A unique constraint on stream id and version means only one of them can write version 6. The loser gets a conflict, reloads, and decides again with the new state. In our case that is usually the overdue timer, and with the review recorded, its decision becomes a no-op. We retry a small number of times, then surface the error. We never hold a lock across the decision.

**Interviewer:** Why not just lock the row?

**Candidate:** There is no row to lock: the check is a stream of rows, and a pessimistic lock across load-decide-append would make every command pay for a conflict that almost never happens. Optimistic concurrency costs nothing in the normal case. It would be the wrong choice for a hot aggregate with constant contention, and that is a sign the aggregate is drawn too big.

**Interviewer:** How do you evolve event schemas?

**Candidate:** We treat events as a public contract. Additive changes are optional fields. Shape changes go through upcasters that turn old versions into the current one as they are read, so the domain code only knows one version. A change in meaning is a new event type, because it is a different fact. We do not rewrite stored events. In a regulated product the original record is evidence. And upcasters never invent data: where an old event lacks something, the upcaster says "unknown". Every upcaster has a test that feeds it a stored sample of the old event.

**Interviewer:** Do you use snapshots?

**Candidate:** Not for checks. We measured: a check has around eight events and ends within hours, so replay is a handful of rows. Snapshots are for long-lived streams, such as the per-clinician workload aggregate. There they are written every few hundred events, after the append and outside the command's transaction, versioned by state schema, and thrown away when the schema changes. Losing every snapshot costs time, never data.

**Interviewer:** You find a bug: for a week, `evolve` computed the final risk wrongly when a clinician overrode the model. What do you do?

**Candidate:** First, how far did the bug reach? The events themselves are correct, because they record what the model said and what the clinician said. Only derived state was wrong. So we fix `evolve`, replay, and every aggregate and view gets the right state. The harder question is whether any user was *shown* a wrong result. We can answer it exactly: find every check with an override in that week and compare the `ResultReleased` event's risk with the corrected final risk. Any mismatch is a clinical incident. It goes to the clinical lead and the risk process, and those users are contacted. Event sourcing made the fix trivial and the impact analysis precise. It did not make the incident go away.

**Interviewer:** Isn't event sourcing too much for a five-person startup?

**Candidate:** It would be for the whole product. We use it for one aggregate, on a Postgres table, with no framework. That is a few hundred lines of code: the table, an append with expected version, a load-and-fold, and upcasters. The cost is learning the pattern and handling eventual consistency in views. The return is an audit trail that cannot drift from the data and a precise answer to "what did we tell this person". In our domain, that pays for itself the first time someone asks.
