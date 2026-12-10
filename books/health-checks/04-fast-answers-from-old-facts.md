# Chapter 4 — Fast Answers From Old Facts

## The story

The event store from Chapter 3 works. Every check is a stream, every decision is safe, every fact is kept. Then the screens start to go wrong.

- **Asha's screen.** Dr Rao releases Asha's result. Asha taps the notification. Her screen says *"Your check is still processing."* Three seconds later it shows the result, but by then she has tapped "Redo check" and started a second one.
- **The clinician queue.** On Thursday a HIGH check sits for six hours without review. The events are all there: `AnalysisCompleted HIGH`, `ReviewRequested`. The check simply never appeared in the clinicians' queue.
- **Notifications.** After a deploy, forty users get "Your result is ready" twice.

None of these bugs is in the event store. All three are in the part that turns events into the things people look at, and the part that tells other systems what happened. That part is what this chapter covers.

## Idea 1: one write model, many read models

Replaying a stream answers "what is the state of check C-81?" well. It answers "which HIGH checks are waiting longest?" terribly: you would have to replay every check. Screens need data shaped for their questions.

The answer is **CQRS**: Command Query Responsibility Segregation. The model you write to and the models you read from are separate.

![One write model, many read models](diagrams/04-cqrs.svg)

- The **write side** is the aggregate from Chapter 3: small, strict, one rule at a time.
- The **read side** is a set of **read models**, also called **views** or **projections**. Each is a plain table shaped for one screen or one report.
- A **projector** reads events in order and updates one read model. `user_results` keeps the latest released result per subject. `clinician_queue` keeps open reviews sorted by priority and waiting time. `audit_timeline` keeps every fact per check.

The read models are **derived data**. They hold nothing that is not in the events. That is what makes them cheap to change: need a new screen? Write a new projector, replay from the start, done. Bug in a view? Fix the projector and rebuild (Idea 6). Read models can also live in a different store if a query needs it, such as a search index for the clinicians' patient lookup.

The price is that read models are updated **after** the event is written, a few milliseconds to a few seconds later. That lag, **eventual consistency** between write side and read side, is the source of Asha's "still processing" screen, and it is the main thing an interviewer will push on.

## Idea 2: a projector is a loop with a bookmark

A projector is a simple loop: read the next batch of events after my **checkpoint** (the position of the last event I handled), apply them to my table, save the new checkpoint, repeat.

The question is what happens when it crashes halfway.

![Where a projector crashes decides what repeats](diagrams/04-checkpoint.svg)

If the projector updates the view and *then* saves the checkpoint as a separate step, a crash between the two means it restarts from the old checkpoint and applies event 1048 again. This is **at-least-once** processing. There are two ways to make it safe:

- **Same transaction.** If the read model and the checkpoint are in the same database, update both in one transaction. Both happen or neither does. At Checkwell, the read models live in the same Postgres as the event store, so this is the default.
- **Idempotent updates.** If they are in different stores (a search index, a cache), make applying the same event twice harmless. Two techniques:
  - Write **absolute values**, not increments: `SET status = 'RELEASED'`, never `count = count + 1`.
  - Keep the **last applied version per stream** in the read model row, and skip any event whose version is not newer: `UPDATE ... WHERE last_version < 7`.

The second technique also protects against out-of-order delivery within a stream. It is the single most useful habit in this chapter: **every read model row remembers which version of its stream it reflects.**

## Idea 3: the gap that lost a review

Now the Thursday bug. Chapter 3 warned about it.

![Positions are handed out in one order and committed in another](diagrams/04-gap.svg)

In Postgres, `global_position` comes from a sequence. The number is handed out when the `INSERT` runs, but other readers only see the row when the transaction **commits**. Transaction A got 1047 and was slow to commit (a long-running append, a pause, a lock wait). Transaction B got 1048 and committed at once. The projector read the events, saw 1046 and 1048, processed them, and saved checkpoint 1048. When A finally committed, 1047 sat *behind* the checkpoint. The projector never looked back. Event 1047 was `ReviewRequested`, so the check never reached the queue.

This bug is rare, silent and in exactly the wrong place. There are three fixes:

1. **Serialise appends.** Take a lock (for example a Postgres advisory lock) around every append, so positions commit in order. Simple and correct. It caps write throughput, which at one check every few seconds does not matter.
2. **Only read what is safely finished.** Record the writing transaction's id with each event. The projector only reads events from transactions older than the oldest still-running transaction. Everything below that line is final.

   ```sql
   -- append:  INSERT INTO events (..., txid) VALUES (..., pg_current_xact_id());
   SELECT * FROM events
   WHERE (txid, global_position) > (:last_txid, :last_pos)
     AND txid < pg_snapshot_xmin(pg_current_snapshot())
   ORDER BY txid, global_position
   LIMIT 500;
   ```
   No lock on writers. The checkpoint becomes the pair `(txid, position)`.
3. **Wait for gaps.** When the projector sees a gap, it waits a short time for it to fill before moving past. It works, but "how long is long enough?" has no safe answer.

Checkwell uses option 1 today and documents option 2 as the upgrade path. In an interview, knowing this bug exists is a strong signal. Most people who have only used event sourcing through a framework have never had to think about it, because dedicated event stores solve it for you.

A safety net catches what design misses: a **reconciliation check** runs every few minutes and compares the event store with the queue. "Every check with `ReviewRequested` and no review outcome must be in `clinician_queue`." Any mismatch pages someone. For a rule that protects patients, you want both prevention and detection.

## Idea 4: reading your own writes

Back to Asha's "still processing" screen. The command succeeded at version 7. Her screen read `user_results` while it still showed version 6.

![The user acted. Has the view caught up?](diagrams/04-read-your-writes.svg)

The property Asha expected is called **read-your-writes**: after you change something, you see your change. Eventual consistency does not give it for free. Four ways to get it back, in rough order of preference:

1. **Wait for a version.** The command returns the new version (7). The screen's query says "give me this view at version 7 or later" and waits briefly, say up to two seconds, for the projector to catch up. This is the general solution.
2. **Answer from the command.** For a screen that follows straight after an action, the command's response can carry what the screen needs. No read model involved.
3. **Inline projection.** Update this one view in the same transaction as the append. Always consistent, but the write now depends on the view's code, and a bug in the view can fail a command. Use it sparingly, for the one or two views where lag is truly unacceptable.
4. **Honest UI.** Show "Updating..." and refresh. Never show an *old final answer* as if it were current.

The fourth point matters more in health than elsewhere. A stale "no result yet" is annoying. A stale result that has since been *changed* by a clinician is a safety problem. So Checkwell's `user_results` view only ever shows released results, each with its version, and the app never caches a result past a newer notification.

## Idea 5: telling other systems, the outbox

When a result is released, the Notification context must send a push message. The obvious code does two writes: append `ResultReleased` to the database, then publish a message to a broker or call the push service.

![Dual write vs outbox](diagrams/04-outbox.svg)

That is a **dual write**, and it fails in both directions. The database commits and the publish fails: the result is released, the user is never told. Or the publish succeeds and the database transaction rolls back: the user is told about a result that does not exist. There is no transaction that spans a database and a broker.

The **outbox pattern** fixes it by making only one write. You write the message into the database, in the same transaction as the business change. A separate **relay** reads new messages and publishes them, retrying until it succeeds.

In an event-sourced system you get this for free: **the event store is the outbox.** The Notification context runs a subscription, just like a projector, that reads `ResultReleased` events and sends pushes. If the relay crashes, it resumes from its checkpoint.

That gives at-least-once delivery, which explains the forty duplicate notifications: the relay sent them, crashed during the deploy before saving its checkpoint, and sent them again. The fix is a **deduplication key**. The Notification context records `(check id, released version)` in a `sent` table and skips any message it has already sent. A small window remains: if the process dies after the push provider accepts the message but before `sent` is written, the user can still get two. For "your result is ready" that is acceptable. A missed notification about a HIGH result is not. **When forced to choose, prefer a duplicate over a loss**, and say so explicitly in the design.

One more distinction, often asked about: **domain events** versus **integration events**. Domain events (`ReviewOutcomeRecorded` with its notes) are the Check context's private language and change when the domain model changes. What other contexts see should be a small, stable **integration event**, such as `ResultReady {checkId, subject, version}`, versioned like a public API. Publishing domain events straight out couples every consumer to your internals, which is the Chapter 2 mistake again.

## Idea 6: rebuilding a view while it is in use

The clinical lead wants the queue sorted by a new priority: risk first, then wait time, then age of user. That needs a new column computed from old events. A database migration cannot fill it, because the data needed is in the events, not in the current table.

![Rebuilding a view without downtime](diagrams/04-rebuild.svg)

The pattern is a blue/green swap for read models:

1. Create `clinician_queue_v2` alongside the live `v1`.
2. Run the new projector from position 1. `v1` keeps serving reads.
3. When `v2` has caught up to within a second, switch reads to `v2` (a config flag or a database view that points at it).
4. Keep `v1` for a day, then drop it.

This is one of event sourcing's biggest practical wins: **schema changes to read models are replays, not migrations.** The cost is time. At Checkwell's volume a full replay takes minutes. At much larger volumes, rebuilds take hours, so projectors need to be fast in bulk (batching, no per-event network calls), and long-lived systems keep periodic snapshots of read models to start from.

## Decision points

| Decision | Option A | Option B | Checkwell's choice |
|---|---|---|---|
| Where read models live | **Same Postgres as events.** One transaction for view + checkpoint. Costs: shares load with the write side. | **Separate stores** (search index, cache, another DB). Best fit per query. Costs: idempotency and reconciliation to build. | Same Postgres. A search index only for clinician patient lookup, with idempotent updates. |
| Ordering safety | **Serialise appends** with a lock. Costs: caps write throughput. | **Transaction-id watermark.** No writer lock. Costs: more subtle code. | Serialise appends now. Watermark documented as the upgrade. Reconciliation check either way. |
| Read-your-writes | **Wait for version** on read. Costs: a short wait, a timeout path. | **Inline projection.** Always consistent. Costs: view bugs can fail commands. | Wait for version everywhere. Inline projection for none so far. |
| Notifying | **Dual write** in the command. Costs: lost or phantom notifications. | **Subscription on the event store** (outbox). Costs: at-least-once, so dedupe needed. | Subscription with a dedupe table. Duplicates accepted over losses. |
| What other contexts see | **Domain events** directly. Costs: consumers coupled to internals. | **Integration events**, small and versioned. Costs: a mapping to maintain. | Integration events. |

## In Kleppmann's book

| Idea in this chapter | Where in *Designing Data-Intensive Applications* (1st ed.) |
|---|---|
| Separate write and read forms of the same data | Ch. 11, "State, Streams, and Immutability": "Deriving several views from the same event log" |
| Read models as derived data you can rebuild | Ch. 12, "Data Integration": "Combining Specialized Tools by Deriving Data" |
| Rebuilding a view in parallel and switching | Ch. 12, "Batch and Stream Processing": "Reprocessing data for application evolution" |
| Dual writes and why they fail | Ch. 11, "Databases and Streams": "Keeping Systems in Sync" |
| A log of changes feeding other systems | Ch. 11, "Databases and Streams": "Change Data Capture" |
| At-least-once, idempotent updates | Ch. 11, "Processing Streams": "Fault Tolerance" ("Idempotence") |
| Read-your-writes after a write | Ch. 5, "Problems with Replication Lag": "Reading Your Own Writes" |
| Ordering of events across a system | Ch. 9, "Ordering Guarantees" |
| Detecting broken data with checks | Ch. 12, "Aiming for Correctness": "Trust, but Verify" |

## Check yourself

1. Why is "which HIGH checks have waited longest?" a bad question for the write side? What answers it instead?
2. A projector writes to a search index and keeps its checkpoint in Postgres. It crashes after the index write. What happens on restart, and what must be true of the index update?
3. Explain in your own words how event 1047 got skipped. Name two fixes and the cost of each.
4. Asha's screen shows "still processing" after release. Give two ways to prevent it. Which one would you avoid for most views, and why?
5. Why is the event store already an outbox? What is the remaining source of duplicate notifications, and why does Checkwell accept it?

## In the interview room

*The candidate answers as an engineer who designed Checkwell's system.*

**Interviewer:** Why CQRS? Couldn't you query the event store directly?

**Candidate:** For one check, yes: load and replay the stream. But the screens ask cross-cutting questions: the clinicians' queue sorted by priority and wait, a user's history, audit timelines. Answering those from raw events means replaying everything on every request. So each screen gets a table shaped for its query, fed by a projector. The views hold nothing that is not in the events, which means we can change or rebuild them freely. The cost is lag between the write and the view, and we manage that deliberately.

**Interviewer:** How do you guarantee a projector does not miss or double-apply events?

**Candidate:** Double-apply: the view update and the checkpoint go in one Postgres transaction, and every view row also stores the last stream version it reflects, so a replayed event is skipped. Missing events is subtler. Postgres sequence numbers are handed out before commit, so a later position can become visible before an earlier one, and a naive projector skips the earlier one for ever. We serialise appends with an advisory lock, which is affordable at our volume. The alternative is reading only below the oldest open transaction id. On top of that, a reconciliation job checks that every check awaiting review is in the queue, because that rule protects patients and deserves detection as well as prevention.

**Interviewer:** A user releases a result and immediately sees stale data. How do you handle read-after-write?

**Candidate:** The command returns the new stream version. The app asks for the view at that version or later, and the read waits up to a couple of seconds for the projector. If it times out, the UI says "updating" rather than showing an old answer. We considered inline projections for the user's result view, but they put view code on the write path. A bug in a view should not be able to stop a clinician from releasing a result.

**Interviewer:** How do events get to other services?

**Candidate:** Never by a dual write in the command. The event store is our outbox. Other contexts subscribe to it with their own checkpoints. What they see is not our internal domain events but small integration events, `ResultReady` with ids and a version, versioned like an API. If we moved to Kafka for fan-out, a relay would publish from the store to Kafka, and Kafka's ordering per key would keep each check's events in order, keyed by check id.

**Interviewer:** Users got duplicate notifications after a deploy. Walk me through the cause and fix.

**Candidate:** The notification subscriber is at-least-once. It sent the pushes, the pod was killed in the deploy before the checkpoint was saved, and on restart it sent them again. The fix is a dedupe table keyed by check id and released version, checked before sending and written after. There is still a tiny window if we crash between the provider accepting the push and our insert, and we accept it on purpose: a duplicate "your result is ready" is harmless, a missing one for a HIGH result is not. We also made deploys drain the subscriber gracefully, which removed most of the window.

**Interviewer:** The clinical lead wants a new sort order in the queue that needs historical data. How do you ship it?

**Candidate:** As a new projection, not a migration. We build `clinician_queue_v2` alongside the live one by replaying from the start, compare the two for open checks to make sure nothing is missing, then switch reads with a flag and drop the old table later. Clinicians never see a half-built queue. Because the queue is part of a safety-relevant flow, the change goes through our normal change control with that comparison attached as evidence.

**Interviewer:** What is the worst thing about eventual consistency in this domain, and how do you contain it?

**Candidate:** A view showing something that is no longer true, such as an old risk level after a clinician changed it. We contain it three ways. The safety rule, never release HIGH without review, is enforced on the write side, never from a view. Views carry versions, so the app can tell old from new and never caches past a newer notification. And reconciliation jobs compare views with the events for the few invariants that matter clinically. Everywhere else, a second or two of lag is fine as long as the UI is honest about it.
