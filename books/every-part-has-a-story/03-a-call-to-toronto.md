# Chapter 3: A Call to Toronto

Vikas Hazrati had been Mayank's boss for nine years.

Back then, Vikas ran a software consultancy in Noida that grew from five people in a rented flat to two hundred in a glass building. He had hired Mayank as a nervous young developer and, over the years, turned him into an architect. He taught him that good software starts with a good question, that you should write the design down before the code, and that you should never, ever promise a customer a date on the first call.

Two years ago, Vikas had moved to Canada. Last year, Mayank had seen on LinkedIn that he'd co-founded a company called *Edgewise Labs*. Something about AI and factories.

It was nine in the evening in Gurugram, so ten-thirty in the morning in Toronto. Vikas picked up on the second ring.

"Mayank! I heard you finally escaped the maps."

"News travels fast."

"Your old team lead posted a farewell photo. You looked happy. Suspiciously happy." Vikas's face filled the screen: same rimless glasses, more grey at the temples, a whiteboard behind him covered in boxes and arrows. "So. Are you calling me for a job?"

"I'm calling you for a steering knuckle."

---

Mayank told him everything: the godown, the arm, Harpreet, the four thousand knuckles, the burr, the breakdowns, Mr. Ishikawa in March.

Vikas listened without interrupting. That was another thing Mayank remembered about him.

When Mayank finished, Vikas leaned back.

> **Watch first, if this is new to you:**
>
> - [But what is a neural network?](https://www.youtube.com/watch?v=aircAruvnKk) (3Blue1Brown): what an AI "model" actually is; the best first video on machine learning.
> - [What happens when edge computing with AI comes to the shop floor?](https://www.youtube.com/watch?v=UISrhpzY2F8) (Engineering TV): why AI runs next to the machine instead of in the cloud.

"Do you know what Edgewise does?"

"Something with AI in factories."

"Something with AI in factories," Vikas repeated, amused. "Let me be more precise. We put a small computer, we call it the edge box, right next to the machine. Not in the cloud. *Next to the machine.* It reads from cameras and sensors. It runs AI models right there, in milliseconds, even if the internet is down. Two things we do well." He held up two fingers. "One: **visual inspection.** A camera looks at every part and the model says good or bad. Burrs, cracks, missing holes, wrong colour. Two: **predictive maintenance.** We listen to a machine. Vibration, motor current, temperature. And we tell you a bearing is wearing out days before it fails."

Mayank felt the hair on his arms stand up.

"Vikas. That is exactly—"

"I know. Wait." Vikas's face grew serious. "Here's my problem. We have a good product. We have three customers in Canada and one in Ohio. In India, where I *want* to be, because India is where the factories are growing, we have zero customers. Zero. Because I'm sitting in Toronto, and Indian plant owners don't buy AI from a man on a video call. They buy from someone who shows up at their gate. Someone they've known for ten years."

"Someone like Nitin," said Mayank.

"Someone like Nitin."

---

They set up a three-way call for the next evening. Nitin joined from his office, Mrs. Batra's incense smoke drifting across the camera. Vikas joined from Toronto. Mayank sat at his sister's dining table with a paper napkin and a pen.

"I'm going to draw what I think we are building," Mayank said. "Stop me when I'm wrong."

He drew a box in the corner.

"This is one CNC machine at Harpreet's plant. Next to it, Nitin's arm. The arm picks a raw casting from a bin and puts it in the machine. The machine cuts it. The arm takes the finished part out."

"So far so good," said Nitin.

"Now, instead of dropping the part in the bin, the arm holds it in front of a camera." Mayank drew a small eye. "Vikas's camera. Vikas's edge box decides in half a second: good or bad. Good goes in the green bin. Bad goes in the red bin. Every part. Every shift. Three in the morning, same as three in the afternoon."

"Burrs," said Vikas. "We can train for burrs."

"Meanwhile, Vikas's edge box is also listening. To the arm's joints. To the machine's spindle. If something starts to go wrong, it notices before Bhupinder's ears do."

He drew an arrow going up, out of the box, to a cloud.

"And everything that happens, every part loaded, every inspection result, every warning, goes up here. To a platform. That's my part." He drew a rough cylinder inside the cloud. "Every part gets an ID, a small code laser-marked on it. And for every ID, we keep its whole life story. Which casting. Which machine. Which tool. Which shift. What the camera saw. Good or bad. When Mr. Ishikawa asks about a part, Harpreet types the ID and gets the story in seconds."

He finished the sketch and held it up to the camera:

![The Smart Cell: arm, camera, edge box and cloud platform](diagrams/03-smart-cell.svg)

"We'll call it a *Smart Cell*," Mayank said. "Not an arm. Not a camera. Not software. A cell that loads, checks, warns and remembers."

---

For a moment, none of them spoke.

"Who installs all this?" Vikas asked finally. "My team is in Toronto. I have one field engineer in Delhi, Meera."

"I do," said Nitin. "My technicians install drives in fifty plants a year. And if something breaks at two in the morning, my van is there by six. Kaitong spares, from my godown."

"And who sells it?"

"I do," said Nitin again. "Harpreet madam has bought from me for six years. She trusts me." He paused. "Well. She trusts Mayank more since yesterday. But she trusts *us*."

"And the platform?" Vikas asked Mayank. "You'll build it alone?"

"To start with, yes. Small. Just enough for one cell. If it works, we'll talk about more."

Vikas was quiet. Then he smiled, the slow smile Mayank remembered from the old days, the one that meant *this could actually work*.

"You know what I like about this?" Vikas said. "Each of us alone has a piece. Nitin has an arm and a relationship. I have AI but no way in. You have a platform but nothing to connect it to. Alone, we each get 'very nice'. Together—"

"Together we solve all three of her problems," said Mayank.

"Let's not get excited," said Nitin, who was clearly very excited. "She gave us one week. Six days now."

---

*The idea underneath:* **Three partial answers can make one whole one.** The arm, the edge AI and the platform were each incomplete. Together they covered labour, quality, breakdowns and proof. A good partnership is one where each partner fills a gap the others cannot.
