# Chapter 10 — Deep Dive: Workflow Engines and Temporal

Chapter 5 introduced sagas, durable timers and durable execution, and ended with Checkwell choosing Temporal for its high-risk path. This chapter opens Temporal up. It starts from the basics, because the model is unusual, and goes as far as the questions a panel asks once you have said "we used Temporal": how replay really works, what the timeouts mean, how you change code under running workflows, and when you would pick something else.

Version-dependent facts are dated. Temporal moves quickly; check the docs before quoting a limit.

## The technology in one page

**Temporal** is a durable execution platform. You write a **workflow** as ordinary code in a supported language (Java, Go, TypeScript, Python, .NET and others). Temporal makes that code survive crashes, restarts and deploys, and lets it wait for minutes or months.

The parts:

- **Workflow**: deterministic code that coordinates. It decides what happens next. It must not do I/O directly.
- **Activity**: ordinary code that does the work with side effects: calling a model, writing to a database, sending a push. Activities are retried by policy.
- **Temporal Service**: stores every workflow's **event history**, its timers and its task queues. Self-hosted or Temporal Cloud.
- **Workers**: your processes. They poll **task queues**, run workflow and activity code, and report results back.
- **Messages**: **signals** (send data in), **queries** (read state out), **updates** (send data in and wait for a result).

What it promises:

- A workflow's progress is never lost. After a crash, it resumes exactly where it was.
- Timers fire, even if they are months away and every worker restarted in between.
- Activities are retried according to a policy you control.
- One running workflow per workflow id, so starting the same workflow twice is rejected.

What it does not promise:

- **Exactly-once activities.** An activity can run more than once. Make it idempotent.
- **Freedom from determinism rules.** Breaking them breaks replay.
- **Painless code changes.** Changing workflow code under running executions needs a versioning strategy.
- **A place for large data.** Histories hold inputs and outputs; keep them small and pass references.

## Topic 1: the architecture

![Temporal: the service keeps state, your workers run code](diagrams/10-architecture.svg)

The Temporal Service has four roles. The **frontend** receives API calls. The **history** service owns each workflow's event history, its mutable state and its timers. The **matching** service runs **task queues**. The **visibility** store lets you list and search workflows. Under them is a **persistence** layer (Cassandra, Postgres or MySQL when self-hosted).

The key point: **the service never runs your code.** Your workers long-poll a task queue, receive a **workflow task** ("here is new history, decide what to do next") or an **activity task** ("run `analyse(C-81)`"), run it, and send the result back. The service records results in the history and schedules what comes next.

Two consequences:

- Your code, credentials and data access stay in your environment. Temporal Cloud stores histories, not your services.
- Worker capacity is your problem. If tasks wait in the queue, the service is fine but you need more workers. The metric to watch is **schedule-to-start latency**: how long tasks wait before a worker picks them up.

**What interviewers probe**

- *"What happens if every worker is down?"* Nothing is lost. Tasks wait in the queue, timers still fire and create tasks, and when workers return they pick up where they left off. Users see delay, not failure, as long as activity timeouts allow it.
- *"Self-host or Cloud?"* Self-hosting means operating the service and its database: upgrades, scaling, backups, on-call. For a small team, Cloud is usually cheaper in engineer time. The deciding questions are data residency and whether histories may leave your account, which is why payload encryption (Topic 8) matters.

## Topic 2: deterministic replay, precisely

Chapter 5 said the workflow is event sourced. Here is the mechanism.

![Workflow code emits commands; the service records events](diagrams/10-commands-events.svg)

When workflow code runs, it does not *do* anything directly. Calls like "run activity", "start timer" or "complete workflow" produce **commands**. The worker sends the commands to the service at the end of a workflow task. The service turns them into **events** in the history (`ActivityTaskScheduled`, `TimerStarted`) and later adds events for what happened (`ActivityTaskCompleted`, `TimerFired`, `WorkflowExecutionSignaled`).

**Replay** is running the workflow code from the start against the recorded history. Each time the code produces a command, the SDK checks it against the next matching event. If it matches, the SDK feeds the recorded result back in (the activity's result, the timer having fired) without doing anything again. When the code reaches the end of the history, it is in the same state as before the crash and continues live.

If the code produces a **different** command at some point, for example because someone added an activity call or changed an `if`, the SDK cannot match it and raises a **non-determinism error**. The workflow stops making progress until the code is fixed or the execution is reset.

Workers keep recently used workflows in memory (the **sticky cache**), so most workflow tasks do not replay from the start. Full replay happens after a worker restart or a cache eviction. That is why non-determinism bugs often appear only after a deploy: that is when replay happens.

Determinism rules, with the safe alternative from the SDK:

| Do not | Instead |
|---|---|
| Read the system clock | `Workflow.currentTimeMillis()` (time recorded in history) |
| Sleep with `Thread.sleep` | `Workflow.sleep` or `Workflow.await` with a timeout (durable timer) |
| Call a service, database or file | An activity |
| Use random numbers or UUIDs | `Workflow.randomUUID()` / `Workflow.newRandom()`, or an activity |
| Start your own threads | `Async.function` / `Promise` from the SDK |
| Iterate over unordered collections when the order changes behaviour | Sorted or ordered collections |
| Read changing global config | Pass it as input, or read it in an activity |

**What interviewers probe**

- *"Why does Temporal need determinism?"* Because state is rebuilt by re-running the code against the history. Same history must lead to the same decisions, or the rebuilt state is wrong.
- *"How do you catch non-determinism before production?"* Replay tests: download real workflow histories (with health data encrypted or stripped) and replay them against the new code with the SDK's replayer in CI. Any mismatch fails the build.
- *"A workflow is stuck on a non-determinism error in production. What now?"* Roll back the worker code so histories replay again. Then fix the change properly with versioning (Topic 6). As a last resort, **reset** the workflow to an earlier point in its history, which re-runs from there with the current code.

## Topic 3: activities, retries and timeouts

Activities are where the work, and the failure, happens. Four timeouts control them, and interviewers like to check that you know which is which.

![Four activity timeouts, measured from different points](diagrams/10-timeouts.svg)

- **Start-To-Close**: the maximum time for **one attempt**. Set it, always. It is how Temporal detects a worker that died mid-attempt.
- **Schedule-To-Close**: the maximum time for **all attempts together**, including waiting and retries. The overall deadline.
- **Schedule-To-Start**: the maximum time a task may wait in the queue. Rarely set; usually you want tasks to wait for workers rather than fail.
- **Heartbeat**: for long activities, the maximum gap between heartbeats. A missed heartbeat means the worker is presumed dead and the attempt is retried sooner than Start-To-Close would allow. Heartbeats can also carry progress, so a retry resumes instead of starting over.

**Retries.** Activities retry by default. The default policy (per Temporal's docs) is: first retry after 1 second, interval doubling each time, capped at 100 times the initial interval, with **unlimited attempts**. Workflows themselves do not retry by default. Unlimited attempts with no Schedule-To-Close means an activity can retry for ever, so in a clinical flow, set a deadline:

```java
ActivityOptions analyseOptions = ActivityOptions.newBuilder()
    .setStartToCloseTimeout(Duration.ofSeconds(30))      // one attempt
    .setScheduleToCloseTimeout(Duration.ofMinutes(10))   // all attempts
    .setRetryOptions(RetryOptions.newBuilder()
        .setInitialInterval(Duration.ofSeconds(1))
        .setBackoffCoefficient(2.0)
        .setMaximumInterval(Duration.ofMinutes(1))
        .setDoNotRetry(InvalidCaptureException.class.getName())   // will never succeed
        .build())
    .build();
```

When the activity finally fails, the workflow receives an `ActivityFailure` and decides: retry the business step differently, take the fallback path, or compensate.

**Idempotency.** An attempt can succeed at the target and still be reported as failed (the worker died after the call but before reporting). The next attempt runs it again. Every activity that changes something must be idempotent, using a key built from the workflow id and the business step (Chapter 5), never the attempt number.

**Local activities** run in the same worker process as the workflow, without a round trip through the task queue. Faster, for short calls, but with weaker guarantees and less visibility. Use them for quick lookups, not for side effects that matter.

**What interviewers probe**

- *"Which timeout detects a crashed worker?"* Start-To-Close, or Heartbeat for long activities. Schedule-To-Close is the overall business deadline.
- *"How do you stop retrying errors that will never succeed?"* Mark them non-retryable: throw an application failure flagged non-retryable, or list the error types in the retry policy.
- *"An activity sends a push notification. How do you avoid sending it twice?"* Pass an idempotency key (workflow id plus release version) and have the notification service record sent keys. Temporal cannot make an external side effect exactly-once; the receiver must.

## Topic 4: signals, queries and updates

A running workflow talks to the outside world through three kinds of message.

| Message | Direction | Waits for a result? | Recorded in history? | Checkwell use |
|---|---|---|---|---|
| **Signal** | in | no (fire and forget) | yes | `reviewCompleted(outcome)` from Clinical review |
| **Query** | out | yes (read-only) | no | "what step is C-81 on?" for the support screen |
| **Update** | in, with reply | yes | yes | clinician "claim this review": accept or reject, and say why |

**Updates** reached general availability in January 2025. They fill a gap: before them, "change the workflow and tell me if it worked" meant a signal followed by polling a query. An update runs a handler in the workflow and returns its result to the caller. It can have a **validator** that rejects the request before anything is written to history. A claim on an already-claimed review is rejected by the validator and leaves no trace.

There are limits on how many messages a workflow can receive (the docs list caps on total signals and updates per execution), which is one more reason long-lived workflows use continue-as-new (Topic 5).

**Signal-with-start** sends a signal and starts the workflow if it is not already running, in one call. It is useful when you do not know whether the workflow exists yet.

**What interviewers probe**

- *"Signal or update?"* Signal when the sender does not need an answer and throughput matters. Update when the caller needs to know whether the change was accepted, such as a clinician claiming a review.
- *"Can a query change state?"* No. Queries are read-only and are not recorded. A query handler that mutates state breaks determinism.
- *"Signals arrive while the workflow is busy. Are they lost?"* No. They are recorded in history and delivered to the handler in order. The workflow code must handle a signal arriving at any point, including before it starts waiting for it.

## Topic 5: long-running workflows and workflow ids

**Workflow id as a business key.** Checkwell starts the high-risk workflow with id `check-C-81`. Temporal allows only one running execution per id, so a second start (a retried API call, a duplicated event) is rejected rather than creating a second process. The **id reuse policy** controls whether a new run may use the id after the first has closed. Using business ids makes workflows easy to find, signal and deduplicate.

**History limits.** Every event is stored, and histories have a hard limit. Per Temporal's docs: **51,200 events or 50 MB**, with warnings at 10,240 events or 10 MB. A workflow that crosses the hard limit is terminated. A single check never comes close. A long-lived workflow does: Checkwell's **follow-up reminders**, one workflow per subject that sends a reminder every month for years, would grow without bound.

![Long-lived workflows: continue-as-new before history gets big](diagrams/10-continue-as-new.svg)

The answer is **continue-as-new**: the workflow completes its current run and atomically starts a new run with the same workflow id, a new run id and a fresh history, passing its state as input. To the outside, it is still `follow-ups-P-9f3a`. Inside, history stays short. A common rule is to continue-as-new after a set number of iterations, or when the SDK reports the history is getting large.

**Child workflows** are the other tool: split a big process into a parent that starts children, each with its own history. Use them for a natural sub-process with its own lifecycle, not just to dodge the limit.

**What interviewers probe**

- *"How would you model a subscription that runs for years?"* One workflow per subscription, waiting on timers and signals, with continue-as-new every so many cycles, carrying only the state the next run needs.
- *"Why not one workflow for all users?"* One workflow is one serial history, so it becomes a bottleneck and hits the history limit quickly. Workflows are cheap; use one per entity.

## Topic 6: changing code under running workflows

This is the question that separates people who have run Temporal in production from people who have read about it. A HIGH check started on Tuesday may still be waiting on Thursday when new code ships. Replaying Tuesday's history through Thursday's code must give the same commands.

![Three ways to change code while workflows are running](diagrams/10-versioning.svg)

**1. Patching in code.** Mark the change point so that old executions take the old branch and new executions take the new one. In the Java SDK:

```java
int v = Workflow.getVersion("second-opinion", Workflow.DEFAULT_VERSION, 1);
if (v == 1) {
  risk = secondOpinion.review(checkId, risk);   // new step, only for runs that reach here on new code
}
```

The first time a run reaches this line on new code, the version is recorded in its history, so replay always takes the same branch. Old runs, whose history has no marker, get `DEFAULT_VERSION` and skip the step. When no old runs remain, the old branch is deleted (and later the marker). Simple, but the code accumulates branches.

**2. Worker Versioning, pinned.** Instead of branching in code, run each **build** of your workers as a separate deployment version. A **pinned** workflow stays on the build it started on until it finishes. New workflows start on the new build. Old workers keep running until their workflows drain. No branches in code, but you run several builds at once, which matters if workflows last weeks. Temporal announced general availability of Worker Versioning in March 2026, after previews through 2025.

**3. Worker Versioning, auto-upgrade.** Workflows move to the new build as it rolls out. Only safe for changes that do not alter replay, or combined with patches. Temporal's docs recommend this mode over pinning for blue-green style deployments.

Long-running workflows that use continue-as-new have one more option: pick up the new build at each continue-as-new, because a new run has a fresh history. Temporal has been previewing direct support for this ("upgrade on continue-as-new") in 2026.

Whichever you choose, **replay tests in CI** are the safety net: recorded production histories against the new code.

**What interviewers probe**

- *"You need to add a step. Walk me through it."* Patch the change point, deploy, verify with replay tests, wait until every run started before the change has completed (a visibility query tells you), then remove the old branch in a later deploy.
- *"When would you pin instead of patch?"* When workflows are long and changes are large or frequent, so patches would pile up. The cost is running several worker builds side by side.
- *"Can you just reset broken workflows?"* Reset re-runs a workflow from a point in its history with current code. It is a recovery tool, not a deployment strategy, because activities after that point may run again.

## Topic 7: sagas and compensation in Temporal

Chapter 5's compensation pattern becomes plain code. The Java SDK includes a small `Saga` helper:

```java
Saga saga = new Saga(new Saga.Options.Builder().build());
try {
  String reviewId = reviews.assign(checkId);
  saga.addCompensation(reviews::unassign, reviewId);
  // ... wait for outcome, escalate, etc.
  check.release(checkId);                 // the pivot: no compensation after this
} catch (ActivityFailure | CanceledFailure e) {
  Workflow.newDetachedCancellationScope(saga::compensate).run();
  throw e;
}
```

Compensations run in reverse order of registration. Two details matter in an interview:

- **Cancellation.** When a workflow is cancelled (the user deleted their account), its normal scope is cancelled, so activities started there fail immediately. Compensations must run in a **detached cancellation scope**, as above, or they would be cancelled too.
- **Compensations are activities**, so they are retried and must be idempotent. "Unassign a review that is already unassigned" must succeed quietly.

The pivot from Chapter 5 is visible in code: nothing is registered after `release`. After that point, problems are handled forward, with corrections.

**What interviewers probe**

- *"What if a compensation fails?"* It is retried by its policy. If it still fails, the workflow should not swallow it: alert, record it, and leave the workflow in a visible failed state for a person to resolve. A failed compensation is a data inconsistency, not a log line.
- *"Parallel or sequential compensation?"* Sequential by default, because later steps often depend on earlier ones. Parallel only when steps are independent.

## Topic 8: operating it, and choosing an engine

**Operating Temporal in a health product.**

- **Payload encryption.** Inputs, results and signal payloads are stored in history. A custom **payload codec** (part of the data converter) encrypts them in your workers before they leave your environment. A **codec server** lets the Temporal UI decrypt them for authorised staff. Even then, pass ids, not health data.
- **Payload size.** Payloads have size limits. Put large data (media, model outputs) in your own storage and pass references.
- **Visibility.** Custom **search attributes** (risk level, review state) let support staff list "all HIGH checks waiting more than an hour" straight from Temporal.
- **Retention.** Closed workflow histories are kept for a namespace retention period, then deleted. For audit, the evidence must live in your own event store (Chapters 3 and 9), not in Temporal's history.
- **Metrics to watch.** Schedule-to-start latency (worker capacity), workflow task failures (often non-determinism), activity failure rate per activity, and the number of open workflows by type.

**Choosing an engine.**

![Choosing a workflow engine](diagrams/10-engines.svg)

- **Temporal**: workflows as code, strong for complex per-entity processes with long waits, branching and compensation. Costs: determinism rules, versioning discipline, a new platform.
- **AWS Step Functions**: workflows as a JSON state machine, fully managed, tightly integrated with AWS. Standard workflows can run for up to a year, and a callback pattern (task tokens) handles "wait for a human". Costs: logic that is awkward to express in JSON, AWS lock-in.
- **Camunda and BPMN engines**: processes as diagrams that business and clinical people can read and sign off. Strong for human tasks. Costs: a modelling tool and engine to learn; complex logic can be clumsy.
- **Airflow**: scheduled batch pipelines over data. Not designed for per-entity workflows that wait hours for a human. A common confusion in interviews.
- **Your own process manager**: an event-sourced aggregate per process plus a timers table. Full control, no new platform. Costs: building retries, visibility and versioning yourself.

Newer durable-execution products exist as well (Restate and DBOS, for example). The questions to ask do not change: how long do runs last, who needs to read the process, where must the data live, and who will operate the engine at 3 a.m.?

**What interviewers probe**

- *"Temporal or Step Functions?"* Step Functions if you are all-in on AWS, the flows are simple enough to read as a state machine, and you want zero platform operations. Temporal if the logic is complex, you want it in tested code in your own language, or you are not tied to one cloud.
- *"Temporal or Kafka-based choreography?"* Different tools. Kafka moves events between services; Temporal owns a process. Many systems use both: events in, Temporal workflows coordinating, events out.

## Rapid-fire questions

1. **Does the Temporal service run my code?** No. Workers do.
2. **What is in the history?** Every command result and external event: activity results, timers, signals, updates.
3. **Why must workflow code be deterministic?** State is rebuilt by replaying code against history.
4. **Can an activity run twice?** Yes. Make it idempotent.
5. **Default activity retry?** 1 s initial, ×2 backoff, max 100× initial, unlimited attempts (per the docs).
6. **Do workflows retry by default?** No.
7. **Which timeout should always be set?** Start-To-Close.
8. **Signal vs query vs update?** Write without reply; read-only; write with reply.
9. **History hard limit?** 51,200 events or 50 MB (warning at 10,240 / 10 MB).
10. **How to run for years?** Continue-as-new.
11. **How to add a step safely?** Patch (`getVersion` / `patched`) or Worker Versioning, plus replay tests.
12. **Where do compensations run on cancellation?** In a detached cancellation scope.
13. **How to keep health data out of Temporal?** Pass ids; encrypt payloads with a codec.
14. **Duplicate start for the same check?** Rejected: one running execution per workflow id.
15. **Is Temporal history your audit trail?** No. It has a retention period. The audit lives in your event store.

## At Checkwell

| Choice | Setting at Checkwell | Why |
|---|---|---|
| Hosting | Temporal Cloud, region chosen for data residency | No platform on-call for a small team |
| Workflow ids | `check-<id>`, `follow-ups-<subject>`, `deletion-<subject>` | Deduplicated starts, easy lookup and signalling |
| Payloads | Ids and risk levels only; encrypted with our codec; codec server for staff | Health data never readable outside our account |
| Analysis activity | Start-To-Close 30 s, Schedule-To-Close 10 min, non-retryable for invalid captures | Fast failure detection, bounded total wait, then fallback |
| Review wait | `Workflow.await` 2 h, escalate, 6 h, then safe fallback | Clinical deadlines from REQ-22 |
| Messages | Signal for review outcome; update with validator for claiming a review; query for support screen | Claims need an answer; outcomes do not |
| Long-lived flows | Follow-ups continue-as-new every 12 cycles | Stay far below history limits |
| Versioning | Patches for small changes; pinned Worker Versioning for larger ones; replay tests on every merge | Running checks never break on deploy |
| Compensation | `Saga` helper; compensations idempotent; run in detached scope on cancellation | Account deletion mid-review cleans up fully |
| Audit | Event store remains the record; Temporal histories are operational | Retention and evidence stay under our control |

## In Kleppmann's book

| Topic | Where in *Designing Data-Intensive Applications* (1st ed.) |
|---|---|
| Replaying a deterministic log to rebuild state | Ch. 11, "Databases and Streams": "Event Sourcing" ("Deriving current state from the event log") |
| Determinism as the condition for replicas and replay to agree | Ch. 9, "Consistency and Consensus": "Total Order Broadcast" ("Using total order broadcast", state machine replication) |
| Why not distributed transactions across services | Ch. 9, "Distributed Transactions and Consensus": "Atomic Commit and Two-Phase Commit (2PC)" |
| Timeouts, retries, and not knowing whether a request succeeded | Ch. 8, "Unreliable Networks": "Timeouts and Unbounded Delays" |
| Process pauses and dead workers | Ch. 8, "Unreliable Clocks": "Process Pauses" |
| One owner per key; rejecting a stale owner | Ch. 8, "The Truth Is Defined by the Majority": "Fencing tokens" |
| Idempotent operations and request ids | Ch. 11, "Processing Streams": "Fault Tolerance" ("Idempotence"); Ch. 12, "The End-to-End Argument for Databases" |
| Batch workflow schedulers (where Airflow fits) | Ch. 10, "MapReduce and Distributed Filesystems": "MapReduce workflows" |
