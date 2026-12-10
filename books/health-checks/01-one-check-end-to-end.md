# Chapter 1 — One Check, End to End

## The story

Asha is 34. On a Tuesday morning she opens the Checkwell app, holds her phone at arm's length for a 30-second face video, then coughs three times into the microphone. Fifty seconds later she sees a result.

Behind that minute, a few things happen:

1. The app uploads the video and the audio.
2. An AI model estimates her breathing rate from tiny chest and face movements, listens to the cough, and gives a **risk level**: low, medium or high.
3. Low and medium results go straight to Asha. A **high** result is first checked by a clinician, a doctor or nurse who works with Checkwell. Only then does Asha see it.
4. The result goes into her history, so next month she can see whether things are getting better.

Asha's model result was **high**. Dr Rao reviewed it at 11:30, saw the cough pattern was not worrying and the breathing rate was only slightly raised, and changed it to **medium** with a note. At 11:40 Asha got: *"Medium risk. Consider booking a GP visit this week."*

Now jump three months ahead. Asha writes in: *"Your app told me I was fine, and I ended up in hospital."* Or a regulator audits Checkwell. Or the clinical team wants to know how often doctors overrule model v3.1. In every case someone asks the same question:

> **What did we tell this person, why, and can we prove it?**

That question drives this whole book. It sounds like a reporting feature. It is really an architecture decision, and it has to be made on day one, because history you did not record cannot be recovered later.

## Idea 1: the whole system at a glance

Here is the system we will build up, chapter by chapter.

![One health check, end to end](diagrams/01-big-picture.svg)

- **Check API**: the front door. Checks who the user is, validates the upload, hands it on.
- **Check service**: owns the *story* of one check, from start to release. This is where most of the book happens.
- **Capture store**: the raw video and audio, in object storage (S3). Large files, not stored in the database.
- **Analysis**: runs the AI model. It is slow (seconds), sometimes fails, and its version changes every few weeks.
- **Clinician review**: people, not code. Takes minutes to hours. Sometimes nobody is on shift.
- **Notify**: tells the user, by push notification and in the app.
- **Event store and views**: every fact about every check, kept in order, and the screens built from those facts.

Notice what this system is *not*. It is not big. Even with a million checks a month, that is about one check every three seconds. Kafka-scale throughput is not the problem here. The hard problems are:

- **Correctness**: the right result reaches the right person, every time.
- **Proof**: being able to show, months later, exactly what happened and why.
- **Steps that take a long time**: a check can wait hours for a clinician, across restarts and deploys.
- **Change**: the model, the rules and the wording change often, and each change must be controlled.

Interviewers for a role like this are testing whether you can see that. A candidate who starts with "we'll need Kafka and Kubernetes" has missed the point. A candidate who starts with "the hard part is proving what we told each user" has found it.

## Idea 2: a table row forgets

The obvious way to store a check is one row in a table, updated as things happen.

![A table row keeps only the latest answer](diagrams/01-row-forgets.svg)

At 09:01 the row says HIGH, in review. At 11:40 someone runs an UPDATE and it says MEDIUM, released. The HIGH is gone. Now try to answer Asha's complaint:

- Was MEDIUM the model's answer or a clinician's?
- Who changed it, when, and why?
- Did Asha ever see HIGH? (If a bug released it early, she did.)
- Which model version produced the first answer?

The row cannot answer any of these. The UPDATE erased the history that the important questions need.

The usual first fix is an **audit table**: every time the row changes, a trigger or the code writes a copy of the old values into `check_audit`. This works, and many regulated systems run on it. But it has a weakness that matters here: the audit table is a **second copy** of the truth, written as a side effect. A code path that forgets to write it, a bulk fix that bypasses the trigger, or a migration that changes a column will silently make the two disagree. The day you need the audit is usually the day you find the gap.

## Idea 3: store facts, build views

Flip it around. Instead of storing the *current state* and keeping history on the side, store the **history as the truth**, and work out the current state from it.

![Facts on the left, views built from them on the right](diagrams/01-facts-vs-views.svg)

Each thing that happens to a check is recorded as an **event**: a small, named, past-tense fact. `CheckStarted`. `AnalysisCompleted (HIGH, model v3.1)`. `ReviewCompleted (MEDIUM, Dr Rao, reason)`. Events are only ever **added to the end**. Nothing is updated, nothing is deleted.

Everything else is a **view**, also called a **projection** or **read model**, built by reading the events in order:

- **Asha's screen** only needs the latest released result.
- **The clinician queue** needs every check that has a `ReviewAssigned` but no `ReviewCompleted`.
- **The audit report** needs everything.

This is called **event sourcing** (the events are the source of truth), and keeping separate models for writing and reading is called **CQRS**, Command Query Responsibility Segregation. Chapters 3 and 4 explain both properly. For now, hold on to the one-line rule:

> **Lose a view and you can rebuild it from the facts. Lose a fact and it is gone for good.**

So the audit trail is not a side table that might drift. It *is* the data. If the audit is wrong, the product is wrong too, and you will notice.

This is not free. Reading "the current state of check C-81" now means replaying its events. Views are updated a moment *after* the event is written, so a screen can be briefly out of date. Changing what an event means is hard, because old events never change. Chapters 3 and 4 are about paying these costs well.

## Idea 4: four promises

Every system makes promises. For a traffic map, the main ones are speed and uptime. A health check makes four, and they are not equally weighted.

![Four promises Checkwell makes on every check](diagrams/01-four-promises.svg)

1. **Correct.** The right result, for the right check, to the right person. Showing Asha someone else's result is far worse than showing her nothing.
2. **Provable.** For any result: what was shown, when, which model version produced it, who reviewed it and why. This is the question from the story.
3. **Timely.** The model answer in under a minute. A high-risk review within a few hours, including at weekends. A late warning can be as harmful as a wrong one.
4. **Private.** Face video and cough audio are health data. Only people and services that need them can see them, and they never leak into logs, analytics or test data.

When these conflict, the order matters. If the analysis service is down, Checkwell should say "we can't give you a result right now" rather than guess. **Correct and Provable beat Available.** That one sentence will decide many design choices later: when to fail closed, when to retry, when to wait for a human.

## Idea 5: what you claim decides how you must build

The last idea is not technical, and it is the one most engineers have never met.

![What you claim decides how you must build](diagrams/01-intended-purpose.svg)

Regulators such as the TGA in Australia and the FDA in the US do not regulate *technology*. They regulate **intended purpose**: what the product claims to do. The same model, with the same code, can be:

- **a wellness product**: "See how your breathing changes over time." Generally lower regulatory burden.
- **a medical device**: "Flags possible respiratory illness." Software that is itself a medical device is called **SaMD**, Software as a Medical Device, and it must follow medical device rules.

So one line of marketing copy can change the engineering process. That is why a principal engineer in health tech must understand the product's claims, not just its code.

If the software is a medical device, the standard most teams follow for the software life cycle is **IEC 62304**. It sorts software into **safety classes** by the worst harm a failure could contribute to:

- **Class A**: no injury possible.
- **Class B**: non-serious injury possible.
- **Class C**: death or serious injury possible.

The higher the class, the more design documentation, review and testing is required. Two other standards sit beside it: **ISO 14971** for risk management (what could go wrong, how bad, how likely, what you do about it) and **ISO 13485** for the company's quality management system.

The job description puts it well: *design controls, risk management and traceability are part of everyday engineering, not a separate compliance function.* In practice that means:

- every requirement can be traced to the code that implements it and the test that proves it;
- every risk ("model misses a high-risk cough") is traced to the control that reduces it ("high results always go to a clinician") and to the test of that control;
- every release records what changed and the evidence that it was checked.

Chapter 6 covers this in depth. For now, notice how well it fits Idea 3. A system that records every fact, in order, with who and why, already holds most of the evidence a regulated process asks for.

## Decision points

| Decision | Option A | Option B | Checkwell's choice |
|---|---|---|---|
| How to store a check | **Current-state row + audit table.** Familiar, simple queries, every ORM supports it. Costs: the audit is a second copy that can drift. | **Event sourced.** History is the truth, audit cannot drift, views can be rebuilt. Costs: new skills, eventual consistency in views, event versioning. | Event source the **Check** only. User profiles, settings and content stay as normal tables. Use event sourcing where history *is* the product, not everywhere. |
| How many services at the start | **Many microservices.** Independent deploys and scaling. Costs: a five-person team spends its time on networking, deployment and tracing. | **Modular monolith.** One deployable with strict internal borders. Costs: discipline needed to keep the borders real. | Modular monolith with the borders from Chapter 2. Split out a service only when it has a real reason: different scaling (Analysis needs GPUs), different release pace, or a separate safety class. |
| Wellness or medical claim | **Wellness.** Faster launch, lighter process. Costs: limits what the product can say and do. | **Medical device.** Can make clinical claims. Costs: a quality system, design controls, slower change. | A product and regulatory decision, not an engineering one. Engineering's job is to build so that moving up a class does not mean a rewrite: traceability and evidence from day one. |
| When unsure, show a result or not | **Fail open.** Show the model's answer even if review is unavailable. | **Fail closed.** Hold the result and tell the user it is delayed. | Fail closed for HIGH results. Correct and Provable beat Available. |

## In Kleppmann's book

| Idea in this chapter | Where in *Designing Data-Intensive Applications* (1st ed.) |
|---|---|
| Judging a system by what it must promise | Ch. 1, "Reliability", "Scalability", "Maintainability" |
| Storing changes as immutable events | Ch. 11, "Databases and Streams": "Event Sourcing" |
| Current state as something derived from a log | Ch. 11, "Databases and Streams": "State, Streams, and Immutability" |
| Several views from one source of truth | Ch. 12, "Data Integration": "Combining Specialized Tools by Deriving Data" |
| Correctness and checking that data is right | Ch. 12, "Aiming for Correctness": "Trust, but Verify" |
| Health data, privacy and responsibility | Ch. 12, "Doing the Right Thing": "Privacy and Tracking" |

## Check yourself

1. Checkwell sees one check every three seconds. Why is scale not the main design problem? What are the main problems?
2. An audit table records every change to the `checks` table. Give two ways the audit table and the real data could end up disagreeing.
3. The clinician queue view is accidentally deleted. What do you do, and what would you have done if the events had been deleted instead?
4. The analysis service is down. A user's check is waiting. What should the user see, and which promise drives that answer?
5. Marketing wants to change "track your breathing" to "detect chest infections early". Why must engineering care?

## In the interview room

*The candidate answers as an engineer who designed Checkwell's system.*

**Interviewer:** Give me the system in two minutes.

**Candidate:** A user records a short face video and a cough. We store the media in object storage and start a check. An AI model gives a risk level. Low and medium go straight to the user. High goes to a clinician first, who can confirm or change it. Then we notify the user and update their history. The check itself is event sourced: every step is an appended event, and the user screen, the clinician queue and the audit report are views built from those events. The volume is small. The design is driven by correctness, provability and long-running human steps, not throughput.

**Interviewer:** Event sourcing is a big commitment for a startup. Why not Postgres with an audit table?

**Candidate:** For most of the product we do use plain Postgres tables. Profiles, settings and content are CRUD. We event source only the check, because there the history *is* the product: the clinician's override, the model version and the release time are what we must prove later. An audit table would be a second copy written as a side effect, and the risk is that it drifts from the real data without anyone noticing. With events, the audit is the data. The cost is real: views lag slightly behind, event schemas are hard to change, and the team needs to learn the pattern. I would limit it to the one area where it pays.

**Interviewer:** What is the single hardest part of this system?

**Candidate:** The high-risk path. It crosses a slow model, a human who may not be available, a notification that might fail, and a deploy that might happen in the middle. It can run for hours. We must never lose a check, never release a high result before review, and never notify twice with different answers. That is a long-running workflow with a safety rule inside it, which is why we treat it with an explicit orchestrator and timers rather than a chain of callbacks.

**Interviewer:** How do you make sure a result never goes to the wrong person?

**Candidate:** The check id is created server-side and tied to the authenticated user when the check starts, and every later event carries that id. The user's result view is keyed by user id and only ever filled from that user's checks. The notification looks up the recipient from the check, never from the request. Uploads carry an idempotency key, so a retry from a flaky phone network cannot create a second check or attach media to the wrong one. And we have an end-to-end test that runs two users through checks at the same time and asserts each sees only their own result. That test is traced to a risk in the risk file.

**Interviewer:** Product wants to change the copy from "track your breathing" to "detect chest infections early". What do you do?

**Candidate:** I would stop it going out as a copy change. It changes the intended purpose, which can change whether we are a medical device and which safety class applies. I would bring it to the clinical and regulatory leads with a short note: what the claim implies, what evidence we would need for it, and what it changes in our process. If we go ahead, it becomes a planned change with risk analysis and validation. Engineering does not decide the claim, but it should be the first to notice when a claim is changing.

**Interviewer:** The analysis service is down on a Saturday. What does the user see?

**Candidate:** "We couldn't complete your check right now. We'll notify you when your result is ready." The check is not lost: it is recorded as started with media stored, and the workflow retries analysis with backoff. If it cannot complete within an agreed time, we tell the user plainly and suggest they redo it later or seek care if they feel unwell. We never fill the gap with a guess. Correct beats available here.

**Interviewer:** How would you explain to the CEO why this audit requirement shapes the architecture?

**Candidate:** I would skip the patterns and use the story. "Three months from now, a user says our app told her she was fine. We'll need to show exactly what we told her, when, which version of our AI produced it, and which doctor reviewed it. If we store only the latest answer, that history is gone and no amount of money gets it back. So we record every step as it happens, and build the app's screens from that record. It costs us a little more engineering up front, and it means we can answer a regulator, a journalist or a lawyer on the same day." Then I would give the one trade-off they need to know: it takes the team a few weeks longer to set up.

**Interviewer:** You join as principal engineer. What do you do in your first month?

**Candidate:** Listen and map before changing anything. I would trace one real check end to end through the code and the logs, and see where the truth lives and where it can be lost. I would read the risk file and the intended purpose statement, and talk to the clinical lead, product and every engineer. From that I would write a short document: the three biggest risks to correctness and provability, and what I propose for each, with effort. Then pick one small, visible fix and ship it with the team, so the first thing I change is something they can see working.
