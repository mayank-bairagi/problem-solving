# Chapter 5 — Steps That Span Services

## The story

Checkwell's first version of the high-risk path had no single owner. Each context reacted to the events of the one before it. Analysis published `AnalysisCompleted`. Clinical review listened for it and, if the risk was HIGH, created a review. Check listened for `ReviewCompleted` and released the result. A scheduler pod ran a loop: for every new review, sleep two hours, then escalate if nobody had answered.

It worked for months. Then, in one week:

- **A check vanished.** A refactor in Analysis renamed the event to `AnalysisCompletedV2`. Clinical review still listened for the old name. Nothing failed, nothing logged an error, and a HIGH check sat untouched from Friday night until the user complained on Monday.
- **An escalation never happened.** A deploy restarted the scheduler pod at 10:00. Every two-hour sleep that had started before 10:00 died with it.
- **A user deleted their account mid-review.** The account was gone, but the review stayed in Dr Rao's queue, the media stayed in S3, and a notification went to a device token that no longer belonged to anyone.

Nobody could answer the simplest question: **"Where is check C-112 right now, and what is it waiting for?"**

This chapter is about steps that span several contexts and take hours: how to coordinate them, how to undo them, how to wait reliably, and what workflow engines such as Temporal give you.

## Idea 1: a long path is a saga

Here is the high-risk path, drawn as what it really is: a process.

![The high-risk path](diagrams/05-high-risk-path.svg)

Each box is a step in a different context, with its own database. You cannot wrap them in one transaction. Distributed transactions across services (two-phase commit) exist, but they hold locks while waiting for every participant, and you cannot hold a lock for two hours while a clinician has lunch.

So instead, the path is a **saga**: a sequence of **local transactions**, each committed on its own in one context, with a defined way to move forward or undo if a later step fails. Every step is final when it commits. Consistency across the whole path is reached step by step, not all at once. That is eventual consistency again, now across contexts instead of between a write model and a view.

Two properties make a saga hard:

- **It is long.** Analysis takes seconds. Waiting for a clinician takes hours. The process must survive restarts, deploys and weekends.
- **Time is part of the logic.** "If no review in two hours, escalate" is not a technical timeout. It is a clinical rule, and it needs to be as reliable as any database write.

## Idea 2: choreography or orchestration

There are two ways to run a saga.

![Choreography vs orchestration](diagrams/05-choreo-orch.svg)

**Choreography**: no one is in charge. Each context listens for events and reacts. This is what Checkwell had.

- *Buys:* loose coupling, no central component, easy to add a new listener.
- *Costs:* the process exists only as an emergent property of several subscriptions. There is no place to ask "where is C-112?". A renamed event or a missing subscription stops the flow **silently**. Timeouts have nowhere to live.

**Orchestration**: one component, the **orchestrator** (also called a **process manager** or **workflow**), owns the process for one check. It sends commands ("assign a review for C-81"), waits for events or replies, keeps its own state (which step, what it is waiting for, which timers are set) and decides what comes next.

- *Buys:* the process is written down in one place. You can ask any instance where it is. Timeouts, retries and compensation have an owner.
- *Costs:* a central component that must be reliable, and a risk of putting business rules in the orchestrator that belong in the contexts.

The rule of thumb: **choreography for simple fan-out, orchestration for processes with rules, waits and failure handling.** "When a result is released, update analytics and send a survey" is fan-out: nobody waits for the answer, and nothing is undone if analytics is down. The high-risk path has branches, deadlines, escalations and compensations. It needs an owner.

One more line to draw carefully: **the orchestrator coordinates, the aggregate decides.** The workflow asks Check to release a result. The Check aggregate still refuses to release a HIGH result without a review outcome, as in Chapter 3. If the workflow has a bug, the aggregate's rule still holds. In a safety-critical flow you want that rule in two places on purpose.

## Idea 3: undoing what cannot be rolled back

When the user deletes their account mid-review, the saga must stop and clean up. There is no rollback across contexts. Each finished step must be undone by a new action, a **compensation**.

![No distributed transaction: undo by compensating](diagrams/05-compensation.svg)

For each step, you design its compensation up front:

- *Store media* → delete the media.
- *Analyse* → nothing to undo (it only produced data, which follows the deletion rules of Chapter 2).
- *Assign review* → unassign it and free the clinician's slot.

Compensations run **backwards** from the last step that completed. They are new forward actions, recorded as events (`ReviewCancelled`, `MediaDeleted`), not erasures. The audit trail shows both the step and its compensation.

Some steps cannot be compensated at all. Once a result has been released and the user notified, you cannot un-tell them. That step is the saga's **pivot**: before it, every failure can be undone; after it, the only way is forward. If something goes wrong after the pivot, say a clinician realises she chose the wrong risk level, the answer is a **correction**: a new release with a new version and a new notification that explains the change. In health software, design the pivot deliberately and put every check you can before it.

A design habit that interviewers like: **order the steps so that the risky, rejectable ones come first and the irreversible ones last.** Validate, reserve and assign before you release and notify.

## Idea 4: a timer is state, not a sleeping thread

The scheduler pod's two-hour sleep died in a deploy. The fix is to treat a timer as data.

![A timer is state, not a sleeping thread](diagrams/05-timers.svg)

A **durable timer** is a row: *(check C-81, action escalate, due 11:05)*, written in the same transaction as the step that starts the wait. Any worker polls for due timers and fires them. A deploy, a crash or a scaled-down cluster delays a timer by seconds, never loses it.

Three details matter:

- **Cancel by checking, not deleting.** When the review arrives at 10:30, the timer may still fire at 11:05. The handler checks the current state ("already reviewed") and does nothing, exactly like Chapter 3's `Escalate` returning `Nil`. Timers fire at least once, and the handler is idempotent.
- **Use server time.** The deadline is computed from the server's clock when the review was requested, never from the phone.
- **Monitor the timers themselves.** "Oldest overdue timer not yet fired" is a metric. If it climbs past a minute, the timer worker is broken, and someone should know before a clinical deadline is missed.

## Idea 5: every step can run twice

Between the orchestrator and each context there is a network, and networks fail in an awkward way: you send a request and hear nothing back. Did it happen?

![Every step can run twice](diagrams/05-retry.svg)

The orchestrator cannot know, so it retries. That means every step may execute twice, and the receiver must make that harmless. The pattern is an **idempotency key**: the orchestrator sends a key that is unique to this step of this saga (`C-81/assign/1`). The receiver stores processed keys with their results. A repeated key gets the stored result, not a second assignment.

Retries need a policy, not a loop:

- **Back off.** Wait longer between attempts (1 s, 2 s, 4 s, ...) with some randomness, so that a struggling service is not hammered by every waiting check at once.
- **Know which errors to retry.** A timeout or a 503 is worth retrying. "Clinician not found" or "invalid check id" will fail the same way every time, and retrying it only delays the real handling.
- **Have a ceiling and a plan.** After the last retry, the saga takes a defined path: compensate, escalate to a person, or move to the safe fallback. "Retry forever" is a decision too, and it needs a deadline above it so that a HIGH check never waits silently.

## Idea 6: durable execution, and what a workflow engine gives you

Count what Checkwell now needs to build: an orchestrator with stored state per check, durable timers, retries with backoff, idempotency keys, compensations, a way to see where each check is, and a way to change the process while hundreds of checks are mid-flight. That list is what **workflow engines** sell.

**Temporal** (and its predecessor Cadence) takes an unusual approach called **durable execution**. You write the workflow as ordinary code:

```java
public void run(String checkId) {
  Risk risk = analysis.analyse(checkId);                  // activity: retried, may run twice
  if (risk == Risk.HIGH) {
    review.request(checkId);                              // activity
    boolean done = Workflow.await(Duration.ofHours(2), () -> outcome != null);
    if (!done) {
      review.escalate(checkId);
      done = Workflow.await(Duration.ofHours(6), () -> outcome != null);
    }
    if (!done) { check.releaseFallback(checkId); return; }
  }
  check.release(checkId);                                 // the aggregate still checks the rule
}
@SignalMethod public void reviewCompleted(Outcome o) { this.outcome = o; }
```

The two-hour wait looks like a sleeping thread, but it is not one. Here is what happens underneath:

![Durable execution: the workflow is event sourced too](diagrams/05-durable-replay.svg)

- Every side effect (calling Analysis, assigning a review) is an **activity**. The engine runs it on a worker, retries it with a policy, and records the result in the workflow's **history**.
- Timers and incoming messages (**signals**, such as `reviewCompleted`) are also recorded in the history.
- If the worker running the workflow dies, another worker loads the history and **replays the workflow code** against it. When the code calls `analyse`, the engine sees the result is already in the history and returns it without running the activity again. The code arrives back at the `await` with exactly the state it had.

If that sounds familiar, it should: **the workflow is event sourced.** Its state is a fold over its history, just like the Check aggregate in Chapter 3. And it has the same strict rule as `evolve`: **workflow code must be deterministic.** No reading the system clock, no random numbers, no direct network calls, no iterating over unordered maps. Anything that could differ between the first run and a replay goes through the engine (`Workflow.currentTimeMillis()`, activities, side-effect helpers). Break this rule and a replay takes a different branch from the original, and the engine stops the workflow with a non-determinism error.

That rule creates the hardest operational problem with workflow engines: **changing code while workflows are running.** A HIGH check that started on Tuesday's code may still be waiting on Wednesday when you deploy a new step. Replaying Tuesday's history through Wednesday's code would diverge. Temporal offers versioning tools for this (marking branches with a version so old executions take the old path, or routing old executions to workers running the old code). Chapter 10 covers them. For now, know that it is the question an interviewer will ask.

The alternatives, briefly:

- **AWS Step Functions**: the workflow is a JSON state machine rather than code. Fully managed, with long waits supported (standard workflows run up to a year) and a callback pattern for "wait until a human responds". Less flexible logic, strong AWS integration.
- **Camunda and other BPMN engines**: processes drawn as diagrams that business people can read. Strong for human tasks.
- **Your own process manager**: an event-sourced aggregate per saga, plus a timers table, on the event store you already have. Full control and no new infrastructure. You build and maintain retries, visibility and versioning yourself.

Whatever the engine, one privacy rule applies in health: **workflow histories store inputs and results.** Pass ids, not health data. Checkwell's workflows carry `checkId` and risk levels, never video, audio or names, and payloads are encrypted before they leave the service (Temporal supports this through a custom payload codec).

## Decision points

| Decision | Option A | Option B | Checkwell's choice |
|---|---|---|---|
| How to coordinate the high-risk path | **Choreography.** Loose coupling. Costs: invisible process, silent breakage, timeouts with no owner. | **Orchestration.** One owner per check, visible state. Costs: a critical central component. | Orchestration for the high-risk path. Choreography for fan-out (analytics, surveys). |
| Where the release rule lives | **Only in the workflow.** One place. Costs: a workflow bug can release unreviewed. | **In the Check aggregate as well.** Costs: the rule is stated twice. | Both. The aggregate is the last line of defence. |
| Engine | **Own process manager** on the event store + timers table. No new infrastructure. Costs: build retries, visibility and versioning ourselves. | **Workflow engine** (Temporal, Step Functions). These come built in. Costs: new concepts (determinism), a new dependency, data leaving the database. | Temporal (managed), once there were three long-running flows (high-risk review, account deletion, follow-up reminders). Ids-only, encrypted payloads. A single flow on our own process manager would have been reasonable too. |
| Retries | **Unlimited.** Never gives up. Costs: can wait for ever, silently. | **Bounded, then a defined path.** Costs: designing that path. | Bounded per activity, with an overall deadline that leads to escalation or the safe fallback. |
| What happens after release | **Allow "undo".** Costs: users may have acted on what they saw. | **Pivot: corrections only.** Costs: correction flow to build. | Release is the pivot. Corrections are new versions with an explanation. |

## In Kleppmann's book

Kleppmann does not use the word *saga*, but the ideas underneath are all there.

| Idea in this chapter | Where in *Designing Data-Intensive Applications* (1st ed.) |
|---|---|
| Why not one transaction across services | Ch. 9, "Distributed Transactions and Consensus": "Atomic Commit and Two-Phase Commit (2PC)" |
| The costs of distributed transactions in practice | Ch. 9, "Distributed Transactions in Practice" |
| Coordinating through logs and derived data instead | Ch. 12, "Data Integration": "Combining Specialized Tools by Deriving Data" ("Derived data versus distributed transactions") |
| Enforcing rules without a global transaction; correcting afterwards | Ch. 12, "Aiming for Correctness": "Enforcing Constraints" |
| Request ids so a retried operation runs once | Ch. 12, "Aiming for Correctness": "The End-to-End Argument for Databases" |
| No reply ≠ not done; timeouts | Ch. 8, "Unreliable Networks": "Timeouts and Unbounded Delays" |
| Why a process cannot trust its own sense of time | Ch. 8, "Unreliable Clocks"; "Process Pauses" |
| Retrying safely | Ch. 11, "Processing Streams": "Fault Tolerance" ("Idempotence") |

## Check yourself

1. Why can't the high-risk path be one database transaction? What is a saga instead?
2. The renamed `AnalysisCompletedV2` event stopped the flow silently. Why does choreography fail this way, and what would an orchestrator have shown?
3. Which step in Checkwell's saga is the pivot? What happens if a mistake is found after it?
4. A review arrives at 10:30, but the escalation timer still fires at 11:05. Why is that fine?
5. Temporal replays workflow code after a crash. Why must that code be deterministic? Give two things it must not do directly.

## In the interview room

*The candidate answers as an engineer who designed Checkwell's system.*

**Interviewer:** You have analysis, review and notification in different services. How do you keep a check consistent across them?

**Candidate:** As a saga, not a distributed transaction. Each step commits locally in its own context. An orchestrator per check owns the sequence: it sends commands, waits for replies or signals, keeps durable timers for the clinical deadlines, and knows how to compensate each step. We order the steps so everything that can be rejected or undone happens before the release, which is the pivot. After it, mistakes are fixed with corrections, never by pretending the release did not happen.

**Interviewer:** Why orchestration rather than choreography?

**Candidate:** We started with choreography and it failed silently. A renamed event meant one context stopped hearing another, and a HIGH check waited a weekend with no error anywhere. For a flow with branches, deadlines and a safety rule, I want the process written down in one place, and I want to be able to ask any check where it is and what it is waiting for. We still use choreography for fan-out where nobody waits for the result, such as analytics.

**Interviewer:** What if the orchestrator has a bug and tries to release an unreviewed HIGH result?

**Candidate:** The Check aggregate refuses it. The orchestrator coordinates, it does not own the rule. The release rule is enforced on the aggregate's write path, and the rejection is recorded and alerts. Having the rule in both places is deliberate defence in depth for the one thing that must never happen.

**Interviewer:** Explain how Temporal survives a worker crash in the middle of a two-hour wait.

**Candidate:** The wait is not a sleeping thread. It is a timer recorded in the workflow's history, held by the Temporal service. When it fires, or when the review signal arrives, any worker picks up the workflow, loads its history and replays the code. Activities that already completed return their recorded results instead of running again, so the code arrives back at the same point with the same state and continues. It is event sourcing applied to the process itself. The price is that workflow code must be deterministic: time, randomness and I/O have to go through the SDK or activities.

**Interviewer:** You need to add a new step to a workflow while 300 checks are mid-flight. What do you do?

**Candidate:** Old executions must replay exactly as their history says, so I cannot just change the code. For a small change I would put the new step behind a version marker, so executions that started before the change take the old branch and new ones take the new branch. For larger changes I would run the new version on new workers and let old executions drain on the old ones. Either way, we replay real histories from production against the new code in CI before deploying, which catches non-determinism before it reaches a patient's check.

**Interviewer:** Activities can run twice. Give me a concrete example and how you made it safe.

**Candidate:** Assigning a review. If the reply is lost, Temporal retries the activity, and without care Dr Rao gets two reviews for one check. The activity sends an idempotency key made of the check id, the step and the attempt of the business action, not the retry attempt. Clinical review stores processed keys with their results and returns the stored result for a repeat. Notifications work the same way with the release version as the key. The rule I give the team is: assume every activity runs at least once, and make the receiver prove it is harmless.

**Interviewer:** Would you introduce Temporal at a five-person startup?

**Candidate:** It depends on how many long-running flows there are. For one flow, an event-sourced process manager and a timers table on our existing Postgres is a few hundred lines and no new infrastructure. Once we had three, high-risk review, account deletion and follow-up reminders, we were rebuilding retries, timers, visibility and versioning each time, so a managed engine was cheaper. I would still keep health data out of it: workflows carry ids, and payloads are encrypted with our own codec.

**Interviewer:** Why not build your own orchestration engine?

**Candidate:** Because the parts that look easy are where the cost hides. Running steps in order is easy. Durable timers, retries with backoff, seeing every in-flight instance, and changing code while instances are mid-flight are where a home-grown engine spends years. If the domain needs something no engine provides, such as a planner that compiles a declarative description into steps, building your own can be right. For "do these steps, wait for a human, escalate on a deadline", I would buy and spend our time on the clinical logic.
