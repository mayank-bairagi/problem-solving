# Chapter 8 — Leading Without Managing

## The story

Eighteen months on, Checkwell has fourteen engineers: eight in Melbourne, six in Hyderabad. The architecture from Chapters 1 to 7 is in place. The problems now are about people.

On Monday the CEO announces a deal: a health insurer will offer Checkwell to **two million members, in six months.** The board is delighted. The engineers have questions nobody can answer: two million checks a month or a year? Does the insurer see results? Is it the same app or a white-label one?

That same week:

- Two senior engineers have argued for a month about whether to put Kafka in front of the event store. The argument restarts in every meeting because nothing was ever written down.
- A junior engineer, Kiran, has stopped asking questions in code review after a senior left forty comments on his first pull request, several of them sarcastic.
- An incident review asked "who changed the timeout?" The engineer who did it now runs every change past three people before merging anything.
- The CEO learned in a board meeting, from a slide, that the partner launch was at risk. Engineering had known for two weeks.
- The Hyderabad engineers find out about design decisions the next morning, made in a Melbourne afternoon call they were not in.

A **principal engineer** is a senior individual contributor. They manage nobody, but they are accountable for technical direction, quality and the growth of the people around them. The job description asks for exactly this: bring clarity to ambiguous problems, set standards, mentor, communicate to technical and non-technical people, and keep technical decisions aligned with where the company is going. This chapter takes each of the week's problems in turn.

## Idea 1: from a vague ask to a first step

"Ready for two million users in six months" is not a plan. It is a wish with a date. The principal's first job is to turn it into something a team can start on Monday.

![From a vague ask to a first step the team can take](diagrams/08-ambiguity.svg)

1. **Ask questions until the problem is concrete.** What does "ready" mean: load, onboarding, the insurer's integration, clinical capacity? What must never break (the release rule, privacy)? What does the insurer receive, and is that a new intended purpose (Chapter 6)? What is fixed (the date, the budget) and what can move (scope)? Write the answers down and get the CEO and the clinical lead to confirm them.
2. **Find the real constraint.** Often it is not where engineers first look. Two million members might mean 50,000 checks a month, which the system handles today. But 5% HIGH results is 2,500 clinician reviews a month, and Checkwell has four clinicians. The binding constraint is clinical review capacity, and no amount of Kafka fixes it.
3. **Lay out options with costs.** For example: (a) hire clinicians; (b) a second-opinion model that reduces false HIGHs, which is a model change with its own validation; (c) a staged rollout to 10% of members first. Each with time, cost and risk, in plain words.
4. **Write a one-page plan.** Milestones, owners, and explicit **decision points**: "by week 6 we know whether option (b) passes validation; if not, we switch to (a)."
5. **Pick a first slice** that is small, visible and teaches the most: a load test with the insurer's projected mix, and a two-week clinician capacity model. Results by week 2.

None of this is technically hard. What makes it principal-level is that it happens **before** anyone opens an editor, and that it turns a board-level wish into decisions the board can actually make.

## Idea 2: write decisions down, and match the effort to the stakes

The Kafka argument kept coming back because it had never been decided in a way anyone could point to. The fix is cheap: an **architecture decision record** (ADR). It is one short file in the repository:

```markdown
# ADR-031: No Kafka in front of the event store (for now)
Status: accepted, 2026-03-02
Context: 50k checks/month expected; one Postgres event store; subscriptions via polling.
Options: (1) Kafka relay from the store  (2) keep polling subscriptions
Decision: (2). Revisit if subscriber count > 10 or lag p99 > 5 s.
Consequences: no new infra; polling load on Postgres to watch; relay design kept in appendix.
```

The last two lines matter most. A good ADR says **what would make us change our mind.** That ends the circular argument: the people who wanted Kafka know exactly which evidence would bring it back.

Not every decision deserves an ADR. Process should be proportional to two things: how hard the decision is to reverse, and how many people it affects.

![Match the weight of the process to the weight of the decision](diagrams/08-doors.svg)

- Easy to reverse, local: **just do it.** Picking a library inside one module.
- Hard to reverse, local: an **ADR**, reviewed by the team that owns it.
- Easy to reverse, wide: an **ADR with wider review**, because many teams feel it.
- Hard to reverse and wide, a **one-way door**: a **design document** with a review open to everyone. The event store, the data model, a new intended purpose.

When people still disagree after a fair hearing, someone decides, writes down why, and everyone commits to making it work. **Disagree and commit** only works if the disagreement was genuinely heard and recorded, and if the decision names its own review trigger. The principal's job is often not to make the call but to make sure a call gets made, with the reasons on paper.

## Idea 3: growing engineers one rung at a time

The job description says to mentor "through structured guidance, code review, pair programming and honest feedback". Kiran's first pull request shows what goes wrong without structure: forty comments, all at once, at the wrong level.

![Growing an engineer: hand over one rung at a time](diagrams/08-ladder.svg)

A simple model for handing over a skill:

1. **I do, you watch**, and I explain my reasoning out loud.
2. **We do it together.** Pairing, with them driving.
3. **You do, I review**, and I review the **design before the code**, when changes are cheap.
4. **You do, you tell me.** I ask questions and rarely change anything.
5. **You teach someone else.** That is the proof they own it.

People move up when they succeed and step back down for a new kind of work. A strong senior engineer may be at rung 4 for code and rung 1 for risk analysis (Chapter 6).

Code review is the most frequent teaching moment, so it needs habits:

- **Label every comment.** *Blocking* (must change: correctness, safety, security), *suggestion* (I would do it differently; your call), *question* (help me understand), *nit* (trivial; optional). Kiran's forty comments were probably three blocking issues and thirty-seven preferences. Labels make that visible.
- **Review the design first.** If the approach is wrong, say so in one comment and talk, rather than marking every line of an approach that will be thrown away.
- **Automate the trivial.** Formatting and lint rules belong in the build, not in a human comment.
- **Praise specifically.** "Good call making this handler idempotent" teaches as much as a correction.

For honest feedback outside review, use **situation, behaviour, impact**: "In Tuesday's review (situation), you left several sarcastic comments on Kiran's PR (behaviour). He has stopped asking questions, and we lose the bugs he would have caught (impact)." It is specific, about behaviour rather than character, and connects to something the person cares about. Then listen: the senior reviewer may be overloaded, and the fix may be partly structural.

## Idea 4: make it safe to say "I broke it"

The incident review that asked "who changed the timeout?" did its damage in one sentence. Now the engineer hides behind three approvals, and the next person who makes a mistake will think twice before reporting it.

![Two ways to review the same incident](diagrams/08-blameless.svg)

A **blameless** (or *learning*) review asks different questions:

- What did the person know at the time, and why did their action make sense to them?
- Why did the system allow it? (In Chapter 7's Tuesday story: why did no test read the production configuration?)
- What control would stop this whole class of problem, not just this instance?

Blameless does not mean nobody is accountable. It means accountability is for **fixing the system**, and the person closest to the mistake is the best source of how to fix it, if they feel safe to talk.

**Psychological safety** is the team's shared belief that speaking up (asking a question, admitting a mistake, challenging a decision) will not be punished. It is not niceness or lowered standards. High standards and high safety together are what make a team learn fast. A principal builds it mostly by example:

- Admit your own mistakes first, publicly and specifically.
- Thank people for raising problems, especially bad news and especially early.
- Ask the quietest person in the room for their view, by name.
- In disagreements, argue about the idea, then visibly back the person.

In health software, this is not a soft concern. Aviation and healthcare learned decades ago that people who fear blame hide near-misses, and hidden near-misses become accidents. **An engineer who reports a problem early is a patient safety control.**

## Idea 5: one decision, three audiences

The CEO learning about a risk from a slide is a communication failure, not a technical one. Engineering knew. Nobody translated it, and nobody said it early.

![One decision, three audiences](diagrams/08-audiences.svg)

The same decision (delay the partner launch by three weeks to finish audit trail work for the insurer's integration) needs three different messages:

- **CEO and board**: the decision, its cost, the risk if we do not do it, and what you need from them. "We launch three weeks later, or we launch without being able to prove what we told each member. I recommend the delay. I need you to tell the partner this week."
- **Clinical lead**: patient impact first. "Nothing changes in the review process. After this, every result shared with the insurer has a full trail."
- **Engineers**: why, and what changes in their work. "Integration events get a new version through expand and contract. Here is the ADR."

The rules underneath:

- **Lead with the decision or the ask**, then the impact, then the details for those who want them.
- **Use their units.** Executives think in time, money and risk. Clinicians think in patients. Engineers think in systems.
- **No surprises.** Risks are reported when they appear, with what you are doing about them, not when they are certain. A weekly written status with a plain green/amber/red per milestone and the top three risks costs thirty minutes and prevents board-meeting ambushes.
- **Translate concepts, not just words.** "Event sourcing" becomes "we keep a record of every step, so we can always show what happened." "Eventual consistency" becomes "the screen can be a second or two behind; the safety rules never are."

## Idea 6: startup pace across two time zones

A startup cannot do everything well. The principal's job is to decide **where to be careful and where to be fast**, and to make that explicit.

- **Careful**: the one-way doors. The event model, the release rule, privacy, anything in the strict safety class, the intended purpose. Getting these wrong is expensive or harmful.
- **Fast and cheap**: everything you can replace. Internal tools, dashboards, scaling beyond the next 10×, most library choices. Build the simple version and write down when it should be replaced.

This is how Checkwell ended up with Postgres instead of a dedicated event store and polling instead of Kafka: cheap now, with a written trigger for change. Being resource-conscious is not cutting corners; it is **spending care only where it buys safety or saves a rewrite.**

The time zones need the same deliberate design.

![Hyderabad and Melbourne: protect the overlap](diagrams/08-overlap.svg)

Hyderabad (IST) is four and a half hours behind Melbourne in its standard time, five and a half during Australian summer time. That leaves about three working hours of overlap, and how they are spent decides whether the Hyderabad team is part of the team or a contractor to it.

- **Use the overlap for what needs real-time conversation**: decisions, design debates, pairing, hard feedback. Never for status updates. Status is written.
- **Async by default outside it.** Design documents and ADRs, not calls. Questions written so they can be answered without a meeting: context, what you tried, the specific decision needed.
- **No decisions in a room that half the team cannot join.** If a decision is made outside the overlap, it is written up and open for objections for a day before it is final.
- **Rotate the inconvenience.** If an occasional meeting must fall outside the overlap, it does not always fall on the same side.

## Decision points

| Decision | Option A | Option B | Principal's choice |
|---|---|---|---|
| Responding to "2M users in 6 months" | **Start building** what seems needed (scaling). Costs: may solve the wrong constraint. | **Two weeks of questions, options and a first slice.** Costs: looks slow at first. | Two weeks, with a visible first slice. It found the real constraint: clinical capacity. |
| Recording decisions | **In meetings and chat.** Costs: circular arguments, lost reasons. | **ADRs proportional to reversibility and reach.** Costs: a little writing. | ADRs, each with a "what would change our mind" line. |
| Code review | **Free-form.** Costs: Kiran's forty comments. | **Labelled comments, design review first, lint automated.** | Labelled, with a short team guide. |
| Incident reviews | **Find who.** Costs: hidden mistakes. | **Find why the system allowed it.** | Blameless, with actions owned and tracked. |
| Across time zones | **Meetings at Melbourne's convenience.** Costs: half the team is excluded. | **Async-first, protected overlap, written decisions.** | Async-first. |

## In Kleppmann's book

Kleppmann's book is about data systems, not leadership. A few of its ideas carry over directly.

| Idea in this chapter | Where in *Designing Data-Intensive Applications* (1st ed.) |
|---|---|
| Human error as the main source of outages; designing systems that tolerate it | Ch. 1, "Reliability": "Human Errors" |
| Simplicity as a goal; managing complexity for the people who maintain a system | Ch. 1, "Maintainability": "Simplicity: Managing Complexity" |
| Making change easy, so decisions can be revisited | Ch. 1, "Maintainability": "Evolvability: Making Change Easy" |
| Engineers' responsibility for the people their systems affect | Ch. 12, "Doing the Right Thing" |

## Check yourself

1. "Ready for two million users" turned out to be limited by clinicians, not servers. Which step in Idea 1 found that, and how?
2. What makes an ADR end an argument instead of just recording it?
3. A senior engineer is at rung 4 for code. Why might they be at rung 1 for risk analysis, and what would you do?
4. Rewrite "who changed the timeout?" as two questions a blameless review would ask.
5. Write a two-sentence message to the CEO about a three-week delay. Then rewrite it for the clinical lead.

## In the interview room

*The candidate answers about their time as principal engineer at Checkwell. Behavioural answers follow a simple shape: the situation, what you did, and what changed as a result, with a number where there is one.*

**Interviewer:** Tell me about a time you brought clarity to an ambiguous problem.

**Candidate:** Our CEO announced a partner deal: two million insurer members in six months. Engineering wanted to start scaling. I spent the first week asking questions instead, with the CEO, the clinical lead and the partner's team: what does "ready" mean, what must not break, what does the partner receive. Turning members into checks gave about fifty thousand a month, which our system handled already. But five percent HIGH meant twenty-five hundred clinician reviews a month with four clinicians. The constraint was clinical capacity. I wrote a one-page plan with three options and decision dates, and we started with a two-week load test and a capacity model. The board decided on a staged rollout plus hiring, and we launched on time to the first ten percent.

**Interviewer:** Tell me about a technical disagreement with another senior engineer.

**Candidate:** Two of our seniors argued for a month about putting Kafka in front of our event store. I asked each of them to write their case in one page, with what it costs and what problem it solves. Laid side by side, the disagreement was really about a future we had not reached: Kafka helped when we had many subscribers, and we had four. We wrote an ADR: no Kafka now, revisit if subscribers pass ten or lag passes five seconds, with the relay design kept as an appendix. The engineer who lost the argument wrote the trigger conditions. That was the point: they owned the condition under which they would win.

**Interviewer:** How do you mentor a mid-level engineer toward senior?

**Candidate:** I find the gap between what they do now and what a senior does, and it is rarely code. Usually it is scope: owning a problem from an ambiguous start instead of a ticket. So I give them a real, bounded ambiguous problem, such as the capacity model, and we go up the ladder: I show how I would frame it, then we frame one together, then they frame it and I review the framing before any work starts. I review designs early and code late. And I make their work visible: they present the result to the CEO, not me.

**Interviewer:** You see a senior engineer leaving harsh code review comments on a junior's work. What do you do?

**Candidate:** Talk to the senior privately, soon, with specifics: the situation, the comments, and the impact, which was that the junior stopped asking questions and we lost his attention on bugs. Then listen, because the cause is often load or frustration with a recurring problem. Then fix the structure as well as the behaviour: a short review guide with comment labels, design reviews before code, lint in CI so nobody comments on formatting. I would also check in with the junior separately and pair with him on his next change, so the first thing he experiences after a bad review is a good one.

**Interviewer:** How do you run an incident review?

**Candidate:** Blameless and written. A timeline first, from events and logs, before anyone gives opinions. Then three questions: what did people know at the time, why did the system allow it, and what control prevents the whole class. When our escalation time was set to twenty hours by a config change, the action was not "be careful". It was a test that loads production configuration and asserts clinical values, and moving those values under change control. I open by naming a mistake of my own if I have one in the story. People copy what the most senior person in the room does.

**Interviewer:** How do you communicate a delay to non-technical leadership?

**Candidate:** Early, in their terms, with a recommendation. "We can launch on the 1st without being able to prove what we told each member, or on the 22nd with that proof. I recommend the 22nd. I need you to tell the partner this week." Then the one-paragraph reason, and details only if asked. The important part happened before that conversation: the risk was already on the weekly status as amber two weeks earlier, so the delay was a decision, not a surprise.

**Interviewer:** How do you balance speed and quality at a startup?

**Candidate:** By being explicit about where each applies. One-way doors get care: the event model, the safety rules, privacy, anything in the strict class. Everything replaceable gets the simplest version that works, with a written trigger for when to replace it. Our event store is a Postgres table and our subscriptions poll, because that is enough for our volume, and the ADR says when it stops being enough. The team moves fast on most things precisely because the few dangerous things are well protected.

**Interviewer:** You will work with a team that is mostly in Melbourne, with three hours of overlap. How do you make that work?

**Candidate:** Treat the overlap as the most valuable time we have and never spend it on status. Status, proposals and decisions are written. The overlap is for design debates, pairing and anything that needs a real conversation. No decision is final until it has been written up and open for comments across both time zones for a day. And I write questions so they can be answered without me: context, what I tried, the decision I need. Done well, the time difference becomes an advantage: work can be reviewed overnight in both directions.

**Interviewer:** What does a principal engineer do that a senior engineer does not?

**Candidate:** A senior engineer makes their team's work excellent. A principal makes the organisation's technical decisions good, including ones they never write code for. In practice that means turning ambiguous goals into plans, making sure decisions get made and written down, setting standards that come with tools rather than documents, growing other engineers into owners, and translating between engineering, clinical and business people. I still write code, mostly on the riskiest or least clear parts, because that keeps my judgment honest and shows the standard rather than describing it.
