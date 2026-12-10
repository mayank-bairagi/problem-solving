# Every Part Has a Story

*A short novel about a robot arm, a camera, a cloud, and three people who needed each other.*

This is **fiction**, not a concept book. The concept-book rules in `../../../CLAUDE.md` (Kleppmann tables, interview Q&A, diagrams per idea) do not apply. It tells one hypothetical use case as a story: a "Smart Cell" at an auto-parts plant, built by three partners who each bring one piece.

**Family Edition (branch `novel-real-names`):** people and the three partner companies (Shreyansh Automation, Klyff, Leadshine) carry their real names; the events, dialogue, personalities and company details are invented. The customer (Manesar Precision) and car maker (Sakura Motors) stay fictional. This branch is on GitHub, in a public repo. The book is labelled fiction, and the companies' details are invented. The story is loosely inspired by a possible partnership between a motion-control parts trader, an edge-AI company and a cloud platform architect, but no character speaks for a real person.

Reading time: about 1.5 hours.

## The cast

| Character | Who they are | What they bring |
|---|---|---|
| **Mayank Bairagi** | Software architect, recently out of a big mapping company. Lives in Mumbai. His sister Rajni lives in Gurugram | The cloud platform: every part's history, dashboards, an AI assistant |
| **Nitin Vaishnav** | Mayank's sister's husband (his *jija ji*). Runs *Shreyansh Automation* in Palam Vihar, Gurugram: dealer for the motion brand *Leadshine* | The robot arm, drives, installation, spares, and the customer |
| **Vikas Hazrati** | Mayank's old boss. Co-founder of *Klyff* (Toronto and Delhi) | Edge AI: camera inspection and failure prediction inside the plant |
| **Meera Iyer** | Klyff's field engineer in Delhi | Makes the camera and edge box work on a real shop floor |
| **Harpreet Kaur Sandhu** | Owner of *Manesar Precision Components*, which machines steering knuckles | The problem, the money, and the hardest questions |
| **Bhupinder Singh** | Harpreet's maintenance head, 26 years on CNC machines | Doubt, then trust |
| **Sonu Yadav** | Night-shift machine operator, 23 | The person everyone forgets to ask |
| **Rajni** | Mayank's sister, Nitin's wife | The family table where the platform is built |
| **Ritu** | Mayank's wife, in Mumbai | Names the platform *Kahani* |
| **Mr. Ishikawa** | Supplier-quality auditor at *Sakura Motors India* | The audit that decides everything |

## Chapters

| # | Chapter | What happens | The idea underneath |
|---|---|---|---|
| 1 | [The Box in the Godown](01-the-box-in-the-godown.md) | Mayank, between jobs, sees the robot arm Nitin wants to sell | A product is not a solution |
| 2 | [Four Thousand Knuckles](02-four-thousand-knuckles.md) | Harpreet's batch comes back from Sakura Motors; Nitin's pitch fails | Find the customer's real pain |
| 3 | [A Call to Toronto](03-a-call-to-toronto.md) | Mayank calls Vikas; the three draw the Smart Cell on a napkin | Three partial answers make one whole one |
| 4 | [Ninety Days](04-ninety-days.md) | Harpreet's deal: one cell, ninety days, or take it all away | Start with a pilot that can fail cheaply |
| 5 | [Every Part Has a Story](05-every-part-has-a-story.md) | Mayank builds the part history; the Wi-Fi drops at night | Events, offline buffers, duplicates |
| 6 | [The Camera That Saw Too Much](06-the-camera-that-saw-too-much.md) | The AI rejects good parts; Meera finds out why | Real-world AI needs real-world data |
| 7 | [The Spindle Is Humming](07-the-spindle-is-humming.md) | The edge box predicts a failure nobody believes | Prediction is only useful if it becomes action |
| 8 | [The Audit](08-the-audit.md) | Mr. Ishikawa asks for one part's life story | Traceability wins contracts |
| 9 | [Who Owns What](09-who-owns-what.md) | Money, family and pride nearly break the partnership | Agree roles and splits in writing |
| 10 | [Twelve Cells](10-twelve-cells.md) | Day ninety, the order, and what comes next | Recurring value, and people, not robots, at the centre |

## Watch list (for readers new to manufacturing and ML)

Chapters with industry or ML ideas begin those sections with a short **Watch first** note linking a YouTube video. Software topics, such as events and streams, have none. All 16 links were checked to exist on 2026-12-10 (title and channel confirmed through YouTube's oEmbed service). They were chosen by title and channel, not watched, so skip any that turn out weak.

| Chapter | Topic | Video |
|---|---|---|
| 1 | Industrial robot arms | What are the Components of an Industrial Robot (Robots Done Right) |
| 1 | Machine tending | Robotic CNC Machine Tending (FPE Automation) |
| 2 | CNC machining | What is CNC Machining and How Does it Work? (GalcoTV) |
| 2 | Steering knuckles | ISCAR Industry Talk: Steering Knuckle (ISCAR) |
| 2 | Burrs and deburring | The Finishing Touch to Your CNC Machined Parts: Deburring (Rapid Direct) |
| 3 | What an AI model is | But what is a neural network? (3Blue1Brown) |
| 3 | Edge AI on the shop floor | What happens when edge computing with AI comes to the shop floor? (Engineering TV) |
| 5 | Part marking for traceability | Laser marking on Automotive parts: Datamatrix (Markolaser) |
| 6 | AI visual inspection | AI-based quality inspection for production processes made simple (IDS Imaging) |
| 6 | False positives and negatives | Confusion Matrix Explained Simply (Victor Akinode) |
| 6 | Data drift | Data Drift Explained (Micro Learning) |
| 6 | Federated learning | Federated Learning: Machine Learning on Decentralized Data (TensorFlow, Google I/O '19) |
| 7 | Bearing failure and vibration | Identifying Bearing Faults Through Vibration Analysis (Tractian); 4 Stages of Bearing Failure (Acoem USA) |
| 8 | Automotive quality audits | IATF 16949: Automotive Quality Management System (SPC Consulting Group) |
| 10 | Physical AI | What is Physical AI? (NVIDIA Omniverse) |

## Diagrams

- SVG in `diagrams/`, named `<chapter>-<slug>.svg`, generated by `diagrams/build_diagrams.py` with the helpers in `diagrams/_draw.py` (copied from `traffic-speeds`). Edit the script and re-run it.
- Black, white and grey only, large type, 1040 px wide, for Kindle. Nine diagrams, in chapters 2, 3, 5 (two), 6, 7, 8, 9 and 10. Each was rendered with headless Chrome and checked by eye.

## Consistency check (2026-12-10)

Timeline: wedding in mid-December, pilot installed around Christmas, coolant problem in early January, spindle repair later in January, machine-9 complaint on 19 February, audit on Thursday 11 March, partnership fight 3 days later, dhaba meeting the next Saturday, proposal on Monday, day-ninety review on the Wednesday after.

Numbers that must agree across chapters:

- **Cycle:** about 4 minutes per part, so about 120 parts per 8-hour shift by hand and about 360 a day for the cell.
- **Pilot totals (ch. 10):** 31,200 parts. 332 rejects: 191 real burrs and 141 false rejects, 103 of those in the coolant week (ch. 6). 620 green-bin parts sampled.
- **At the audit (ch. 8):** almost 29,000 parts from machine 4.
- **Costs:** penalty ₹3 lakh; downtime ₹4,000 an hour; a 19-day spindle failure is about ₹18 lakh; the arm costs ₹11 lakh; the monthly fee is ₹40,000.
- **People:** Sonu became a trainee technician in January and got technician pay in February.

## Compiling to Kindle

```
python3 build_kindle.py
```

writes `build/every-part-has-a-story.epub` and copies it to `every-part-has-a-story.epub` in this folder. That copy is committed, so the book can be downloaded from GitHub and sent to a Kindle. The script is adapted from `traffic-speeds`. It renders the diagrams to PNG with headless Chrome, enlarged and darkened for e-ink. It draws a cover, adds an "About This Book" page with the cast and a Watch List appendix, then runs `pandoc`. Pandoc can be on the PATH, under `build/tools/`, or under `../traffic-speeds/build/tools/`. The 2026-12-10 build passed EPUBCheck 5.4.0 with no errors or warnings. The rest of `build/` is not kept in git.

## Status

Draft, 10 chapters, written and consistency-checked 2026-12-10, with diagrams.
