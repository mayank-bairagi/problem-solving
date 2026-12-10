# Chapter 8: The Audit

> **Watch first, if this is new to you:** [IATF 16949: Automotive Quality Management System](https://www.youtube.com/watch?v=bng8FZ-isLU) (SPC Consulting Group): the quality standard car makers audit their suppliers against.

Mr. Ishikawa arrived on the eleventh of March at exactly 9:00 a.m., in a white Sakura Motors car, carrying a black folder and a small torch.

He was perhaps sixty, thin, very polite, with a soft voice and a habit of bowing slightly before every question. Harpreet had warned everyone about him.

"He never shouts," she'd said. "He just asks one more question. And then one more. And then one more. Until you don't have an answer."

---

The first two hours were the usual audit. Mr. Ishikawa walked the shop floor with his torch. He checked the calibration stickers on the measuring tools. He read the training records. He asked the operator on machine nine to explain the work instruction, and listened carefully while the young man stumbled through it.

Then he stopped in front of the yellow fence around machine four.

The arm was mid-cycle. It lifted a shining knuckle from the machine, turned, held it in front of the camera for half a second, and placed it in the green bin. Sonu, in a new grey technician's shirt, stood at the side with a tablet.

Mr. Ishikawa watched three full cycles without speaking.

"This is new," he said at last.

"Since December," said Harpreet. "A pilot."

He opened his black folder and took out a printed page.

"In November," he said gently, "Sakura returned four thousand parts from your plant for burrs. Your corrective-action report said the root cause was *operator fatigue on night shift*, and the action was *additional training*." He looked up. "With respect, Sandhu-san, training does not cure tiredness."

"No," said Harpreet. "It doesn't."

"So." He gestured at the arm. "Is this your real corrective action?"

---

Harpreet had practised this part with Mayank for a week. But when the moment came, she didn't use the speech. She simply walked to the cell, picked a part from the green bin, and handed it to Mr. Ishikawa.

"Choose any part, Ishikawa-san. Any part from machine four, from any day since December. Read me its number."

Mr. Ishikawa turned the knuckle in his fingers, found the small laser-marked code, and read it out with his torch.

"MP-4-028417."

Harpreet went to the tablet hanging by the fence, the one Sonu used, and typed it in. Two fingers, slowly. She did not let Mayank touch it.

The story appeared on the screen:

```
Part MP-4-028417                              Made: 08 Mar, 03:12 (Night shift)
  03:12:40  CastingLoaded       casting_lot=L-2417  (Supplier: Rana Foundry, heat 88-B)
  03:12:43  CycleStarted        machine=4  program=SK-07 rev.3  tool=T12 (hours=17)
  03:16:31  CycleFinished       cycle_time=3m48s  spindle_health=NORMAL
  03:16:37  PartInspected       camera=C1  model=v7  verdict=GOOD  confidence=0.99
  03:16:39  PartBinned          bin=GREEN
  06:50:02  PackedInto          box=SK-B-1206  shipment=SK-1188 → Sakura Bawal
```

Mr. Ishikawa leaned in very close to the screen, the way some people read the small print on medicine.

"The casting lot," he said. "Down to the foundry heat."

"Yes."

"The tool hours."

"Yes."

"The version of the inspection model."

"Version seven," said Harpreet. "We retrained it in January after a coolant change. Every change to the model is recorded. Mayank, show him."

Mayank showed him a second screen: a short, plain list of every model version, when it went live, what it was trained on, and the hand-check results that proved it was better than the last one.

Mr. Ishikawa read the list. Then he took off his glasses, cleaned them slowly with a cloth, and put them back on.

"One more question," he said.

Harpreet's face did not change. Mayank's stomach did.

---

"Last month," said Mr. Ishikawa, "Sakura found one burr on a part from your plant. Only one. A small one. It was reported to you on the nineteenth of February. Part number..." He checked his folder. "MP-9-011260."

The room went very still. Mayank saw Bhupinder, at the back, close his eyes.

"Your system," said Mr. Ishikawa, "should have stopped this. Why did it not?"

Harpreet typed the number. Her hand, Mayank noticed, was perfectly steady.

The screen showed a short, almost empty story:

```
Part MP-9-011260                           Made: 12 Feb (Day shift)
  Machine 9 (manual, not part of pilot)
  No cell events. Visual check by operator. Packed into box SK-B-0981.
```

"Machine nine," said Harpreet. "Not machine four. Machine nine is still loaded and checked by hand. Like all my other machines." She turned to face him. "Ishikawa-san, since December, machine four has sent you almost twenty-nine thousand parts. Zero complaints. My other eleven machines sent you about two hundred and seventy thousand parts. One complaint, from machine nine. That is the difference between the old way and the new way."

![Machine 4's full part story next to machine 9's empty one](diagrams/08-two-stories.svg)

Mr. Ishikawa looked at the two screens for a long time. Machine four's full story. Machine nine's empty one.

Then, for the first time that day, he smiled. A small smile. But a real one.

"Sandhu-san," he said, "do you know what I see in most plants? I ask about a bad part and they show me a week. *This part was made in the second week of November.* That is all. And so, when something is wrong, we send back the whole week." He tapped the screen. "You can show me one part. One minute of its life. That means when something is wrong, we send back *one part*, not four thousand."

He closed his black folder.

"I will write in my report that your corrective action is effective on machine four," he said. "And that I would like to see it on the other machines before my next visit."

He bowed slightly, and walked toward the door. Then he turned back.

"And the young man," he said, nodding at Sonu. "He explained the cell to me while you were in the office. Very clearly. Better than many engineers. Please keep him."

---

When the white car had gone, nobody said anything for a while.

Then Nitin started laughing, the big laugh. Then Meera, who had been hiding in the canteen all morning, ran out and hugged Sonu, who went red to his ears again. Bhupinder shook Mayank's hand with both of his.

Harpreet stood alone by the yellow fence, watching the arm load another casting.

Mayank went and stood beside her.

"You knew about the machine-nine part," he said. "Before the audit. You didn't tell us."

"I found it on the nineteenth of February," she said, "using your tablet. I typed the number. I saw that empty story." She paused. "That was the night I decided to buy the cell. Before any of your three numbers. Because I saw what the difference looks like."

---

*The idea underneath:* **Traceability wins contracts.** When you can show the full history of one part, from casting lot to shipment, problems shrink from "send back the whole week" to "send back this part". Keeping a record of every model version, and of the tests that proved it, is part of the same trust. And the gap in the record, machine nine's empty story, is often the most convincing evidence of all.
