# Chapter 7 — Shipping Safely Every Day

## The story

Checkwell now has an event-sourced core, a workflow for the high-risk path, and a regulated process. It ships several times a week. One week shows that the process still has holes:

- **Monday.** The API team replaces the field `riskLabel` with a nested `risk { level, label }`. The new app reads the new shape. App 4.0, still on 15% of phones, crashes on the result screen.
- **Tuesday.** A configuration change sets the review escalation to `20h` instead of `2h`. Every test passes, because no test reads production configuration. It is noticed on Friday.
- **Wednesday.** On call, an engineer sees CPU at 30%, latency normal, error rate zero. Meanwhile HIGH reviews are running four hours late, because two clinicians are off sick. Nothing alerts.
- **Thursday.** A debug log line, added to chase a bug, prints the full pre-signed URL of a cough recording, valid for seven days. The log goes to a third-party log service.

Each of these is about *how* the team ships, not *what* it ships. The job description lists them directly: API development, testing strategy, CI/CD, observability and security, with the principal engineer "setting the standard for the wider team". This chapter goes through each with one question: **what stops this from reaching a patient?**

## Idea 1: you cannot upgrade the phones

A server can be redeployed in minutes. A phone app updates when its owner feels like it. At any moment, several app versions are calling the API.

![You cannot upgrade the phones](diagrams/07-api-versions.svg)

That changes the rules for the API:

- **Additive changes only.** Add `risk { level, label }`, keep `riskLabel`. Never remove or rename a field that a live app reads.
- **Tolerant readers.** Apps ignore fields they do not know, so the server can add fields freely. This has to be built into the app from version 1.
- **Contract tests per live version.** Each supported app version publishes what it expects from the API (a **consumer-driven contract**, for example with Pact). The server's build runs every live version's contract. Monday's crash would have failed the build.
- **Retire versions on purpose.** A minimum supported version, a forced-update screen, and a date. Then the old contract is removed and the old field can go.
- **Idempotency on writes.** `POST /checks` requires an `Idempotency-Key` header. Phones on trains retry. The server returns the same check for the same key instead of creating a second one (Chapter 1's "right result to the right person").

Versioning the URL (`/v2/checks`) is the heavy tool. It is right for a genuine change of meaning, and wrong as a habit, because each version is a second API to run, test and secure.

## Idea 2: tests shaped by risk

Checkwell's tests used to follow habit: lots of controller tests, a slow and flaky end-to-end suite, and nothing that read production config. The fix is to put the testing effort where the risks are.

![Tests shaped by risk, not by habit](diagrams/07-tests.svg)

- **Domain tests, many.** Event sourcing makes the rules easy to test: *given* these past events, *when* this command, *then* these new events or this rejection. Every rule of every aggregate is tested this way, and they run in milliseconds. Property-based tests check that `evolve` never throws, whatever valid order the events come in.

  ```scala
  test("REQ-14: HIGH without review cannot be released") {
    given(CheckStarted(...), AnalysisCompleted(High, "v3.1"))
      .when(ReleaseResult(now))
      .thenRejected(ReviewMissing)
  }
  ```
- **Model evaluation.** The frozen test set and per-subgroup thresholds from Chapter 6 run in CI like any suite, and gate a model release.
- **Contract tests.** For every live app version, and for every integration event another context consumes.
- **Workflow replay tests.** Real workflow histories from production (ids only, no health data) are replayed against the new workflow code. Any non-determinism (Chapter 5) fails the build before it can strand a patient's check.
- **End-to-end, few.** A handful, each tied to a top risk: two users checking at once and each seeing only their own result; a HIGH check going through review, escalation and fallback with timers shortened by test configuration.

And Tuesday's lesson: **configuration is code.** The escalation time is not a tuning knob. It is a clinical requirement (REQ-22: escalate after two hours). It lives in typed, validated configuration, reviewed like code, with a test that loads the *production* configuration and asserts the clinical values. Changing it is a design change, traced like any other.

## Idea 3: a pipeline that ships evidence

Chapter 6 said the evidence should be a by-product of normal work. The pipeline is where that happens.

![A pipeline that ships code and evidence together](diagrams/07-pipeline.svg)

Every merge goes through the same gates:

1. **Build** with unit and domain tests.
2. **Contracts**: apps and integration events.
3. **Trace check**: the traceability matrix is rebuilt. A requirement without a passing test fails the build.
4. **Security**: static analysis of the code (SAST) and of dependencies for known vulnerabilities (SCA).
5. **Sign**: the container image is signed, and a software bill of materials (SBOM) is generated, so "are we affected by this new vulnerability?" takes minutes.
6. **Staging**: end-to-end tests, workflow replay, dynamic security scanning (DAST) against the running system.
7. **Approval**: only for changes that touch strict-class items (the release rule, clinical review). Everything else flows without a human gate, because a gate on everything teaches people to click "approve" without reading.
8. **Canary**: a small share of traffic, with automatic rollback if the service's indicators (Idea 4) degrade.
9. **Full release**, and a **release record**: what shipped, every gate's result, who approved. Stored where nobody can edit it.

This is how a regulated team deploys daily. The gates are automatic, so they cost minutes. The human attention goes where harm is possible.

One more tool needs care: **feature flags**. They let you deploy code without releasing behaviour, which is useful. But in a medical device, a flag that changes clinical behaviour *is* a change to the device. Flipping it in production needs the same verification and record as a deploy. Checkwell keeps two kinds: operational flags (turn off a slow feature), owned by engineering, and clinical flags, which are part of change control and every flip is recorded as an event.

## Idea 4: measure the promises, not only the servers

Wednesday's problem: every server metric was green, while the thing that mattered, HIGH reviews within two hours, was failing. The servers were fine. The promise was broken.

![Measure the promises, not just the servers](diagrams/07-slos.svg)

The four promises from Chapter 1 become **service level indicators** (SLIs), measured from the events, and **objectives** (SLOs):

- **Timely**: 99% of HIGH checks reviewed within two hours, over 28 days. 99.5% of results visible to the user within 60 seconds.
- **Correct**: results released without a required review. Objective: zero.
- **Provable**: every released check has a complete audit chain (model version, review, release), checked by a daily job. Objective: 100%.
- **Private**: health data found in logs by an automated scanner. Objective: zero.

Two kinds of promise need two kinds of alert:

- **Promises with an error budget**, such as latency. A 99% objective allows 1% failure. Alerts fire on the **burn rate**, how fast the budget is being used. A common pattern is to page when the budget is burning many times faster than sustainable over the last hour (a sudden failure), and open a ticket when it burns moderately faster over days (a slow decline). This avoids paging for every slow request while catching real trouble fast.
- **Safety invariants**, which have no budget. One HIGH result released without review is an incident, whatever the month's statistics say. These alert on any single occurrence.

Wednesday's fix was not technical. The "HIGH reviewed within 2 h" alert paged the clinical operations lead as well as engineering, who called in a third clinician. **The alert should go to whoever can fix the cause**, and for a review backlog that is not an engineer.

For finding causes, the system uses the **correlation id** from Chapter 3 everywhere: in every event's metadata, every log line, every trace span, every workflow. One id follows a check from the phone, through analysis, review and release, to the notification. "What happened to C-81?" is a single search.

## Idea 5: where health data flows, and who may touch it

Thursday's leak happened because a log line was allowed to contain anything. Security and privacy start with knowing where the data goes.

![Where health data flows, and who may touch it](diagrams/07-trust.svg)

A simple **threat model** walks the data flow and marks trust boundaries: phone to API, API to each context, contexts to storage, anything to a third party. At each boundary, ask what could be spoofed, tampered with, leaked or denied. The answers become controls:

- **Least privilege per context.** Each context runs with its own cloud role and can only read its own data. Analysis can read media; Notification cannot.
- **Encryption with separate keys.** Media in S3 is encrypted with a key that only Capture and Analysis can use. Accounts has its own key (Chapter 2's crypto-shredding depends on per-user keys there).
- **Short-lived access.** The app uploads media with pre-signed URLs that expire in minutes, not days.
- **Logs and traces carry ids, never health data.** Structured logging with an *allow-list* of fields: a log call cannot include an arbitrary object, only named, approved fields. A scanner checks the log pipeline for anything that looks like health data or a signed URL, and alerts. Thursday's line would have been rejected by the logger and caught by the scanner.
- **Log reads, not only writes.** In health data, *who looked at* a check matters as much as who changed it. Every clinician view of a check is recorded. Unusual access patterns (a clinician viewing checks they were never assigned) alert.
- **Third parties are part of the boundary.** A log vendor, an analytics SDK in the app, a push provider: each one receives data, so each is assessed and given the minimum.

Security testing sits in the pipeline (SAST, SCA, DAST from Idea 3), plus regular external penetration tests. And the incident process includes privacy: Thursday's leak means purging the logs at the vendor, rotating anything exposed, assessing whether it is a notifiable data breach under the privacy law that applies, and adding the control that would have prevented it.

## Idea 6: change in steps that old and new code both survive

The last piece ties the book together. Checkwell has many things that outlive a deploy: app versions in the wild, events stored for years, read models, workflows waiting for hours. A change to any shared shape must work while old and new code run side by side.

![Change shape in steps that old and new code both survive](diagrams/07-expand-contract.svg)

The pattern is **expand and contract** (also called parallel change):

1. **Expand.** Add the new shape alongside the old one: a new field, a new column, a new event version. Old code ignores it.
2. **Write both.** New code writes old and new. Readers still use the old.
3. **Migrate readers.** Readers switch to the new shape. Old data is backfilled or upcast (Chapter 3).
4. **Contract.** Stop writing the old shape. Remove it only when nothing reads it: no live app version, no projector, no workflow history.

Each step is a separate deploy, and each can be rolled back alone. The same four steps work for API fields (Idea 1), database columns, integration events (Chapter 4) and workflow code (Chapter 5, where "nothing reads it" means "no running workflow started on the old code"). One ordering rule falls out: **deploy readers before writers.** A reader that understands the new shape must be live before anything starts producing it.

## Decision points

| Decision | Option A | Option B | Checkwell's choice |
|---|---|---|---|
| API evolution | **URL versions** (`/v1`, `/v2`). Clear. Costs: parallel APIs to run and secure. | **Additive changes + contract tests + retirement dates.** Costs: discipline, and app support for tolerant reading. | Additive by default. A new URL version only when the meaning changes. |
| Human approval in the pipeline | **On every release.** Feels safe. Costs: rubber-stamping, slow releases. | **Only for strict-class changes.** Costs: a reliable way to know which changes touch strict items. | Only strict-class. Detected from the files changed, using the software item map. |
| What to alert on | **Infrastructure** (CPU, errors, latency). Costs: blind to broken promises. | **Promises** (SLOs from events) plus safety invariants. Costs: building SLIs from domain events. | Promises first, infrastructure as diagnostics. Invariants page on any breach. |
| Clinical parameters | **Tunable config**, changed freely. Costs: Tuesday. | **Requirements**, with typed config, tests on production values and change control. | Requirements. |
| Logging | **Free-form.** Easy debugging. Costs: Thursday. | **Allow-listed structured fields + scanner.** Costs: slightly harder debugging. | Allow-listed. Ids are enough to find everything else through access-controlled tools. |

## In Kleppmann's book

| Idea in this chapter | Where in *Designing Data-Intensive Applications* (1st ed.) |
|---|---|
| Old and new clients at the same time; compatibility | Ch. 4, "Encoding and Evolution" (introduction: backward and forward compatibility) |
| Evolving service APIs | Ch. 4, "Modes of Dataflow": "Dataflow Through Services: REST and RPC" ("Data encoding and evolution for RPC") |
| Old data read by new code, new data by old code | Ch. 4, "Modes of Dataflow": "Dataflow Through Databases" |
| Software errors and human errors as main causes of failure | Ch. 1, "Reliability": "Software Errors", "Human Errors" |
| Measuring with percentiles, not averages | Ch. 1, "Scalability": "Describing Performance" |
| Making systems easy to operate and change | Ch. 1, "Maintainability": "Operability: Making Life Easy for Operations", "Evolvability: Making Change Easy" |
| Checking integrity continuously | Ch. 12, "Aiming for Correctness": "Trust, but Verify" |
| Protecting personal data | Ch. 12, "Doing the Right Thing": "Privacy and Tracking" |

## Check yourself

1. Which two practices from Idea 1 would have stopped Monday's crash from reaching users?
2. Why is the escalation time a requirement and not a setting? What test would have caught Tuesday's change?
3. Every server metric is green but HIGH reviews are late. Which indicator should have alerted, and who should it page?
4. Why do safety invariants have no error budget?
5. Describe the four steps to rename a field in an integration event that two other contexts consume.

## In the interview room

*The candidate answers as an engineer who set Checkwell's engineering standards.*

**Interviewer:** How do you evolve an API when you cannot force clients to upgrade?

**Candidate:** Additive changes only, tolerant readers in the app from day one, and consumer-driven contract tests for every app version we still support, run in the server's build. Removing anything follows expand and contract, with a published minimum version and a forced-update screen before the old shape goes. A new URL version is for a change of meaning, not a change of shape. And every write endpoint takes an idempotency key, because mobile networks retry.

**Interviewer:** What is your testing strategy?

**Candidate:** Driven by the risk file. The base is domain tests: given these events, when this command, then these events. They are fast, they read like the requirements, and each is tagged with the requirement it verifies. Then model evaluation on a frozen test set per subgroup, contract tests, workflow replay against real histories, and a few end-to-end tests, each tied to a top risk such as two users at once or the full escalation path. We also test the production configuration, because clinical parameters such as the escalation time are requirements, not settings.

**Interviewer:** How do you deploy daily in a regulated environment?

**Candidate:** By making the gates automatic and the evidence a by-product. Every merge runs tests, contracts, the traceability check, security scans and signing. Staging runs end-to-end and replay tests. Only changes that touch the strict-class items need a human approval. Releases go out as a canary with automatic rollback on the service indicators, and each release leaves an immutable record. The regulatory lead reviews the records and the process, not every commit.

**Interviewer:** Define SLOs for this system.

**Candidate:** From the user's promises, measured from domain events, not servers. 99% of HIGH checks reviewed within two hours. 99.5% of results visible within a minute. Those have error budgets and burn-rate alerts. Then invariants with no budget: zero releases without review, zero health data in logs, a complete audit chain for every released check. Those page on a single breach. The review-time alert also pages clinical operations, because a review backlog is usually a staffing problem, not a software one.

**Interviewer:** Someone finds a signed media URL in your logs at a third-party vendor. What do you do?

**Candidate:** Treat it as a privacy incident. Contain first: purge the logs at the vendor, and make sure the URL is expired or the object's access is revoked. Then assess: which records, how many people, could anyone have used it, and with the privacy lead, whether it is notifiable. Then fix the class of problem, not the line: an allow-listed structured logger that cannot log arbitrary objects, short-lived URLs, and a scanner on the log pipeline that alerts on anything resembling health data or a signature. Then the post-incident review, blameless, focused on why the system allowed it.

**Interviewer:** How do you change an event schema with workflows mid-flight and old app versions in the field?

**Candidate:** Expand and contract, one deploy per step, readers before writers. Add the new version alongside the old, write both, move readers over with upcasting for stored events, and only stop writing the old version when no projector, no running workflow and no supported app reads it. For workflows, "no longer read" means every execution that started on the old code has finished, which we can query. It takes longer than a single deploy, but each step is reversible on its own.

**Interviewer:** Feature flags: any concerns in a medical device?

**Candidate:** Yes. A flag that changes clinical behaviour is a change to the device, so flipping it needs the same verification and record as a deploy. We separate operational flags, owned by engineering, from clinical flags, which go through change control, and every flip is an event with who and why. We also remove flags quickly, because every flag doubles the states we must verify.

**Interviewer:** How would you raise these standards across several teams, not just your own?

**Candidate:** Make the right way the easy way, then make it visible. A service template that already has structured logging, tracing, the idempotency middleware, contract tests and the pipeline gates, so a new service starts compliant. Short written standards with the reason for each rule, and decision records when we choose between options. A simple scorecard per service: SLOs defined, contracts in place, trace check green. Then I spend my time pairing with teams on the first use, and reviewing designs early rather than code late. Standards that come with tools and reasons get adopted. Standards that come as documents get ignored.
