# Chapter 2 — Drawing the Borders

## The story

Checkwell has five engineers, one clinical lead and a deadline. The first version of the code has one big `Result` class. It holds the model's breathing rate, the cough score, the risk level, the clinician's note, the wording shown to the user, and a status field with eleven possible values.

Three things go wrong in the same month:

1. The ML team adds a new field to the model output. A test in the notification code fails, because notifications serialise the whole `Result`.
2. A clinician overrides a HIGH to MEDIUM. A bug in a status update writes the model's risk back over the clinician's, and the user sees HIGH.
3. A user asks Checkwell to delete their data. Their name and email turn out to be copied into the `Result`, into log lines and into the analytics export.

None of these is a hard bug. All three come from one cause: **nobody decided where one part of the system ends and the next begins.** This chapter is about drawing those borders, and about choosing what lives inside each one.

## Idea 1: tell the story on a wall before you draw boxes

The fastest way to find borders is not to start with boxes and arrows. It is to get the people who know the domain into a room and tell the story of a check as a **timeline of things that happen**. This is called **event storming**.

![Event storming: the check's story on one wall](diagrams/02-event-storming.svg)

The rules are simple:

- **Events** (grey here, orange sticky notes in real life) are facts in the past tense: `Check Started`, `Analysis Completed`, `Result Released`. Everyone writes them, then you put them in time order.
- **Commands** (white) are the requests that cause events: `Start check`, `Record review`. Each command comes from someone: a user, a clinician, or the system itself.
- **Policies** (dashed) are rules of the form "whenever this happens, do that": *whenever analysis completes with HIGH, request a review.*
- **Hot spots** (black) are open questions and arguments. *What if nobody is on shift? What happens to a check if the user deletes their account halfway through?*

Why it works: engineers think in tables and services, clinicians think in patients and decisions, and product thinks in screens. A timeline of past-tense facts is the one language all three can check. When the clinical lead says "no, we never release before the reviewer *signs*, not when they *open* the case", you have just found a missing event (`Review Signed`) and a safety rule, before writing any code.

The hot spots are the most valuable output. Each one is either a design decision to make or a risk for the risk file (Chapter 6). "Nobody on shift" becomes the timeout design in Chapter 5.

## Idea 2: the same word means different things

Look at the word **result** across the wall.

![One word, three meanings](diagrams/02-one-word.svg)

- To the **Analysis** team, a result is model output: a breathing rate, a cough score, a probability, a model version.
- To **Clinical review**, a result is an *assessment*: a risk level, a reason, a reviewer's name, and whether it overrides the model.
- To the **Check** and the user, a result is *what we said*: the wording on the screen, when it was released, and which version of the wording was used.

The `Result` class tried to be all three. So a change to one meaning broke the others, and a field from one meaning (the model's risk) could overwrite a field from another (the clinician's risk).

The fix is to accept that they are three different models with three owners. Each part of the system where words have one clear meaning is a **bounded context**. Inside it, the team uses one consistent vocabulary, the **ubiquitous language**, in code, in tests and in conversation. If the clinical lead says "assessment", the class is called `Assessment`, not `ResultV2`.

How do you find the borders? Listen for these signals:

- **The same word with different meanings** (result, review, patient).
- **Different people who own the decision** (data scientists vs clinicians).
- **Different rates of change** (the model changes every few weeks, the release rule almost never).
- **Different rules about risk and data** (anything touching names and emails vs anything touching only health measurements).

## Idea 3: a map of the contexts

Here are Checkwell's contexts and how they talk.

![Checkwell's bounded contexts](diagrams/02-context-map.svg)

- **Accounts** knows who a user is: name, date of birth, contact details. It is the only place with this personal data.
- **Capture** stores media and knows nothing about medicine.
- **Analysis** runs the model and owns model output.
- **Clinical review** owns the queue, assignments and assessments.
- **Check** owns the story of one check and the most important rule in the company: *a HIGH result is never released before a review outcome.*
- **Notification** sends messages and knows nothing about risk.

Two rules hold the map together:

1. **Contexts talk through ids and published events, never through each other's tables.** Check does not read the Clinical review tables. Clinical review publishes `ReviewCompleted`, and Check reacts to it. Each context can change its tables freely, as long as its published events stay compatible.
2. **Anything outside your control gets a translator.** The model may come from an external vendor or from a research team that changes formats often. An **anti-corruption layer** sits between them and Analysis: a small piece of code that turns *their* format into *our* model output. When the vendor renames a field, one translator changes and nothing else does.

A note on Chapter 1. There we drew every fact about Asha's check in one list. Now you can see those facts belong to different contexts. `ReviewAssigned` belongs to Clinical review. `ResultReleased` belongs to Check. The single list in Chapter 1 was a *view* across them, which is exactly what an audit report is.

## Idea 4: an aggregate is drawn around a rule

Inside a context, the next question is: which pieces of data must change together, in one transaction?

The DDD answer is the **aggregate**: a cluster of data that is always changed as one unit, through one entry point, so that its rules always hold. The key idea is that **you draw an aggregate around a rule, not around a noun.**

![The Check aggregate: one rule, one boundary](diagrams/02-aggregate.svg)

Checkwell's hardest rule is "a HIGH check is released only after a review outcome." To enforce it, one piece of code must see, at the same moment, the model risk, the review outcome and whether a result has already been released. So those live together in the **Check aggregate**. Releasing a result is a command on that aggregate, and the aggregate refuses it if the rule would break.

What is *not* inside:

- **The user.** The check holds the user's id, not the user. Changing someone's email has nothing to do with any check rule.
- **The media.** Megabytes of video in a transaction would be absurd. The check holds a reference to the S3 object.
- **The review itself.** Clinical review has its own **Review** aggregate, with its own rules: who can claim it, notes, signing. The Check only needs the *outcome*.
- **The clinician.** Referenced by id.

Three guidelines follow, and interviewers like to hear them:

- **Keep aggregates small.** A big aggregate means more people competing to change the same thing, and more conflicts. If two clinicians editing different reviews ever block each other, your aggregate is too big.
- **Reference other aggregates by id.** Never hold another aggregate's object, because then you are tempted to change it in the same transaction.
- **One transaction changes one aggregate.** Changes that span aggregates happen through events, one after another. That is eventual consistency, and Chapters 4 and 5 deal with it.

In an event-sourced system (Chapter 3), one aggregate is also one **stream** of events. "One transaction, one aggregate" becomes "one append, one stream", which is much simpler to make safe.

## Idea 5: rules that cross the border

Some rules do not fit in one aggregate. Checkwell's clinical lead wants: **no clinician should have more than 20 open reviews**, so that nobody is overloaded and no review sits too long.

![Two valid steps that together break a rule](diagrams/02-write-skew.svg)

Each review is its own aggregate. Two assigners run at the same moment. Both read "Dr Rao has 19 open", both decide one more is fine, and both assign. Now she has 21. Each step was valid alone. Together they broke the rule. This is called **write skew**, and it is exactly the on-call doctors example in Kleppmann's book.

There are three ways out, and choosing between them is a real design decision:

1. **Make the rule its own aggregate.** Create a **Clinician workload** aggregate (per clinician) that every assignment must go through. Assignments to one clinician are now serialised, and the rule holds. Cost: one more aggregate, and it becomes a bottleneck if one clinician is very busy.
2. **Let the database enforce it.** In a modular monolith on Postgres, lock the clinician's row (`SELECT ... FOR UPDATE`) or run the assignment at the `SERIALIZABLE` isolation level. Cost: only works while both pieces of data are in one database.
3. **Allow it briefly, then correct.** Let it happen and have a process that notices 21 and reassigns one. Cost: the rule is sometimes broken for a few seconds.

How do you choose? Ask **what it costs if the rule is broken for a moment.** 21 reviews for a few seconds harms nobody, so option 3, or option 1 for simplicity, is fine. "A HIGH result released before review" could harm a person, so that rule lives *inside* one aggregate, where it can never be broken even briefly. Matching the strength of enforcement to the harm of breaking the rule is the kind of judgment a principal-level interview is looking for.

## Idea 6: keep who-you-are apart from what-we-found

The third problem in the story was personal data copied everywhere. The fix is part of the data model, not a clean-up job.

![Keep identity apart from health facts](diagrams/02-pseudonym.svg)

- **Accounts** holds the name, date of birth and contact details, plus a mapping from user id to a **pseudonym** (a random subject id like `P-9f3a`).
- **Check, Analysis and Clinical review** only ever see the pseudonym. Their events say `subject: P-9f3a`, never "Asha".
- Clinicians who need to know who the person is ask Accounts through a single, logged access path.

This buys three things:

- **Smaller blast radius.** A leak of the analysis database exposes health measurements without names.
- **Deletion that works with append-only data.** Events are never rewritten (Chapter 3). If a user asks to be forgotten, you delete the link and, with a technique called **crypto-shredding**, the encryption key for their personal fields. The events stay, but no one can connect them to a person. Chapter 9 goes deeper, including the conflict with medical record retention rules.
- **Clear borders for privacy.** Only one context is "PII-heavy", so its access rules, logging and reviews can be strict without slowing everything else down.

Two smaller data modelling habits matter for health data too:

- **Two times on every fact.** `occurred_at` (when it happened, for example on the phone) and `recorded_at` (when the server stored it). Phones have wrong clocks and go offline. The audit needs both.
- **Ids created by the server.** The check id is created when the server accepts the check and is tied to the authenticated user right there. A phone can send an idempotency key, but it never chooses whose check it is.

## Decision points

| Decision | Option A | Option B | Checkwell's choice |
|---|---|---|---|
| Where to draw contexts | **By technical layer** (API, service, data). Familiar. Costs: every feature touches every layer, and words leak between meanings. | **By language and ownership.** Costs: needs domain conversations and discipline. | By language and ownership, found through event storming with the clinical lead in the room. |
| Review inside Check, or its own aggregate | **Inside Check.** One transaction for everything. Costs: clinicians' notes and claims contend with releases. Big aggregate. | **Separate Review aggregate.** Small, independent. Costs: Check learns the outcome by event, a moment later. | Separate. Check only needs the outcome, and the release rule waits for it. |
| How to enforce "max 20 open reviews" | **Strict**: workload aggregate or database lock. | **Eventual**: allow, detect, correct. | Workload aggregate, because it is simple and the volume is low. If it became a bottleneck, eventual would be acceptable, since breaking it briefly harms nobody. |
| Database per context or shared | **Shared Postgres, schema per context.** Cheap, one backup, one connection pool. Costs: tempting to join across schemas. | **Database per context.** Hard borders. Costs: more infrastructure for a five-person team. | Shared Postgres with one schema per context, no cross-schema queries, and an automated architecture test that fails the build if one context imports another's internals. |
| Personal data in events | **Name and email in events.** Convenient. Costs: impossible to erase from append-only data, and wide exposure. | **Pseudonym only.** Costs: a lookup when a person's identity is needed. | Pseudonym only. |

## In Kleppmann's book

| Idea in this chapter | Where in *Designing Data-Intensive Applications* (1st ed.) |
|---|---|
| Choosing a data model to fit the domain | Ch. 2, "Relational Model Versus Document Model" |
| Ids and references between records | Ch. 2, "Many-to-One and Many-to-Many Relationships" |
| One transaction around the data a rule needs | Ch. 7, "The Slippery Concept of a Transaction" |
| Two valid writes breaking a rule (on-call doctors) | Ch. 7, "Weak Isolation Levels": "Write Skew and Phantoms" |
| Strict vs eventual enforcement of constraints | Ch. 12, "Aiming for Correctness": "Enforcing Constraints" |
| Contexts talking through published events | Ch. 4, "Modes of Dataflow": "Message-Passing Dataflow" |
| Keeping personal data contained | Ch. 12, "Doing the Right Thing": "Privacy and Tracking" |

## Check yourself

1. In event storming, what is the difference between a command, an event and a policy? Give one Checkwell example of each.
2. Name two signals that a single class like `Result` should be split across contexts.
3. Why is the clinician's review a separate aggregate from the check? What does the check need to know about it, and when?
4. Two assigners both give Dr Rao her 20th review at the same moment. Name the problem and two ways to prevent or handle it. Which fits Checkwell, and why?
5. A user asks for their data to be deleted, but check events are never changed. How does the pseudonym design help?

## In the interview room

*The candidate answers as an engineer who designed Checkwell's system.*

**Interviewer:** How did you decide where the service boundaries were?

**Candidate:** We did not start from services. We ran an event storming session with the clinical lead, product and the engineers, and laid out the life of one check as past-tense events. The borders showed up as places where the language changed. "Result" meant model output to data science, an assessment to clinicians and a message to the user. Those became three contexts. We also looked at who owns each decision and how often each part changes. The model changes every few weeks, the release rule almost never, so they should not share code.

**Interviewer:** Then why is it a monolith?

**Candidate:** A modular monolith. The contexts are real, with their own schemas, their own events and no imports of each other's internals, enforced by an architecture test in the build. But with five engineers, separate deployables would cost us more in networking, tracing and deploy pipelines than they would give back. We split out a service when there is a concrete reason. Analysis was the first, because it needs GPUs and releases on the model team's schedule.

**Interviewer:** How big is your Check aggregate, and how did you decide?

**Candidate:** It is drawn around one rule: a HIGH result is never released before a review outcome. So it holds the status, the model's risk, the review outcome and the released result, and nothing else. The user, the media and the review are referenced by id. Review is its own aggregate in the Clinical review context, because clinicians claiming and annotating reviews should never contend with releases. My test for "too big" is contention: if two people doing unrelated things can conflict on the same aggregate, it should be split.

**Interviewer:** How do you enforce a rule that spans aggregates, like a cap on open reviews per clinician?

**Candidate:** First I ask what it costs to break it for a few seconds. For the review cap, almost nothing, so I would not use a distributed lock. We route assignments through a small workload aggregate per clinician, which serialises them. If that became a hotspot, I would accept eventual enforcement with a process that reassigns over the limit. The release rule is different. Breaking it even once could harm someone, so it lives inside a single aggregate where it is checked atomically. The strength of enforcement should match the harm.

**Interviewer:** The model comes from an external vendor who changes their output format without warning. How do you protect yourself?

**Candidate:** An anti-corruption layer. All vendor responses go through one translator that maps them to our own model output type, with our own names and units, and validates them. If a field is missing or out of range, the translator rejects the output and the check goes down the "analysis failed" path, rather than an odd value reaching a user. We also record the raw vendor response and the vendor model version against the check, because the audit needs to show what the vendor actually returned.

**Interviewer:** Event sourcing means you never change events. How do you handle a request to delete someone's data?

**Candidate:** We designed for it in the data model. Health events carry only a pseudonymous subject id. Names and contact details live in the Accounts context, and personal fields are encrypted with a per-user key. To erase someone, we delete the link and the key, which makes the remaining events anonymous without rewriting them. There is a real tension with medical record retention rules, which may require us to keep clinical records for years. That is a decision for legal and clinical leads, and the design lets us honour either answer.

**Interviewer:** Your clinicians have never done event storming. How do you run the session?

**Candidate:** I keep it about their work, not our software. I start with one real, anonymised check and ask them to tell me what happens, in the past tense, on sticky notes. Engineers are asked to listen more than talk for the first hour. Every disagreement goes on a hot-spot note instead of being settled on the spot, so nobody feels shut down. At the end I read the timeline back in their words and ask what is wrong with it. The most useful corrections come from the people who were quietest, so I ask them directly.

**Interviewer:** A year in, what tells you a boundary was drawn in the wrong place?

**Candidate:** Three signals. Features that always need changes in two contexts at once. Events that exist only so one context can read another's internal state. And teams that have to coordinate releases. Any one of those means the two contexts are really one, or the line is in the wrong place. Moving a boundary is expensive, so I would gather evidence over a few months and write a short proposal, not move it on a hunch.
