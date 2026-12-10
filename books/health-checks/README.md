# Can We Trust This Result?

*Event sourcing, CQRS, workflows and regulated software through one phone health check.*

A concept book: theory only, no hands-on labs. Written as interview preparation for a Principal Engineer role at a preventive-health AI startup (see `resumes/resources/jobs/2026-12-01_Helfie_Principal_Engineer/`). Reading time: **3–4 hours**, about 20–25 minutes per chapter.

**Use case:** *Checkwell* (fictional preventive-health startup) lets anyone run a 60-second health check on their phone: a short face video and a cough recording. An AI model estimates breathing rate and gives a respiratory risk level. High-risk results are reviewed by a clinician before the user is told. Everything in the book serves one question:

> **What did we tell this person, why, and can we prove it?**

**Companion text:** *Designing Data-Intensive Applications*, Martin Kleppmann, 1st edition. Every chapter ends with a table mapping its ideas to sections of that book.

## Topics to prepare, mapped to the job

| What the job asks for | Where this book covers it | Your starting point (from `resumes/sources/`) |
|---|---|---|
| Distributed backend: service design, data modelling | Ch. 2 | Expert: DDD, Akka, Kafka microservices |
| Event sourcing, CQRS (*strong advantage*) | Ch. 3, 4, 9 | Production at Royal Caribbean Excalibur (Lagom, Cassandra, Kafka). Prepare for sharp follow-ups |
| Eventual consistency and its operational reality | Ch. 4, 5 | Hands-on sagas and eventual consistency; idempotent consumers |
| Workflow orchestration engines (*strong advantage*) | Ch. 5, 10 | Built Blue Planet Orchestrator (Akka, TOSCA). Temporal: basic only, so built from fundamentals |
| Regulated software: design controls, risk management, traceability | Ch. 6 | **Biggest gap.** Closest: SGX financial compliance, PII/PHI controls at DT. Built from fundamentals, most pages |
| Best practice: API design, testing, CI/CD, observability, security | Ch. 7 | Expert: SLOs at three employers, CI/CD, OAuth/JWT, SAST/DAST/SCA |
| Principal IC: ambiguity to plan, mentoring, communication, startup pace | Ch. 8 | Astar co-founder, Knoldus 5 → 200, 50+ engineers mentored |

## Chapters

### Part I: the story

| # | Chapter | Ideas | Kleppmann | Status |
|---|---|---|---|---|
| 1 | [One Check, End to End](01-one-check-end-to-end.md): the use case, the whole system, what makes it hard | facts vs views, the four promises, intended purpose and risk | Ch. 1, Ch. 11, Ch. 12 | draft |
| 2 | [Drawing the Borders](02-drawing-the-borders.md): who owns what | event storming, bounded contexts, context map, aggregates, cross-aggregate rules, pseudonymous data | Ch. 2, Ch. 4, Ch. 7, Ch. 12 | draft |
| 3 | [Remembering Every Change](03-remembering-every-change.md): the event store | commands vs events, replay as a fold, optimistic concurrency, Postgres event table, snapshots, upcasting | Ch. 11, Ch. 4, Ch. 7 | draft |
| 4 | [Fast Answers From Old Facts](04-fast-answers-from-old-facts.md): CQRS | read models, checkpoints and idempotency, the commit-order gap, read-your-writes, outbox and integration events, rebuilds | Ch. 11, Ch. 12, Ch. 5, Ch. 9 | draft |
| 5 | [Steps That Span Services](05-steps-that-span-services.md): sagas and workflows | sagas, choreography vs orchestration, compensation and the pivot, durable timers, retries and idempotency keys, durable execution (Temporal) | Ch. 9, Ch. 12, Ch. 8, Ch. 11 | draft |
| 6 | [Software That Can Hurt Someone](06-software-that-can-hurt-someone.md): regulated engineering | ISO 14971 risk chain and control order, IEC 62304 classes and segregation, SOUP, design controls (V), traceability in CI, controlled model changes and PCCP | Ch. 12, Ch. 1 | draft |
| 7 | [Shipping Safely Every Day](07-shipping-safely-every-day.md) | API evolution with live app versions, risk-shaped tests, a pipeline that ships evidence, SLOs from promises, threat model and PHI-free logs, expand and contract | Ch. 1, Ch. 4, Ch. 12 | draft |
| 8 | [Leading Without Managing](08-leading-without-managing.md): the principal's job | ambiguity to plan, ADRs and one-way doors, the mentoring ladder and code review, blameless reviews and psychological safety, one decision for three audiences, startup pace across time zones | Ch. 1, Ch. 12 | draft |

### Part II: deep dives

| # | Chapter | Covers | Status |
|---|---|---|---|
| 9 | [Deep Dive: Event Sourcing and CQRS](09-deep-dive-event-sourcing-cqrs.md) | event stores (Postgres, KurrentDB, Akka Persistence, why not Kafka), stream and event design, optimistic vs single writer, versioning and golden files, snapshots and closing the books, projections at scale, crypto-shredding and retention, testing and operations | draft |
| 10 | [Deep Dive: Workflow Engines and Temporal](10-deep-dive-workflow-engines-temporal.md) | architecture and task queues, commands vs events and replay, activity timeouts and retries, signals/queries/updates, workflow ids and continue-as-new, patching and Worker Versioning, Saga helper and cancellation, payload encryption, choosing an engine | draft |

### Part III: interview sprint

| # | Chapter | Covers | Status |
|---|---|---|---|
| 11 | [Hello, Wallet: The Whole Book in One Paid Check](11-hello-wallet.md) | Every idea of chapters 1–10 in hello-world form through a credits wallet (Round 1's problem): contexts, aggregates, decide/evolve, optimistic concurrency, projections, read-your-writes, outbox and idempotency, saga with Temporal, snapshots and upcasters, scale and reconcile, crypto-shredding and regulation, strangler and ADRs. Cheat sheet, decision table, 14 interview exchanges in the voices of a CTO and a data-platform engineer | draft |

Chapter 11 maps to Eric Evans' *Domain-Driven Design* (2003) instead of Kleppmann, with Vaughn Vernon's *Implementing Domain-Driven Design* (2013) for domain events, event sourcing and sagas, which Evans predates.

## Chapter recipe

Same as `books/traffic-speeds/`:

1. **The story**: what Checkwell needs at this point, in plain words.
2. **Ideas**: 3–5 concepts, each with a diagram, each explained through one health check.
3. **Decision points**: the real choices, with what each option buys and costs.
4. **In Kleppmann's book**: a table mapping each idea to a chapter and section.
5. **Check yourself**: 3–5 questions answerable from the chapter.
6. **In the interview room**: 6–8 exchanges, **Interviewer:** and **Candidate:**. The interviewer probes like a principal-level panel (why, what breaks, what if, how would you lead it). The candidate answers about Checkwell's fictional system, never as claims about real work history.

Style rules: simple first, one idea per section, every idea starts from something that would go wrong for one user's check, tools appear as answers to problems. 1,500–2,500 words per chapter.

Deep dives follow the Part II recipe in `books/traffic-speeds/README.md`.

## Diagrams

SVG in `diagrams/`, named `<chapter>-<slug>.svg`, generated by `diagrams/build_<chapter>.py` using `diagrams/_draw.py` (copied from `traffic-speeds`). Black, white and grey, about 1040 px wide, large type. At least one per idea.

## Fact-check status

Regulatory facts (IEC 62304, ISO 14971, ISO 13485, TGA, FDA) are stated at the level of public summaries and should be checked against the standards before quoting them in an interview. Checkwell, its users and its numbers are invented.

Checked against published sources on 2026-12-03:

- **FDA QMSR:** the amended 21 CFR 820, renamed the Quality Management System Regulation, took effect 2 February 2026 and incorporates ISO 13485 by reference (FDA QMSR pages; Federal Register final rule 2024-01709).
- **FDA PCCP guidance** for AI-enabled device software functions: finalised 4 December 2024 (Federal Register 2024-28361); FDA's page lists a later August 2025 version.
- **IEC 62304 Amendment 1 (2015):** revised the safety classification rule toward a risk-based approach and added legacy software; classes A/B/C as no injury / non-serious injury / death or serious injury possible. SOUP expands as "unknown provenance" or "unknown pedigree" depending on the source.

- **KurrentDB:** EventStoreDB was renamed KurrentDB in the Kurrent rebrand (November 2024); 25.0 is the first release under the new name (Kurrent FAQ and release notes).
- **Lagom:** reached end of life on 1 July 2024 (lagomframework.com).
- **Akka Persistence:** `RetentionCriteria.snapshotEvery(numberOfEvents, keepNSnapshots)` (Akka API docs).

- **Temporal:** history limit 51,200 events / 50 MB, warning at 10,240 / 10 MB (Workflow Execution limits page); default activity retry 1 s, x2, max 100x initial, unlimited attempts, workflows not retried by default (Retry Policies page); Workflow Update GA announced 14 January 2025; Worker Versioning GA announced 30 March 2026, Upgrade on Continue-as-New in public preview; pinned vs auto-upgrade and the blue-green recommendation (Worker Versioning docs).

Still from memory: Evans and Vernon chapter numbers and pattern names in Chapter 11's mapping table (check against the books before quoting); Temporal Java SDK names (`Workflow.getVersion`, `Saga`, `newDetachedCancellationScope`, `setDoNotRetry`), local activities, signal-with-start; Akka's move to the Business Source Licence in 2022 and Apache Pekko as the fork; KurrentDB subscription types and stream deletion; ISO 14971 terms (hazard, hazardous situation, P1/P2) and its order of risk control options; the list of design control steps in ISO 13485 clause 7.3.

## Compiling to Kindle

```
python3 build_kindle.py
```

writes `build/can-we-trust-this-result.epub` and copies it to `can-we-trust-this-result.epub` in this folder. That copy is committed, so the book can be downloaded from GitHub and sent to a Kindle. The script renders every SVG in `diagrams/` to PNG with headless Chrome, draws a cover, and runs `pandoc` over the chapters in order, with a divider page before each part. It needs `google-chrome`, and `pandoc` on the PATH or unpacked under `build/tools/` (it also finds the copy under `../traffic-speeds/build/tools/`).

**Diagrams are enlarged for e-ink.** The source SVGs stay as they are; only the ebook renders change. Labels are drawn about 1.3× larger (at least 18 px on the 1040 px canvas), grey text is darkened to black, and lines are 1.6× thicker. A label that would then overflow its box or the canvas is shrunk back until it fits, never below its original size, and the canvas grows if the bottom caption needs room. Rendering is two passes (fit, then screenshot the static result) so Chrome never captures a half-painted frame. Readers can also double-tap or press and hold a diagram on most Kindles to view it full screen.

Validate with EPUBCheck: `java -jar ../traffic-speeds/build/tools/epubcheck-5.4.0/epubcheck.jar build/can-we-trust-this-result.epub`. The 2026-12-03 build passed EPUBCheck 5.4.0 with no errors or warnings.

Send the EPUB to a Kindle with Amazon's Send to Kindle (web, app or email). `build/` is generated and is not kept in git.
