# Chapter 6 — Software That Can Hurt Someone

## The story

Checkwell's board makes a decision. The app will stop saying "see your breathing trends" and start saying **"flags possible respiratory illness and tells you when to see a doctor."** Clinicians trust it, users want it, and partners will pay for it. It also means, as Chapter 1 warned, that Checkwell is now building a **medical device**.

A regulatory lead, Meera, joins. In her first week she runs a mock audit with one question:

> "Show me how you know a HIGH result is always reviewed before release. Which requirement says so, which code does it, which test proves it, which release shipped it, and who approved that release?"

The engineers know the answer. The rule is in `Check.decide()`, there is a test, it shipped months ago. But proving it takes two people two weeks of digging through tickets, chat threads and old pull requests. Half the links are guesses.

Meera's verdict: "The engineering is good. The evidence is a mess." The team's fear is that the fix is a mountain of paperwork that slows everything down.

This chapter is about the other way: making **design controls, risk management and traceability part of everyday engineering**, so that the answer to Meera's question is a ten-minute query, not a two-week dig.

*A note on sources: the standards below are described at the level of their public summaries. Regulated teams work from the standards themselves, and the exact clauses matter.*

## Idea 1: a risk is a path from a fault to a person

Engineers think in bugs. Medical device risk management, defined by the standard **ISO 14971**, thinks in **harm to people**, and it is precise about how one becomes the other.

![From a software fault to a person harmed](diagrams/06-harm-chain.svg)

- A **hazard** is a potential source of harm: *the model underestimates breathing rate.*
- A **sequence of events** turns it into a **hazardous situation**, where a person is exposed: *the video is filmed in dim light, the user really has a chest infection, the result says LOW, the user feels reassured.*
- The situation may lead to **harm**: *treatment is delayed by days.*

**Risk** combines how likely the harm is with how severe it is. The likelihood has two parts: how likely the sequence leads to the hazardous situation (often written P1), and how likely that situation leads to harm (P2).

This framing changes what engineers look for. A bug that crashes the history screen is annoying but probably has no path to harm. A bug that shows a stale result after a clinician changed it (Chapter 4) has a short, direct path. **A bug is not yet a risk. A risk is a path from a bug to a person.** The risk file is the list of those paths.

How do you find them? The same way as Chapter 2: walk the story. For every step of a check, ask *"what if this is wrong, late, missing, duplicated, or shown to the wrong person?"* Event storming hot spots become entries in the risk file. Clinicians must be in the room, because only they can judge P2 and severity.

## Idea 2: estimate, then control in a fixed order

Each risk is estimated, usually on a matrix of severity against probability. The company defines in advance, in its risk management plan, which cells are acceptable, which must be reduced as far as practicable, and which are unacceptable.

![Estimate, then control in a fixed order](diagrams/06-risk-matrix.svg)

Then the risk is **controlled**. ISO 14971 sets an order of preference, and it is worth knowing by heart:

1. **Inherently safe design.** Remove the path. *Every HIGH result is reviewed by a clinician before release. Videos too dark to analyse are rejected at capture, before the model ever sees them.*
2. **Protective measures.** Detect and stop the path when it starts. *Durable timers escalate overdue reviews (Chapter 5). Reconciliation alarms catch a HIGH check missing from the queue (Chapter 4).*
3. **Information for safety.** Tell people. *"This is not a diagnosis. If you have chest pain or trouble breathing, seek care now."*

The order matters. A warning label is the weakest control, because people do not read labels. When an interviewer asks how you would reduce a risk, the strong answer starts with design.

Three more ideas complete the loop:

- **Every control is verified.** A control that is not tested is a hope. The test is linked to the control (Idea 5).
- **Controls can create new risks.** Rejecting dark videos means some ill users get no result at all. That new risk goes in the file too: the app must tell them how to retry, or to seek care if unwell.
- **Residual risk is weighed against benefit.** After controls, what remains is judged as a whole: does the benefit of the product outweigh the risk that is left?

This is not a one-off document. Every feature, every model change and every production incident updates the risk file. It is a living part of the codebase's design, like the architecture diagram.

## Idea 3: draw borders so the strict class stays small

Chapter 1 introduced **IEC 62304**, the standard for the medical device software life cycle, and its three **software safety classes**: A (no injury possible), B (non-serious injury possible), C (death or serious injury possible). The class decides how much process each piece of software needs: how detailed the architecture and design documents are, how units are verified, how much testing evidence is required.

The key word is *piece*. The standard lets you divide the software system into **software items**, and items can have different classes if the architecture keeps a failure in one from reaching another.

![Draw borders so the strict class stays small](diagrams/06-software-items.svg)

This is where architecture and compliance meet. If everything is one tangled codebase, everything takes the strictest class, and the marketing site needs the same paperwork as the release rule. If the borders from Chapter 2 are real (separate modules, no shared internals, communication through defined events), then:

- the release rule and clinical review carry the strict class,
- analysis and notification sit in a middle class,
- accounts, settings and analytics, with no path to harm, take the lowest class.

The classes in the diagram are illustrative. Real classification is a documented decision made with the regulatory lead, and since a 2015 amendment to the standard it can take into account risk controls outside the software. The principle is what matters in an interview: **good segregation is not only good design; it is what keeps the expensive process confined to the code that needs it.**

One more term every interviewer in this space expects: **SOUP**, *software of unknown provenance* (some texts say *pedigree*). That is any software you did not develop under your own process: Postgres, the Temporal SDK, a JSON library, the push notification SDK. You cannot prove how it was built, so you manage it. For each SOUP item, record its version, what you use it for, its known anomalies (published bugs) and whether any of them affect you, and how you watch for updates and security advisories. Upgrading SOUP becomes a controlled change, not an automatic bump.

## Idea 4: design controls, the V on its side

**Design controls** are the core of a medical device quality system. In the EU and Australia they come from the **ISO 13485** quality standard. In the US, the FDA's updated quality regulation (the QMSR, in force since February 2026) now incorporates ISO 13485 by reference. The idea is the same everywhere: every step in designing the product has a matching step that checks it.

![Design controls: each step on the left is checked on the right](diagrams/06-v-model.svg)

- **User needs**: what people need, in their words. *"I want to know whether I should see a GP."*
- **Design inputs**: requirements precise enough to test. *REQ-14: a HIGH result is released only after a clinician's review outcome.*
- **Design outputs**: what you build. Code, configuration, the trained model, the instructions for use.
- **Design review**: people with the right expertise check that the outputs meet the inputs, at planned points.
- **Verification**: *did we build it right?* Tests that prove each design input is met. TEST-221 proves REQ-14.
- **Validation**: *did we build the right thing?* Evidence with real users, under real conditions, that the product meets their needs and its intended purpose. For Checkwell, a clinical study and usability testing.
- **Design transfer**: releasing to production, with a record of exactly what shipped and with which evidence.

The common fear is that this means waterfall. It does not. Nothing in design controls says "do all the inputs first". Agile teams run the V in every sprint: a story carries its requirement id, the code is its output, the tests are its verification, the pull request review is a design review, and the release is the transfer. What changes is that **each of these leaves a record that can be found later.** Validation is the part that is genuinely slower, because it involves real users and clinicians. It is planned per release that changes user-facing behaviour, not per commit.

## Idea 5: traceability as a build artefact

Back to Meera's question. The links she asked for are a chain:

![Traceability: every link is a fact the build can check](diagrams/06-trace.svg)

*Risk RISK-07* (a HIGH result reaches the user without review) is *controlled by* CTRL-03 (the release rule), which is *specified as* REQ-14, *implemented in* `Check.decide()`, *verified by* TEST-221, which *passed in* release 2.8.

The two-week dig happened because those links lived in people's heads. The fix is to put the ids where engineers already work, and let the build assemble the chain:

- Requirements and risk controls have ids and live in the repository (as Markdown or YAML, reviewed through pull requests) or in a requirements tool.
- Tests name what they verify, for example with an annotation `@Verifies("REQ-14")`.
- Commits and pull requests reference the requirement or ticket they change.
- On every merge, CI builds the **traceability matrix**: every risk to its controls, every requirement to its code and tests, every test to its last result.
- **Gaps fail the build.** A requirement with no passing test, a risk with no control, or a control with no verification stops the merge, just like a failing unit test.
- Each release stores its matrix, test results and approvals as an artefact. That record, together with the design documents, forms the **design history file**.

Now Meera's question is answered by opening the release 2.8 artefact. That is what *"traceability is part of everyday engineering, not a separate compliance function"* means in practice: the evidence is a by-product of the normal workflow, checked by the same machinery that checks the code.

There is a pleasing echo of the first five chapters here. Checkwell event-sources its checks so that it can answer "what did we tell this person, and why?" Traceability is the same idea applied to the product itself: "what did we ship, and why do we believe it is safe?"

## Idea 6: changing the model is a release

The model is a design output like any other, but it changes more often and fails in subtler ways. The data science team retrains it every few weeks. Without control, "deploy the new model" is a file copy, and nobody can say which users were assessed by which version or whether the new one is worse for some group.

![Changing the model: a release, not a file copy](diagrams/06-model-change.svg)

A controlled model change looks like this:

- **Write acceptance criteria before training.** For example: sensitivity for HIGH must be at least as good as the current model, overall and for each **subgroup** that matters (skin tone, age band, phone model, lighting), with false-alarm rates within a set range. Writing them first stops the team from moving the goalposts after seeing results.
- **Version everything.** Training data snapshot, code, hyperparameters and the resulting model, so the model can be rebuilt and its lineage shown.
- **Evaluate on a frozen test set** that is never used for training, including the subgroups.
- **Shadow mode.** Run the new model on real production checks alongside the current one, without showing its results. Compare. This catches problems the test set missed, such as a new phone camera.
- **Canary.** Release to a small share of checks, starting where harm is least likely, and watch.
- **Keep the old version** ready for rollback, and **record the model version on every result** (the metadata from Chapter 3), so any result can be traced to the exact model that produced it.

Regulators have started to formalise this. In the US, the FDA's guidance on **predetermined change control plans** (PCCP, finalised December 2024) lets a manufacturer describe in advance the kinds of model changes it will make and how it will validate them; changes within the plan do not need a new submission each time. Other regulators, including the TGA, have their own guidance on AI in medical device software. The engineering habit is the same everywhere: **a model change is a planned, tested, recorded release, never a silent file swap.**

Two failure modes deserve a sentence each, because interviewers ask about them. **Drift**: the world changes (new phones, new seasons, new illnesses), so production performance is monitored continuously, not just at release. **Feedback loops**: if the model's past outputs influence which data is collected or labelled, its errors can reinforce themselves. Using clinician review outcomes as labels is valuable, but those labels exist only for HIGH results, which biases the training data. The team must know that and correct for it.

## Decision points

| Decision | Option A | Option B | Checkwell's choice |
|---|---|---|---|
| Where evidence lives | **Documents written after the work**, in a shared drive. Familiar to auditors. Costs: drifts from the code, expensive to keep current. | **Docs as code**: requirements, risks and trace ids in the repo; CI generates the matrix and release records. Costs: tooling to build, auditors need a walkthrough. | Docs as code, with generated, signed release artefacts. Meera reviews the generated output, not hand-written copies. |
| Requirements tool | **Dedicated ALM tool** (built-in traceability, e-signatures). Costs: licence, a second place to work. | **Repo + existing tracker.** Costs: build the trace and approval steps yourself. | Repo and tracker now. Revisit when the team or the number of products grows. |
| Software classification | **Everything in the strictest class.** Simple to argue. Costs: maximum process on every line. | **Segregated items, different classes.** Costs: the segregation must be real, documented and defended. | Segregated, following the bounded contexts. The release path carries the strict class. |
| SOUP updates | **Automatic upgrades.** Always current. Costs: uncontrolled change to a medical device. | **Pinned, reviewed upgrades.** Costs: slower patching. | Automated upgrade pull requests, each verified like any change. A fast path for security fixes with a short risk assessment. |
| Model updates | **Continuously learning in production.** Costs: hard to validate, hard to trace. | **Locked models, released on a plan.** Costs: slower improvement. | Locked, versioned models released through the gates above, under a written change plan. |

## In Kleppmann's book

Kleppmann does not cover medical device regulation. His final chapter covers the ideas underneath it: correctness you can check, auditability, and responsibility for automated decisions.

| Idea in this chapter | Where in *Designing Data-Intensive Applications* (1st ed.) |
|---|---|
| Systems built so their correctness can be checked | Ch. 12, "Aiming for Correctness": "Trust, but Verify" |
| Records that let you trace what happened and why | Ch. 12, "Trust, but Verify": "Designing for auditability" |
| Responsibility for automated decisions about people | Ch. 12, "Doing the Right Thing": "Predictive Analytics" ("Responsibility and accountability") |
| Models that disadvantage some groups | Ch. 12, "Predictive Analytics": "Bias and discrimination" |
| Models whose outputs shape their own future data | Ch. 12, "Predictive Analytics": "Feedback loops" |
| Human mistakes as a main source of failure | Ch. 1, "Reliability": "Human Errors" |
| Designing for change | Ch. 1, "Maintainability": "Evolvability: Making Change Easy" |

## Check yourself

1. Using ISO 14971's terms, describe one path from "notification sent twice" to harm, or explain why there is none.
2. A risk can be controlled by redesign, by a protective measure, or by a warning. Which comes first, and why is the warning last?
3. Why does the architecture from Chapter 2 reduce the cost of IEC 62304 compliance?
4. Explain the difference between verification and validation with one Checkwell example of each.
5. The data science team wants to ship a model that is better overall but slightly worse for older users. What should the release process do with that?

## In the interview room

*The candidate answers as an engineer who led Checkwell's move to a regulated product.*

**Interviewer:** The job says design controls and traceability are "part of everyday engineering". What does that mean to you in practice?

**Candidate:** It means the evidence is a by-product of how we already work, not a document written afterwards. Requirements and risk controls have ids in the repo. Tests declare which requirement they verify. Pull requests reference what they change, and the review is the design review. On every merge, CI builds the traceability matrix and fails if a requirement has no passing test or a risk has no control. Each release stores its matrix, test results and approvals as an artefact. When the regulatory lead asks how we know HIGH results are always reviewed, the answer is one link, not two weeks of digging.

**Interviewer:** Walk me through a risk analysis for a new feature: showing users a trend chart of their breathing rate.

**Candidate:** We walk the user's story and ask what could go wrong at each step. A chart with a wrong scale could make a rising rate look flat, so a user who is getting worse feels reassured. Mixing in a check that was later corrected could show a value we no longer stand behind. Showing another user's data is always on the list. For each, the clinicians help us judge severity and how likely it is to lead to harm. Then controls, design first: the chart only plots released, current values; scales are fixed by clinicians, not auto-scaled; and the chart carries no diagnostic wording. Each control gets a requirement and a test. If the residual risk were still too high, we would question whether the chart should exist at all.

**Interviewer:** Doesn't IEC 62304 kill agility?

**Candidate:** Not if you put the process where it belongs. Two things make it work. First, segregation: the strict class applies to the release path and clinical review, which are a small part of the code, because our context borders keep failures elsewhere from reaching them. Second, the V runs every sprint: story with requirement id, code, tests, review, release record. What really is slower is validation with users and clinicians, and we plan that per user-facing change, not per commit. Most weeks, the overhead is a few annotations and a generated report.

**Interviewer:** How do you manage open-source dependencies in a medical device?

**Candidate:** As SOUP. Each item has a record: version, purpose, the known anomalies we checked and whether they affect us, and how we monitor for new ones. Upgrades arrive as automated pull requests, but they go through the same verification as our code, and we review release notes for behaviour changes in anything on the release path. Security fixes have a fast path with a short, written risk assessment, because an unpatched vulnerability is a risk too. And software bills of materials are generated per release so we can answer "are we affected?" within minutes when a new advisory appears.

**Interviewer:** Data science wants to ship a retrained model next week. What has to happen?

**Candidate:** The acceptance criteria were written before training, so first: does it meet them on the frozen test set, overall and per subgroup? If it is better overall but worse for older users, it does not pass. That is a risk decision for the clinical lead, not a trade-off the team quietly accepts. If it passes, it runs in shadow on production traffic for a period, then a small canary, then full release with the old model kept for rollback. Every result records the model version. Each gate's result goes into the release record. If our regulatory submission includes a change control plan, we check the change sits inside it. If not, it is a bigger conversation.

**Interviewer:** You find a production bug that showed some users LOW when the correct answer was MEDIUM. What happens next?

**Candidate:** It is a clinical incident first and a bug second. Engineering's job is the impact analysis, and the event store makes it exact: which checks, which users, when, what they were shown versus what they should have seen. That goes to the clinical and regulatory leads, who decide on contacting users and whether it must be reported to the regulator. Then the fix goes through normal change control, the risk file is updated with the path we missed and the new control, and we run a corrective and preventive action: not just "fix the bug" but "why did our process let this through, and what stops the whole class of bug?" Often the answer is a missing test linked to a risk that was never written down.

**Interviewer:** Your team has never worked in a regulated environment. How do you introduce this without crushing morale?

**Candidate:** I start with the why, using a real story, not a standard: "if a user is harmed, we need to show exactly what we did and why we believed it was safe." Then I make the right way the easy way: templates, a test annotation, a CI check, a generated report, so the cost per change is minutes. I pair with engineers on their first few risk analyses, because it is a new way of thinking and it should feel like design, not paperwork. And I protect the boundary: process where harm is possible, light touch everywhere else. Engineers accept rigour when they can see it is aimed, and resist it when it is applied to everything.
