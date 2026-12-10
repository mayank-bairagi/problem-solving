# Chapter 7: The Spindle Is Humming

> **Watch first, if this is new to you:**
>
> - [Identifying Bearing Faults Through Vibration Analysis](https://www.youtube.com/watch?v=pe3fwH5oZz4) (Tractian): how vibration reveals a failing bearing.
> - [Bearing Replacement within the 4 Stages of Bearing Failure](https://www.youtube.com/watch?v=axBCFJVhGgU) (Acoem USA): why there is a window to fix a bearing before it fails.

The warning came on a Tuesday in January, at 2:14 in the afternoon, while Mayank was eating rajma chawal.

His phone buzzed. A message from the platform, the kind he had built in a hurry in week two and almost forgotten:

> **⚠ Cell 4: Spindle health warning.**
> Edge box reports rising vibration and motor current on the machine-4 spindle, trending up for 9 days.
> Estimated time to failure: **4–7 days.**

He put down his spoon and called Meera.

"I saw it," she said. "The model has been watching the spindle since we installed. Every cycle, it measures how hard the motor works and how much the machine shakes. For the first month, flat. For the last nine days, both slowly going up. That pattern usually means the bearing is wearing out."

"How sure?"

"Not sure. Likely. It matches what we've seen in Ohio twice." She paused. "And Mayank, Nitin told me that on your very first visit, Bhupinder said the spindle on four was making a noise."

---

Bhupinder did not believe it.

"Machine is running fine," he said, standing next to machine four with his arms crossed. "Parts are good. Noise is the same noise as always."

"The computer says the bearing is failing," said Nitin carefully.

"Twenty-six years," said Bhupinder, tapping his own ear, "I have listened to spindles. When a bearing is going, I hear it. I don't need a computer to tell me." He listened for a moment, head tilted. "This one is humming. Humming is fine. Grinding is bad."

"How long between humming and grinding?" Mayank asked.

Bhupinder hesitated. "Sometimes weeks. Sometimes..." He shrugged. "Sometimes it goes in one night."

"What happens when it goes in one night?"

"The spindle seizes. Sometimes it damages the shaft. Then we wait for a new spindle cartridge from the manufacturer. Two weeks, three weeks. Machine four stops completely." He looked at the machine like an old friend. "Last time it happened on machine nine, we lost nineteen days."

Nineteen days. Mayank did the maths. At four thousand rupees an hour, close to eighteen lakh of lost production, plus overtime on other machines, plus the risk of a late Sakura delivery.

"Bhupinder ji," he said, "I'm not asking you to trust the computer instead of your ears. I'm asking whether we can open it up and look. Before it decides for us."

---

This was where Mayank learned something his years in the cloud had never taught him.

A warning is only useful if somebody can act on it. And acting on it, in a real plant, is not one decision. It is five.

*When* do you stop the machine? Not now: a Sakura order was due Friday.

*Who* does the work? Bhupinder's team was already stretched.

*What* parts do you need? A bearing kit for this spindle model.

*Where* do you get them? The manufacturer took two weeks.

*How long* will the machine be down?

He had built a platform that could raise an alarm. He had not built a platform that could *help people decide what to do about it*.

So that evening, sitting at the dining table, he built a small assistant. Nothing fancy. A chat box on the dashboard, connected to an AI model. But the AI could not just make things up. Mayank gave it a few careful tools, the way he had built AI agents at his old company, each one a door into a real source of facts:

- **Cell history**: what had the machine been doing, and what were the warnings?
- **Production plan**: which orders were due, and which shifts were planned?
- **Maintenance log**: what had been fixed, and when?
- **Shreyansh Automation stock**: what spares did Nitin have in his godown, and how fast could they reach the plant?

The assistant could only answer from what those doors showed it. And every answer had to say where it came from.

![From an edge warning to a repair, through the assistant and its sources](diagrams/07-warning-to-action.svg)

At nine that night, Harpreet, Bhupinder, Nitin and Mayank stood around a screen in the glass office. Harpreet typed, two fingers, slowly:

> *Machine 4 spindle warning. When can we fix it with the least loss?*

The answer came in a few seconds:

> **Suggested window: Wednesday 22:00 to Thursday 06:00 (second-shift changeover plus night shift).**
>
> - The Sakura order SK-1142 (due Friday) needs 1,600 more knuckles. Machines 3, 5 and 7 can cover the shortfall if they run Thursday's second shift. *(Production plan)*
> - The spindle warning shows a rising trend, with an estimated 4–7 days to failure. *(Cell 4 edge data)*
> - The last bearing replacement on machine 4 was 26 months ago. *(Maintenance log)*
> - **Shreyansh Automation has 2 bearing kits for this spindle model in its Palam Vihar godown.** Delivery to Manesar is about 2 hours. *(Shreyansh stock)*
>
> Estimated downtime: 8 hours if the bearing alone is replaced; 2–3 weeks if the shaft is damaged after a failure.

Nobody said anything for a moment.

"You have the bearing kits?" Bhupinder asked Nitin. "The manufacturer always says two weeks."

"I stock them," said Nitin, a little proudly. "Half my customers run these spindles. I always keep two."

Harpreet looked at Bhupinder.

"Your decision," she said. "It's your machine."

Bhupinder looked at the screen for a long time. Then at the machine. Then at his own hands.

"Wednesday night," he said. "But I'm opening it myself."

---

On Wednesday at 10:15 p.m., machine four went quiet for the first time since the pilot began. The arm folded itself into its resting pose. Sonu put a sign on the yellow fence: **MAINTENANCE: DO NOT START.**

Nitin's van arrived at 10:40 with the bearing kit. Bhupinder and two of his team took the spindle cartridge apart on a clean steel table under a bright lamp, every screw placed in a row.

At 1:30 in the morning, Bhupinder lifted out the old bearing and held it up to the light.

He didn't say anything. He just turned it slowly so the others could see.

The inner ring was pitted, little craters like the surface of the moon. One of the steel balls had a flat spot. There were fine flakes of metal in the grease.

"Two weeks," Bhupinder said quietly. "Maybe less. Then it would have locked." He put the bearing down very gently, as if it were sleeping. "And it would have taken the shaft with it."

Nobody cheered. It was too late at night, and it felt too serious for cheering.

But at 5:40 in the morning, when machine four hummed back to life with its new bearing and the arm unfolded and picked up the first casting, Bhupinder walked over to the edge-box cabinet, looked at the small blinking green light, and patted the cabinet twice. The way you pat a good dog.

---

The story of part `MP-4-012918`, the first part made after the repair, had one more line than usual:

```
05:41:07  MaintenanceCompleted  machine=4  work=spindle_bearing_replaced
          kit=Shreyansh stock #SB-88  technician=Bhupinder Singh
          triggered_by=EdgeWarning W-0007
```

Mayank looked at that line for a long time. It said, in one sentence, what the three of them were for. A warning from Vikas's edge box. A decision helped by Mayank's platform. A spare from Nitin's godown. And a human, Bhupinder, with his own hands on the machine.

---

*The idea underneath:* **A prediction is only useful if it becomes action.** An alarm alone just creates worry. A useful system connects the warning to the plan, the people, the history and the spare parts, so humans can make a good decision quickly. An AI assistant should answer only from real sources, and show where each answer came from.
