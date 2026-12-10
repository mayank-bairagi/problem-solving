# Chapter 5: Every Part Has a Story

Mayank set up his office at his sister Rajni's dining table, between a bowl of oranges and her sewing machine. Ritu took one look and went back to Mumbai alone.

"Call me when the robot is happy," she said.

---

He started, as Vikas had taught him years ago, with a question instead of code.

*What is the smallest thing that must be true when this works?*

He wrote the answer on a sticky note and put it on the fruit bowl:

> **Every part has a story, and we never lose a page.**

A story is just a list of things that happened, in order. So the platform would not store *the state* of a part, as if it were a form someone keeps editing. It would store *events*: small, plain facts, each one written once and never changed.

> **Watch first, if this is new to you:** [Laser marking on Automotive parts: Datamatrix](https://www.youtube.com/watch?v=KSR12r4Oq88) (Markolaser): how each part gets its own code, which is how every part gets a story.

He wrote out the story of one imaginary knuckle:

```
Part MP-4-000187
  06:02:11  CastingLoaded      machine=4  casting_lot=L-2291  arm=K1
  06:02:14  CycleStarted       machine=4  program=SK-07  tool=T12 (hours=41)
  06:06:03  CycleFinished      machine=4
  06:06:09  PartInspected      camera=C1  verdict=GOOD  confidence=0.98
  06:06:11  PartBinned         bin=GREEN
```

Five lines. Anyone could read them. Harpreet could read them. Mr. Ishikawa could read them. And if someone asked *what was the tool's condition when this part was made*, the answer was right there: tool T12, forty-one hours old.

"Why not just a table?" Nitin asked, reading over his shoulder with a plate of pakoras. "One row per part. Columns for machine, tool, result."

"Because things change," Mayank said. "Suppose the camera says GOOD, but later a human checks it and says BAD. In a table, I overwrite GOOD with BAD and the first answer disappears. Then nobody can ask: *how often is the camera wrong?* With events, I just add a new line: `ManuallyReinspected verdict=BAD`. Both facts stay. The story stays honest."

Nitin chewed thoughtfully. "Like my account books. Mrs. Batra never erases. She writes a correction entry."

"Exactly like Mrs. Batra."

---

The design was simple. Mayank drew it on the back of a wedding card:

1. The **edge box** at the plant turns everything the arm, machine and camera do into events.
2. It sends them over the internet to a **stream** in the cloud: one long, ordered queue of events, like a conveyor belt.
3. On the other side, small programs read from the belt and build what people need. One builds **the part history**, so you can look up any part by ID. Another builds **the dashboard**: parts per hour, good versus bad, machine running or stopped.

"If I want a new screen next month," Mayank explained to Nitin, "I don't touch the edge box or the stream. I add a new reader at the end of the belt, and it replays all the old events to catch up."

![Events flow from the edge box through the stream to the readers](diagrams/05-edge-to-cloud.svg)

He built it in three days on a cloud account, with a free trial and a lot of coffee. On the fourth day, Meera arrived at the plant.

---

Meera Iyer was thirty, small, quick, with a laptop bag full of cables and a hard hat that said EDGEWISE in faded letters. She had installed edge boxes in a bottling plant in Ontario, a tyre plant in Ohio, and, she told Mayank cheerfully, "a dairy in Punjab where a buffalo ate my network cable."

She and Nitin's technicians worked fourteen hours straight. By Thursday night, the arm stood beside machine four inside a yellow safety fence. The camera hung on a steel bracket in a little hood. The edge box sat in a grey metal cabinet with a fan, blinking green.

At 11:40 p.m., Bhupinder pressed the green button on machine four for the last time by hand, and then stepped back.

The arm woke up. It turned, dipped, picked a rough casting from the bin, and placed it in the machine with a soft, precise *click*.

Sonu, who had come for the night shift, stood next to Mayank and watched with his mouth open.

"Sir," he whispered, "it doesn't even look at the bin."

"It knows where the bin is," said Mayank. "The way you know where your pocket is."

Four minutes later the machine door opened. The arm reached in, took out the shining knuckle, turned, and held it in front of the camera. A small light blinked.

On Mayank's laptop, a new line appeared:

```
23:44:52  PartInspected  camera=C1  verdict=GOOD  confidence=0.97
```

Meera whooped. Nitin hugged Bhupinder, who allowed it for one second. Sonu laughed out loud.

Mayank just stared at the line on his screen. The first page of the first story.

---

At 3:17 a.m. the plant's Wi-Fi went down.

Mayank found out at 7:30, when he opened the dashboard over breakfast and saw a flat line from 3:17 to 4:02. Forty-five minutes of nothing.

His stomach dropped. *Did we lose forty-five minutes of stories?*

He called Meera.

"Relax," she said, sounding like she'd been awake for an hour already. "The edge box doesn't need the cloud to do its job. It kept inspecting. It kept every event in its own storage, a little buffer. When the Wi-Fi came back at 4:02, it sent everything it had saved."

Mayank refreshed the page. She was right. The gap filled in. Forty-five minutes of parts, in order.

Then he noticed something else. Part `MP-4-000051` had *two* `PartInspected` events. Same time, same verdict. So did `MP-4-000052`. And a few more.

"Meera, some events arrived twice."

"Yes, that happens. When the connection drops, the box isn't sure if the last few messages got through. So it sends them again to be safe. Better twice than never."

"Better twice than never," Mayank repeated. "But now my dashboard says we made more parts than we did."

He had made a beginner's mistake, and he knew it. He spent the morning fixing it. Every event the edge box created now got a unique ID at birth, a long random code. The cloud kept a list of IDs it had already seen. If the same ID arrived again, the reader simply said *I've seen this one* and skipped it. Doing the same thing twice now had the same effect as doing it once.

He tested it by pulling the plug on his own home router while a test stream ran. Duplicates came. Duplicates were ignored. The count was right.

![Duplicate events are skipped by checking their IDs](diagrams/05-duplicates.svg)

That evening, he wrote two more sticky notes and put them on the fruit bowl next to the first one:

> **The edge keeps working when the cloud can't hear it.**

> **Expect every message twice. Count it once.**

Nitin's mother, peeling an orange, read all three notes.

"Beta," she said, "this is very good advice for a marriage also."

---

*The idea underneath:* **Store events, not just the latest state.** A list of facts that are never erased lets you answer questions you didn't plan for. At the edge, keep working when the network drops and send later. On the receiving side, give every event an ID so duplicates can be safely ignored.
