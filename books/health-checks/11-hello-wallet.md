# Chapter 11 — Hello, Wallet: The Whole Book in One Paid Check

## The story

Checkwell starts charging. Asha buys a pack of 10 credits. Every health check costs one credit. If the analysis fails, she must get the credit back. There are 50 million wallets, 2 million checks a day, and a phone app that retries whenever the network drops.

This one feature touches every idea in the book: borders, aggregates, events, projections, sagas, scale, privacy, regulation and leadership. This chapter goes through each of them once, as small as possible. Part A covers the basics and Part B the advanced material. Each idea gets one picture and one line to remember.

Read it in one sitting before an interview. The earlier chapters cover each idea in depth.

---

## Part A: the basics

## Idea 1: draw the borders first (bounded contexts)

**What goes wrong:** one `User` table with `balance`, `riskLevel`, `pushToken` and `reviewNotes`. Every team edits it, and every change breaks someone else.

**Hello world:** split by meaning. Each **bounded context** has its own model, its own words and its own database.

![Context map](diagrams/11-context-map.svg)

- **Ubiquitous language:** within a context, the code uses the business's words. In Wallet: *reserve*, *capture*, *release*.
- **The same word means different things** in different contexts. That is expected; don't force one model.
- **Context map:** how contexts relate. Stripe sits behind an **anti-corruption layer (ACL)**, so its vocabulary (`payment_intent.succeeded`) never leaks into Wallet, which only hears `CreditsPurchased`.
- **Core vs generic:** Check, Analysis and Review are the **core domain**, where Checkwell must be best. Wallet and Notification are **supporting or generic**: build them simply, or buy them.

> **Remember:** borders follow meaning and ownership, not tables.

## Idea 2: one rule, one boundary (aggregates)

**What goes wrong:** two checks start at once on Asha's last credit. Both see "1 credit left" and both are allowed to proceed.

**Hello world:** the rule "available credits never go below zero" must be checked against one consistent piece of state. That piece is an **aggregate**: a cluster of objects changed together in one transaction, reached only through its **root**.

![Wallet aggregate](diagrams/11-aggregate.svg)

- **Entity:** has an identity that persists over time (Wallet W-7, Reservation R-1).
- **Value object:** defined only by its value, immutable, with no id (`Credits(9)`).
- **Keep aggregates small.** Include only what the invariant needs. A Check is a *different* aggregate, referenced **by id**.
- **One aggregate per transaction.** Anything spanning two aggregates is eventually consistent (Idea 7).

> **Remember:** the aggregate is the consistency boundary. It is not a data container.

## Idea 3: store what happened (event sourcing)

**What goes wrong:** `UPDATE wallets SET balance = 9`. A week later Asha disputes a charge. The row only says 9. *Why* is it 9?

**Hello world:** store **events** (facts in the past tense) and derive state by replaying them.

![Decide and evolve](diagrams/11-decide-evolve.svg)

The whole pattern fits in two pure functions:

```scala
sealed trait Cmd
case class Reserve(check: String) extends Cmd
case class Capture(check: String) extends Cmd
case class Release(check: String) extends Cmd

sealed trait Ev
case class Purchased(n: Int)      extends Ev
case class Reserved(check: String) extends Ev
case class Captured(check: String) extends Ev
case class Released(check: String) extends Ev

case class Wallet(credits: Int = 0, held: Set[String] = Set.empty) {
  def available: Int = credits - held.size
}

// decide: the rules. No I/O, so it is trivial to test.
def decide(w: Wallet, c: Cmd): Either[String, List[Ev]] = c match {
  case Reserve(id) if w.held(id)     => Right(Nil)            // retry: already done
  case Reserve(_)  if w.available < 1 => Left("no credits")
  case Reserve(id)                    => Right(List(Reserved(id)))
  case Capture(id) if w.held(id)      => Right(List(Captured(id)))
  case Release(id) if w.held(id)      => Right(List(Released(id)))
  case _                              => Right(Nil)           // nothing held: no-op
}

// evolve: apply a fact. Never fails: it already happened.
def evolve(w: Wallet, e: Ev): Wallet = e match {
  case Purchased(n) => w.copy(credits = w.credits + n)
  case Reserved(id) => w.copy(held = w.held + id)
  case Captured(id) => w.copy(credits = w.credits - 1, held = w.held - id)
  case Released(id) => w.copy(held = w.held - id)
}

val current = history.foldLeft(Wallet())(evolve)
```

- **Command vs event:** a command can be refused (`Reserve`). An event cannot, because it already happened (`Reserved`).
- If you know Redux or unidirectional data flow, this is the same idea: `state = reduce(actions)`, on the server.
- **What it buys:** a full audit trail, an answer to "why is it 9?", and new views built from old history.
- **What it costs:** more moving parts, event versioning forever, and eventual consistency on reads.

> **Remember:** commands ask, events tell, and state is a fold over events.

## Idea 4: two taps, one credit (optimistic concurrency)

**What goes wrong:** Asha's phone retries and her tablet taps at the same moment. Both load W-7 at version 41.

**Hello world:** every append says which version it expects. The database refuses the second one.

![Optimistic concurrency](diagrams/11-concurrency.svg)

```sql
CREATE TABLE events (
  position  BIGSERIAL PRIMARY KEY,   -- global order
  stream_id TEXT  NOT NULL,          -- 'wallet-W-7'
  version   INT   NOT NULL,          -- 1, 2, 3 ... within the stream
  type      TEXT  NOT NULL,
  data      JSONB NOT NULL,
  UNIQUE (stream_id, version)        -- the whole trick
);
```

The loser reloads, runs `decide` again on fresh state, and gets "no credits". An alternative is a **single writer**: one actor per wallet (Akka/Pekko Cluster Sharding), so no two writes to W-7 ever race.

> **Remember:** a stale read can cost a retry, never an overdraft.

## Idea 5: fast reads from old facts (CQRS and projections)

**What goes wrong:** the app wants "balance and last 20 transactions" 50 times a second. Replaying a stream for every screen is wasteful, and you can't query across wallets that way.

**Hello world:** split the write model (aggregates and events) from read models (tables shaped for each screen). That split is **CQRS**. A **projection** is the code that keeps a read model up to date:

1. Read the next event after the **bookmark** (checkpoint).
2. Apply it to a table.
3. Move the bookmark.
4. Do steps 2 and 3 **in one transaction**.

![Projection](diagrams/11-projection.svg)

```sql
BEGIN;
UPDATE wallet_balance SET held = held + 1, version = 43
 WHERE wallet_id = 'W-7' AND version < 43;      -- idempotent: replay is harmless
UPDATE checkpoints SET position = 43 WHERE name = 'wallet_balance';
COMMIT;
```

(Here the global position and W-7's version are both 43, to keep the picture simple.)

- **One projection per question:** `wallet_balance` for the app, `transaction_history` for disputes, `daily_revenue` for finance.
- **Disposable:** found a bug? Drop the table, reset the bookmark to 0 and replay. The events are the truth.
- **Projection vs snapshot:** a projection serves *reads* for many users. A snapshot (Idea 8) speeds up loading *one aggregate* on the write side.
- **Projection vs aggregate:** the aggregate decides, and the projection displays. Never decide from a projection.

> **Remember:** a projection is a loop with a bookmark, writing a table you can throw away.

## Idea 6: the view is 40 ms behind (read-your-writes)

**What goes wrong:** Asha taps "Check". The command succeeds at v43. The app immediately reads the view, which is still at v42 and shows the old balance. She taps again.

![Read your writes](diagrams/11-read-your-writes.svg)

Pick one per screen:

- **Answer from the command.** The response carries the new balance. This is the simplest and best for the person who acted.
- **Wait for version.** The read waits until the view is at v43 or later, with a timeout.
- **Push.** A websocket or push message says "v43 ready", and the app re-reads. A push is a hint; the view is the data.

Long polling is the fallback when a socket isn't possible. **Never** check "has she got a credit?" against the view.

> **Remember:** eventual consistency is a UX problem first. Design the screen for it.

## Idea 7: telling other contexts (outbox and idempotency)

**What goes wrong:** Wallet commits `Reserved`, then publishes to Kafka, and crashes in between. Check waits for ever. Or the publish succeeds and the database rolls back.

**Hello world:** never write to two systems in one step. The event store *is* the **outbox**: one commit, then a relay publishes, retrying until it succeeds. Delivery is **at least once**, so every step must be **idempotent**.

![Outbox and idempotency](diagrams/11-outbox.svg)

- **Request:** the phone sends an idempotency key, such as a `scanId` generated on the device. A retry with the same key returns the first answer.
- **Stream:** expected version (Idea 4) stops double appends.
- **Consumer:** skip anything with a `(stream, version)` already seen.
- **Kafka key = walletId**, so one wallet's events stay in order. Order across wallets doesn't matter.
- **Integration events** (published, stable, small) are not the same as **domain events** (internal, free to change). Don't publish your internals.

> **Remember:** exactly-once delivery is a myth. Exactly-once *effect* comes from at-least-once delivery plus idempotency.

---

## Part B: the advanced layer

## Idea 8: a paid check is a saga

**What goes wrong:** deduct a credit, then analysis crashes. There is no transaction across Wallet and Analysis, so who gives the credit back, and when?

**Hello world:** a **saga** is a chain of local transactions, each with a way to undo it (**compensation**). Reserve first, and capture only after success.

![Saga](diagrams/11-saga.svg)

- **Choreography:** contexts react to each other's events. Fine for simple fan-out ("result released → send survey").
- **Orchestration:** one workflow per check owns the steps, the timers and the compensations. Use it when there are rules, waits and failures, as here.
- **The pivot:** the step after which you can't undo, only go forward. Here it's *capture*. Put risky steps before it.
- **The orchestrator coordinates, the aggregate decides.** Wallet refuses `Capture` without a `Reserved`, even if the workflow has a bug.

With a durable-execution engine such as **Temporal**, the saga reads like ordinary code and survives restarts:

```java
// One workflow per check. State, timers and retries survive crashes and deploys.
wallet.reserve(walletId, checkId);              // activity, retried automatically
try {
    Result r = analysis.run(checkId);           // activity, StartToClose = 10 min
    wallet.capture(walletId, checkId);          // the pivot
    checks.release(checkId, r);                 // forward only: retry until done
} catch (ActivityFailure e) {
    wallet.release(walletId, checkId);          // compensation
}
```

The Temporal rule to know: **workflow code must be deterministic**, because it is replayed from history. All I/O goes in activities, and to change running code you use versioning (patching or Worker Versioning).

> **Remember:** before the pivot, undo; after the pivot, only forward. Time is part of the logic, so timers must be durable.

## Idea 9: long streams and old events (snapshots and versioning)

**What goes wrong:** a heavy user's wallet has 5,000 events, so every load replays 5,000. And last year's `CreditReserved` has no `reason` field that today's code expects.

![Snapshots and upcasters](diagrams/11-versioning.svg)

- **Snapshot:** save the state every N events, then load the snapshot plus the tail. It's a cache: deleting it loses only speed. Wallets often avoid it by **closing the books**, starting a new stream each period with an opening-balance event.
- **Upcaster:** converts old event shapes into the current shape *on read*. Stored history is never rewritten.
- **Golden files:** keep one stored example of each event version, and replay it in CI so nothing breaks silently.
- **Expand and contract:** add the new field (expand), migrate the readers, then stop writing the old field (contract). The same rule applies to APIs used by old app versions still in the wild.

> **Remember:** events are forever, so version them like a public API.

## Idea 10: 50 million wallets (scale and operations)

**Back-of-envelope first:** 2 M checks a day is about 23 per second, perhaps 230 at peak, times about 4 events each, so about 1,000 events per second. Writes are not the hard part.

![Scale](diagrams/11-scale.svg)

- **Partition by walletId.** Each wallet's order is kept and partitions scale out. There are no hot keys, because one wallet is one person.
- **The real risks** are projection lag, the analysis queue, notification fan-out and rebuild time.
- **Observability:** SLOs come from promises. For example, "balance visible within 2 s for 99.9 % of checks" means you alert on **projection lag**, not CPU. Trace one `checkId` across contexts with a correlation id.
- **Rebuild without downtime:** build `wallet_balance_v2` from position 0 alongside v1, and switch reads once it has caught up.
- **Reconcile:** a nightly job folds the ledger events and compares the result with the balance view and with Stripe. Any difference raises an alert. Fixes are **compensating events**, never `UPDATE`.

> **Remember:** size from the peak, watch lag, and prove the money adds up every night.

## Idea 11: immutable events and erasable people (privacy and regulation)

**What goes wrong:** Asha asks to be forgotten. Her data is in events, Kafka, backups and the data lake, and events can't be edited.

![Crypto-shredding](diagrams/11-crypto-shred.svg)

- **Keep PII out of events.** Use pseudonymous ids. Encrypt sensitive payloads with a **per-subject key** (KMS envelope encryption).
- **Crypto-shredding:** delete the key and every copy becomes unreadable. Check retention law first, because clinical records may have to be kept.
- **Health software is regulated.** The risk path (a HIGH result must reach a clinician) is a **safety requirement**. It is traced through requirement → risk control → code → test → release evidence (IEC 62304 / ISO 14971). The event log is the audit trail regulators ask for.
- **Model changes are controlled changes.** A new model version is a release with evidence, recorded on every `AnalysisCompleted` event.

> **Remember:** design for "prove it" (audit) and for "forget me" (erasure) from day one.

## Idea 12: V1 to V2 without a big bang (leading the change)

**What goes wrong:** a rewrite takes a year, the old system keeps changing, and on launch day the numbers don't match.

![Strangler](diagrams/11-strangler.svg)

- **Strangler fig:** put a router in front, move one capability at a time, and run V1 and V2 **in parallel** with a nightly reconcile until they agree.
- **ADR (architecture decision record):** one page covering context, decision, options rejected, consequences and when to revisit. It's how a Principal makes decisions visible across Melbourne and India time zones.
- **One-way vs two-way doors:** the event schema and the choice of event store are one-way doors, so slow down. Projection tables are two-way doors, so move fast.
- **Pragmatism:** not every context needs event sourcing. Notification is plain CRUD. Use event sourcing where audit, disputes or history matter: Wallet and Check.

> **Remember:** make each step reversible, write down why, and use event sourcing only where it earns its cost.

---

## The one-page cheat sheet

| Term | One line |
|---|---|
| Bounded context | A border inside which one model and one language hold |
| Context map / ACL | How contexts relate; the ACL translates a foreign model (Stripe) at the border |
| Aggregate | A consistency boundary: one invariant, one transaction, reached via its root |
| Entity / value object | Has an identity / defined only by its value, immutable |
| Domain event | A business fact in the past tense: `CreditReserved` |
| Event sourcing | Store events; state = fold(evolve, events) |
| Optimistic concurrency | Append with an expected version; `UNIQUE(stream, version)` rejects the loser |
| CQRS | Separate write model and read models |
| Projection | Loop with a bookmark: event → table, in one transaction, rebuildable |
| Read-your-writes | Return from the command, wait for version, or push |
| Outbox | One commit, then a relay publishes; at-least-once delivery |
| Idempotency | Same request or event twice = same effect once |
| Saga / compensation / pivot | Chain of local steps / undo by a new action / the point of no return |
| Durable execution | Workflow state and timers survive crashes (Temporal); code must be deterministic |
| Snapshot / upcaster | Load cache / reads old event versions as new |
| Crypto-shredding | Delete the key, erase the data everywhere |
| Strangler + reconcile | Migrate piece by piece, prove equality every night |

## Decision points

| Choice | Option A buys | Option B buys | Checkwell's pick |
|---|---|---|---|
| Event sourcing vs balance column plus ledger table | Full history, replay, new views | Simple, familiar, fewer parts | ES for Wallet and Check; CRUD for Notification |
| Optimistic concurrency vs single writer (actor per wallet) | Works with any stateless service | No conflicts, state cached in memory | Optimistic (Postgres); single writer if the team is on Pekko |
| Deduct-then-refund vs reserve-then-capture | Fewer steps | No charge-and-refund noise, clean ledger | Reserve-then-capture |
| Choreography vs orchestration | Loose coupling | One place to see, time out and compensate | Orchestration for paid checks |
| Event store: Postgres vs KurrentDB vs Kafka | Postgres: one database, transactions with views | KurrentDB: built for it. Kafka: not a store (no per-stream expected version) | Postgres, plus Kafka for integration |
| Push vs long poll | Instant, cheap at rest | Works everywhere | Push, with long-poll fallback |

## In Evans' book

*Domain-Driven Design: Tackling Complexity in the Heart of Software*, Eric Evans (2003). Evans' book predates event sourcing and CQRS. For those, the closest standard reference is Vaughn Vernon, *Implementing Domain-Driven Design* (2013), listed after the Evans rows.

| Idea in this chapter | Evans, chapter | Section / pattern |
|---|---|---|
| 1. Ubiquitous language | Ch. 2, Communication and the Use of Language | Ubiquitous Language |
| 1. Bounded contexts, context map, ACL | Ch. 14, Maintaining Model Integrity | Bounded Context, Context Map, Anticorruption Layer, Open Host Service, Published Language |
| 1. Core vs generic | Ch. 15, Distillation | Core Domain, Generic Subdomains |
| 2. Entities, value objects | Ch. 5, A Model Expressed in Software | Entities, Value Objects, Services |
| 2. Aggregates, repositories | Ch. 6, The Life Cycle of a Domain Object | Aggregates, Factories, Repositories |
| 3. Pure decide/evolve | Ch. 10, Supple Design | Side-Effect-Free Functions, Assertions |
| 3. Credit rules as objects | Ch. 9, Making Implicit Concepts Explicit | Specification |
| 10. Ledger and reconciliation | Ch. 11, Applying Analysis Patterns | Accounting patterns (from Fowler's *Analysis Patterns*) |
| 12. Keeping V1 out of V2's model | Ch. 14 | Anticorruption Layer |
| **Vernon, IDDD:** domain events | Ch. 8 | Domain Events |
| **Vernon:** aggregate design rules | Ch. 10 | Aggregates (small, reference by id, eventual consistency outside) |
| **Vernon:** CQRS, event sourcing, sagas | Ch. 4 and Appendix A | Architecture; Aggregates and Event Sourcing |

## Check yourself

1. Why is a Check a different aggregate from a Wallet? What would go wrong if Wallet held its Checks?
2. In `decide`, why does `Reserve` of an already-held check return `Nil` instead of an error?
3. A projection writes to Elasticsearch and keeps its bookmark in Postgres. It crashes after the Elasticsearch write. What happens next, and what must be true of the write?
4. Name the three places where Checkwell deduplicates, and what each one catches.
5. Where is the pivot in the paid-check saga, and why is reserve-then-capture safer than deduct-then-refund?
6. Asha asks to be forgotten. Which data is deleted, which is shredded, and which must be kept?

---

## In the interview room

*The panel: a CTO with a mobile and fintech background, and a senior engineer with a data platform background. The candidate answers as the engineer who designed Checkwell's wallet.*

**CTO:** Explain a projection to me as if I'd never heard the word.

**Candidate:** Our wallet stores events: purchased, reserved, captured, released. To show Asha her balance we don't replay her history on every screen. A small loop reads each new event, updates a `wallet_balance` row, and records how far it has got, its bookmark, all in one transaction. That row is the projection. If it's wrong, we delete it and replay from the start, because the events are the truth. If you've used Redux, it's a reducer over the event log whose state lives in a table.

**CTO:** So why not just keep a balance column and update it?

**Candidate:** For a simple app I would. We chose events for the wallet because of disputes and audit. "Why was I charged on the 3rd?" has an exact answer, and the same log feeds finance and fraud views we hadn't planned for. The cost is real: versioning events forever, and screens that must cope with lag. That's why Notification is plain CRUD. We use event sourcing only where history is part of the product.

**CTO:** The phone loses signal and retries. Walk me through how you avoid charging twice.

**Candidate:** There are three layers. The app generates a `scanId` before the first attempt and sends it on every retry. Wallet's `decide` treats a second `Reserve` for the same check as already done and returns no new events. If two devices race, the append carries an expected version and the unique constraint rejects the loser, which reloads and decides again. Downstream, consumers skip any `(stream, version)` they've already seen. Kafka delivers at least once; the effect happens exactly once.

**Senior engineer:** Your projector writes to a search index and keeps its checkpoint in Postgres. It crashes between the two. What happens?

**Candidate:** On restart it reads from the old checkpoint, so the last event is applied twice. That's safe only if the index write is idempotent. We store the stream version on the document and ignore anything older or equal. When the view and the checkpoint share a database, we put both in one transaction and the problem disappears. That's why most of our views live in Postgres.

**Senior engineer:** You use a Postgres sequence for global position. Any trap there?

**Candidate:** Yes. Positions are handed out in one order and committed in another. A slow transaction can make 1047 visible after 1048. If the projector has already moved its checkpoint past 1048, it skips 1047 for good. We read only up to the oldest transaction still in flight, using `pg_snapshot_xmin`, which costs a little lag. The alternative is a log with one writer per partition.

**CTO:** Walk me through a paid check end to end.

**Candidate:** It's an orchestrated saga, one workflow per check. Reserve a credit in Wallet. Run the analysis with a ten-minute timeout. On success, capture the credit, which is the pivot, and then release the result, retrying until it succeeds. On failure or timeout, release the credit. We reserve rather than deduct, so Asha never sees a charge and refund pair. The workflow coordinates, but Wallet still enforces the rules: no capture without a reservation, whatever the workflow does.

**CTO:** Why an engine like Temporal and not a queue and a cron job?

**Candidate:** Because waiting is part of the logic. A cron job sleeping in a pod dies on deploy, and a queue doesn't know which step a check is on. Temporal persists every step and timer, so a restart replays the workflow to where it was, and we can ask any check what it's waiting for. The price is discipline: workflow code must be deterministic, all I/O goes in activities, and changing running workflows needs versioning.

**Senior engineer:** 50 million wallets. How do you scale the projections, and how long does a rebuild take?

**Candidate:** We partition by walletId, so each wallet's events stay in order, and run one projector per partition. Throughput is modest, about a thousand events a second at peak, so the number to watch is lag. Our SLO is a balance visible within two seconds, and we alert on lag, not CPU. A full rebuild goes into a new table alongside the live one, in parallel across partitions, and reads switch over only when it has caught up. We measure rebuild time in staging, because it limits how quickly we can fix a broken view.

**Senior engineer:** How does wallet data get to analytics without duplicates or replays messing up the numbers?

**Candidate:** We publish integration events, which are smaller and more stable than our internal events, through the outbox relay to Kafka, keyed by walletId. The lake sink merges on `(streamId, version)`, so a redelivery or replay overwrites rather than adds. Finance numbers come from a projection that is reconciled nightly against the ledger and Stripe.

**Senior engineer:** You need to add a field to an event that has two years of history.

**Candidate:** We add it as a new version. An upcaster turns old events into the new shape on read, with a sensible default, so stored history is never rewritten. A golden file for every version is replayed in CI. For the public integration event we use expand and contract: add the field, let consumers move, and remove anything only once nobody reads it.

**CTO:** A user asks to be deleted. Your events are immutable.

**Candidate:** We designed for it. Events carry pseudonymous ids, and sensitive payloads are encrypted with a per-person key. Erasure deletes that key, which makes every copy unreadable: the store, Kafka, backups and the lake. What we're legally required to keep, such as clinical records, stays under its retention rule. The wallet ledger keeps amounts and ids, which aren't personal once the identity link is gone.

**CTO:** You inherit V1 with a balance column. How do you get to V2 safely?

**Candidate:** Strangler. First, a router in front of the wallet. Then V2 receives a shadow copy of every operation while V1 still answers, with a nightly reconcile until the difference is zero for a few weeks. Then we flip one cohort at a time behind a feature flag, so each step is reversible. I'd write an ADR for the event store choice and the event schema, because those are one-way doors. The projection tables aren't, and I'd let the team move fast on them.

**CTO:** Where would you *not* use event sourcing here?

**Candidate:** Notification preferences, user profiles and content pages. Nobody disputes them, and plain tables are cheaper to build, query and teach. Event sourcing goes where audit, disputes or replay are part of the product: the wallet ledger and the clinical result. Everything else stays simple.

**CTO:** How would you know the wallet is healthy at 3 a.m. Melbourne time?

**Candidate:** Three signals. Command error rate and latency, with an SLO. Projection lag per partition, alerting when a balance would be more than two seconds stale. The nightly reconcile, where any difference between ledger, view and Stripe pages someone. A correlation id per check lets the on-call engineer follow one check across Wallet, Analysis and Notification in the traces.
