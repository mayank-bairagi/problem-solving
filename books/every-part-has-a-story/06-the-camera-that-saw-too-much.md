# Chapter 6: The Camera That Saw Too Much

> **Watch first, if this is new to you:**
>
> - [AI-based quality inspection for production processes made simple](https://www.youtube.com/watch?v=6LlUhF9x8Bk) (IDS Imaging): how a camera and an AI model sort good parts from bad.
> - [Confusion Matrix Explained Simply](https://www.youtube.com/watch?v=4t525XxhNQ4) (Victor Akinode): false positives and false negatives: a good part rejected versus a bad part missed.

The first week was wonderful. The second week was a disaster.

On the second Monday, Bhupinder walked into Harpreet's office holding a plastic crate.

"Madam. The red bin."

The crate held one hundred and fourteen knuckles. All rejected by the camera. All from the last four days.

Harpreet picked one up, turned it to the light, ran her finger along every edge, every hole. She picked up another. And another.

"Bhupinder," she said quietly, "what is wrong with these?"

Bhupinder had already checked every single one by hand.

"Nothing, madam. Eleven have a small burr. A hundred and three are perfect."

Harpreet put the knuckle down and picked up her phone.

---

The emergency call happened at noon. Nitin from the plant floor. Mayank from the dining table. Vikas from Toronto at half past one in the morning, in a T-shirt, looking like a man who had been woken by a phone ringing on his pillow.

"A hundred and three good parts in the red bin," Nitin said. "Madam says if she wanted a machine that throws away good parts, she could hire one more tired operator."

"What's the false reject rate?" Vikas asked. His voice was calm, but he was rubbing his eyes hard.

Mayank already had it. The platform kept every verdict, and Bhupinder's hand checks went in as correction events, just like Mrs. Batra's books. "In the first week, almost zero. In the last four days, about seven percent of good parts rejected. It started on Thursday afternoon."

"What changed on Thursday afternoon?"

Nobody knew.

"Meera's driving there now," said Vikas. "Don't touch anything."

---

> **Watch first, if this is new to you:** [Data Drift Explained](https://www.youtube.com/watch?v=ZSd4uixtc8Y) (Micro Learning): why a model that worked last week can fail when the world changes, like a new coolant.

Meera spent the afternoon sitting on an upturned crate beside machine four, watching the camera's screen with her chin in her hands.

She looked at the images of rejected parts, one by one. Then the good ones. Then the rejected ones again. Around five o'clock, as the sun dropped behind the tyre factory, she sat up suddenly.

"Bhupinder ji. When did you change the coolant?"

Bhupinder frowned. "Thursday. We changed to a new coolant. Cheaper. Same quality. Purchase department's idea."

Meera turned her laptop around.

On the screen were two images of the same kind of hole. In one, from week one, the inside edge was a dull grey. In the other, from Friday, the edge had a bright, wet, silvery line, a thin film of the new coolant catching the light.

"The model has never seen this shine," Meera said. "We trained it on hundreds of images of burrs, and burrs are bright, sharp edges. So when it sees a bright line on an edge, it thinks *burr*. It's not stupid. It's doing exactly what we taught it. We just taught it in a world where the coolant was dull."

Bhupinder looked at the screen for a long time.

"So your clever computer," he said, "is confused by soap."

"My clever computer," said Meera, "has only seen one kind of soap."

---

The fix took a week, and it was not one fix but three.

**First, the light.** Meera added a small air-blower that puffed the part dry for half a second before the camera looked, and changed the lighting to come from the side, so a wet film didn't glow the same way a sharp curl of metal did. Nitin found her a blower motor from his own godown.

**Second, the data.** Every part that went in the red bin now got checked by hand, by Sonu, who had been moved to a new job: *cell technician, trainee*. He used a magnifying lamp and a simple tablet app Mayank built in an evening. Each part: tap GOOD or tap BURR. Each tap became an event in the part's story. Meera also pulled extra parts from the green bin on purpose, shiny ones and dull ones. In five days, Sonu labelled nine hundred parts.

"He's faster than me," Meera told Mayank on the phone. "And more careful. He says it's because he knows what a burr feels like at three in the morning."

Meera sent those nine hundred labelled images to Toronto. Edgewise retrained the model on them: the old dull-coolant images *and* the new shiny ones. The new model went back to the edge box on Sunday night.

**Third, the rule.** Mayank added one line to the platform: if the red-bin rate on any cell rises above double its normal level for more than two hours, send a message to Bhupinder, Meera and him. "We found this problem in four days because Bhupinder looked in the red bin," he said. "Next time, the system should look first."

By the following Wednesday, false rejects were down to about one part in a thousand. Real burrs were still being caught.

---

> **Watch first, if this is new to you:** [Federated Learning: Machine Learning on Decentralized Data (Google I/O '19)](https://www.youtube.com/watch?v=89BGjQYA0uE) (TensorFlow): training one model across many sites without moving their data.

That night, Vikas called Mayank alone.

"You know what we learned this week?" he said.

"That cheap coolant is expensive?"

Vikas laughed. "That too. No. We learned that every factory is a slightly different world. Different coolant, different lights, different dust, different parts. A model trained in Ohio doesn't know Manesar. And when we have ten plants, each one will teach the model something new."

"So we collect all the images from every plant into one place and train on all of them."

"That's the obvious answer," said Vikas. "Now imagine you go to Harpreet and say: *Madam, we would like to send photos of every part you make to a server, where they will sit next to photos from the plant in Pune that wants your Sakura contract.*"

Mayank winced. "She would throw me out."

"She would throw you out. So we do something else. It's called **federated learning**. Each plant's edge box learns from its own images, locally. It never sends the images out. It only sends what it learned, small number updates to the model. We combine the lessons from all plants in Toronto and send the improved model back to everyone. Every plant gets smarter. No plant sees anyone else's parts."

"Like ten students who each study a different chapter," said Mayank, "and only share their notes, not their textbooks."

"I'm stealing that," said Vikas.

![Federated learning: plants share model updates, never images](diagrams/06-federated.svg)

---

On Friday, Harpreet walked to machine four, picked up the red bin, and checked every part in it herself. Six parts. Six burrs.

She put the bin down, looked at the camera in its little hood, and said, to nobody in particular:

"Good."

Then she turned to Sonu.

"Who taught you to label like that?"

Sonu went red to his ears. "Nobody, madam. Just... I know what a bad part feels like."

Harpreet nodded slowly. "From next month, you train the others."

---

*The idea underneath:* **Real-world AI needs real-world data.** A model only knows the world it was trained in. A new coolant, new lighting or a new part can quietly break it. Watch the results, collect labelled examples from the floor, retrain, and add alarms so the system notices first. When data can't leave a site, federated learning lets many sites improve one model together.
