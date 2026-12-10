"""Builds every diagram for 'Every Part Has a Story'. Run from this folder: python3 build_diagrams.py"""
from _draw import svg, text, box, arrow, GREY

DARK = "#bbb"

def label(x, y, t, size=16, **kw):
    return text(x, y, t, size, **kw)

# ---------- Ch 2: three problems, one arm ----------
b = label(520, 40, "Harpreet's three problems", 24, bold=True)
probs = [("Tired night shift", "nobody checks every part"),
         ("Machines break", "without any warning"),
         ("No proof", "of one part's history")]
for i, (t, s) in enumerate(probs):
    x = 40 + i * 330
    b += box(x, 80, 300, 100, t, s, fill=GREY if i == 0 else "#fff", ts=22)
b += f'<rect x="40" y="215" width="300" height="70" rx="8" fill="#fff" stroke="#222" stroke-width="2"/>'
b += label(190, 245, "The robot arm", 22, bold=True) + label(190, 272, "loads and unloads only", 16, fill="#444")
b += arrow(190, 215, 190, 184)
b += label(535, 245, "?", 48, bold=True) + label(865, 245, "?", 48, bold=True)
b += label(520, 330, "An arm alone answers part of one problem out of three.", 20, italic=True)
svg("02-three-problems.svg", 360, b)

# ---------- Ch 3: the Smart Cell ----------
b = label(520, 38, "The Smart Cell: three partners, one cell", 24, bold=True)
row = [("Casting", "raw part"), ("Arm", "loads · Nitin"), ("CNC", "cuts"), ("Arm", "unloads · Nitin"), ("Camera", "good or bad? · Vikas")]
xs = [15, 222, 429, 636, 843]
for (t, s), x in zip(row, xs):
    b += box(x, 70, 182, 80, t, s, fill=GREY if t in ("Arm", "Camera") else "#fff", ts=22)
for x in xs[:-1]:
    b += arrow(x + 182, 110, x + 205, 110)
b += box(843, 200, 85, 70, "Green", "good", ts=18)
b += box(938, 200, 87, 70, "Red", "reject", fill=GREY, ts=18)
b += arrow(885, 152, 885, 198)
b += arrow(981, 152, 981, 198)
b += box(230, 230, 470, 90, "Edge box (Vikas)", "on site · sees · listens · predicts · works offline", fill=GREY, ts=22)
for x in (313, 520, 727):
    b += arrow(x, 152, 300 + (x - 313) * 0.8 + 60, 228, dash=True)
b += arrow(465, 322, 465, 388)
b += label(480, 362, "events", 16, anchor="start", fill="#444")
b += box(150, 390, 630, 100, "Cloud platform (Mayank)", "every part's story · dashboards · an assistant you can ask", ts=24)
svg("03-smart-cell.svg", 515, b)

# ---------- Ch 5: a part's story, from edge to cloud ----------
b = label(520, 38, "Every part has a story: events from the edge to the cloud", 24, bold=True)
b += box(20, 90, 230, 130, "Edge box", "turns arm, CNC and camera", fill=GREY, ts=22)
b += label(135, 200, "actions into events", 14, fill="#444")
b += box(40, 260, 190, 80, "Buffer", "keeps events if Wi-Fi drops", dash=True, ts=20)
b += arrow(135, 222, 135, 258, dash=True)
b += arrow(252, 155, 318, 155)
# the stream as a conveyor of event cells
b += f'<rect x="320" y="120" width="380" height="70" rx="8" fill="#fff" stroke="#222" stroke-width="2"/>'
for i in range(6):
    b += f'<rect x="{335 + i*60}" y="135" width="50" height="40" fill="{GREY if i%2 else "#fff"}" stroke="#222" stroke-width="2"/>'
b += label(510, 215, "the stream: one long, ordered belt of events", 16, fill="#444")
b += arrow(702, 140, 780, 105)
b += arrow(702, 170, 780, 245)
b += box(782, 60, 240, 90, "Part history", "look up any part by ID", ts=22)
b += box(782, 200, 240, 90, "Dashboard", "parts per hour, good vs bad", ts=22)
b += box(782, 330, 240, 80, "Next month's screen", "replays old events", dash=True, ts=18)
b += arrow(702, 180, 780, 360, dash=True)
b += label(520, 420, "Events are facts. They are written once and never changed.", 19, italic=True)
b += label(520, 450, "New screens are new readers at the end of the belt.", 19, italic=True)
svg("05-edge-to-cloud.svg", 480, b)

# ---------- Ch 5: duplicates ----------
b = label(520, 38, "Expect every message twice. Count it once.", 24, bold=True)
evs = [("e-71", False), ("e-72", False), ("e-72", True), ("e-73", False)]
for i, (e, dup) in enumerate(evs):
    b += box(30, 70 + i * 80, 170, 60, e, "PartInspected", fill=GREY if dup else "#fff", ts=20)
    b += arrow(202, 100 + i * 80, 378, 150 + i * 40)
b += label(115, 400, "grey: resent after the Wi-Fi drop", 15, italic=True, fill="#444")
b += f'<rect x="380" y="110" width="260" height="200" rx="8" fill="#fff" stroke="#222" stroke-width="2"/>'
b += label(510, 160, "Reader", 24, bold=True)
b += label(510, 210, "Seen this ID before?", 18, fill="#444")
b += label(510, 245, "Yes: skip it.", 18, fill="#444")
b += label(510, 275, "No: count it.", 18, fill="#444")
b += box(380, 345, 260, 70, "Seen IDs", "e-71, e-72, e-73", dash=True, ts=18)
b += arrow(510, 312, 510, 343, dash=True)
b += arrow(642, 210, 760, 210)
b += box(762, 160, 250, 100, "Part count: 3", "not 4", ts=24)
svg("05-duplicates.svg", 440, b)

# ---------- Ch 6: federated learning ----------
b = label(520, 38, "Federated learning: share the notes, not the textbook", 24, bold=True)
plants = ["Manesar", "Pune", "Ohio"]
for i, p in enumerate(plants):
    x = 40 + i * 330
    b += box(x, 300, 300, 120, p + " plant", "images stay here", fill=GREY, ts=22)
    b += label(x + 150, 400, "edge box learns locally", 15, fill="#444")
    b += arrow(x + 110, 298, 440 + i * 80 - 40, 182)
    b += arrow(560 + i * 80 - 120, 182, x + 190, 298, dash=True)
b += box(330, 80, 380, 100, "Klyff (Toronto)", "combines every plant's lessons", ts=22)
b += label(520, 470, "Solid arrows: small model updates go up.   Dashed: the improved model comes back.", 17, italic=True)
b += label(520, 500, "No plant ever sees another plant's parts.", 17, italic=True)
svg("06-federated.svg", 530, b)

# ---------- Ch 7: from warning to action ----------
b = label(520, 38, "A warning becomes a decision", 24, bold=True)
top = [("Edge warning", "spindle: 4–7 days", GREY), ("Assistant", "asks real sources", "#fff"),
       ("Repair window", "Wed night, with sources", "#fff"), ("Bhupinder", "decides, opens it", GREY),
       ("Shreyansh van", "bearing kit in 2 h", "#fff")]
xs = [15, 222, 429, 636, 843]
for (t, s, f), x in zip(top, xs):
    b += box(x, 80, 182, 90, t, s, fill=f, ts=20)
for x in xs[:-1]:
    b += arrow(x + 182, 125, x + 205, 125)
srcs = [("Cell history", "warnings, cycles"), ("Production plan", "orders due"), ("Maintenance log", "last repairs"), ("Shreyansh stock", "spares in godown")]
for i, (t, s) in enumerate(srcs):
    x = 15 + i * 257
    b += box(x, 270, 240, 80, t, s, ts=20)
    b += arrow(x + 120, 268, 253 + i * 40, 172, dash=True)
b += label(520, 400, "Sensors warn, software gathers the facts,", 19, italic=True)
b += label(520, 428, "a person decides, and the godown delivers.", 19, italic=True)
svg("07-warning-to-action.svg", 455, b)

# ---------- Ch 8: two stories ----------
b = label(520, 38, "The audit: one full story, one empty one", 24, bold=True)
b += label(30, 90, "Machine 4 (Smart Cell)   part MP-4-028417", 20, bold=True, anchor="start")
steps = [("Casting", "lot L-2417"), ("CNC", "tool T12, 17 h"), ("Camera", "model v7: GOOD"), ("Green bin", ""), ("Box", "SK-B-1206"), ("Shipment", "to Sakura")]
for i, (t, s) in enumerate(steps):
    x = 20 + i * 170
    b += box(x, 110, 150, 80, t, s or None, fill=GREY if t == "Camera" else "#fff", ts=19)
    if i < 5:
        b += arrow(x + 150, 150, x + 168, 150)
b += label(30, 260, "Machine 9 (by hand)   part MP-9-011260", 20, bold=True, anchor="start")
b += box(20, 280, 150, 80, "Made 12 Feb", None, ts=19)
b += f'<rect x="190" y="280" width="660" height="80" rx="8" fill="#fff" stroke="#222" stroke-width="2" stroke-dasharray="7 5"/>'
b += label(520, 327, "no events: no tool, no camera, no inspection record", 18, italic=True, fill="#444")
b += arrow(850, 320, 868, 320)
b += box(870, 280, 150, 80, "Box", "SK-B-0981", ts=19)
b += label(520, 420, "A full story lets Sakura return one part instead of a whole week.", 19, italic=True)
svg("08-two-stories.svg", 450, b)

# ---------- Ch 9: who owns what ----------
b = label(520, 38, "Who owns what", 24, bold=True)
b += box(370, 70, 300, 90, "Harpreet", "the customer", fill=GREY, ts=24)
b += box(320, 220, 400, 100, "Shreyansh Automation (Nitin)", "the front door · one bill · 2 a.m. van", ts=22)
b += arrow(520, 218, 520, 164)
b += label(530, 195, "one relationship", 15, anchor="start", fill="#444")
parts = [("Arm, fence, spares", "owned by Shreyansh"), ("Edge box and AI models", "owned by Klyff"), ("New platform company", "owned by all three")]
for i, (t, s) in enumerate(parts):
    x = 30 + i * 340
    b += box(x, 400, 320, 90, t, s, fill=GREY if i == 2 else "#fff", ts=21)
    b += arrow(x + 160, 398, 420 + i * 100, 324)
b += label(520, 535, "Whoever causes a penalty pays it. Nobody hides behind anybody.", 19, italic=True)
svg("09-who-owns-what.svg", 565, b)

# ---------- Ch 10: the loop that leads to robots that learn ----------
b = label(520, 38, "Why every part's story matters for what comes next", 24, bold=True)
loop = [(380, 70, "More Smart Cells", "in more plants"), (700, 230, "More part stories", "and human labels"),
        (380, 390, "Better models", "fewer mistakes"), (60, 230, "More trust", "more orders")]
for x, y, t, s in loop:
    b += box(x, y, 280, 90, t, s, fill=GREY if t == "More part stories" else "#fff", ts=22)
b += arrow(662, 120, 790, 228)
b += arrow(790, 322, 662, 430)
b += arrow(378, 430, 250, 322)
b += arrow(250, 228, 378, 120)
b += f'<rect x="740" y="400" width="280" height="90" rx="8" fill="#fff" stroke="#222" stroke-width="2" stroke-dasharray="7 5"/>'
b += label(880, 440, "Robots that learn", 22, bold=True) + label(880, 466, "by watching (physical AI)", 15, fill="#444")
b += arrow(890, 322, 890, 398, dash=True)
svg("10-flywheel.svg", 520, b)
print("built")
