from _draw import *
W,G="#fff",GREY

# 1 ambiguity to plan
b=text(520,32,"From a vague ask to a first step the team can take",19,bold=True)
st=[("Vague ask","\"ready for a partner","with 2M users\"",1000),("Questions","what does ready mean?","what must not break?",820),("Options","3 paths, each with","cost, risk, time",640),("One-page plan","milestones, owners,","decision points",460),("First slice","2 weeks, visible,","teaches us most",280)]
for i,(t,a,c,w) in enumerate(st):
    y=60+i*76
    x=520-w/2
    b+=f'<rect x="{x}" y="{y}" width="{w}" height="64" rx="8" fill="{G if i==4 else W}" stroke="#222" stroke-width="2"/>'
    b+=text(520,y+26,t,17,bold=True)+text(520,y+48,a+" "+c,14,fill="#444")
b+=text(520,470,"Each step narrows the problem. Write each one down; share it before moving on.",15,italic=True)
svg('08-ambiguity.svg',500,b)

# 2 decision doors
b=text(520,32,"Match the weight of the process to the weight of the decision",19,bold=True)
b+=text(110,220,"blast",15,bold=True)+text(110,240,"radius",15,bold=True)
b+=text(610,460,"how hard to reverse  ->",15,bold=True)
b+=text(200,140,"wide",14,italic=True,anchor="end")+text(200,320,"narrow",14,italic=True,anchor="end")
cells_=[(220,70,"ADR + review","new integration event",G),(620,70,"Design doc, wide review","event store, data model",G),
        (220,250,"Just do it","library choice inside a module",W),(620,250,"ADR","module's storage engine",W)]
for x,y,t,s,f in cells_: b+=box(x,y,380,150,t,s,fill=f,ts=17)
b+=text(410,428,"easy",14,italic=True)+text(810,428,"hard (one-way door)",14,italic=True)
svg('08-doors.svg',480,b)

# 3 delegation ladder
b=text(520,32,"Growing an engineer: hand over one rung at a time",19,bold=True)
rungs=[("1. I do, you watch","explain my reasoning out loud"),("2. We do it together","pairing; you drive, I navigate"),("3. You do, I review","design first, then code"),("4. You do, you tell me","I ask questions, rarely change"),("5. You teach someone else","the real test of understanding")]
for i,(t,s) in enumerate(rungs):
    y=360-i*66
    x=40+i*120
    b+=box(x,y,520,56,t,s,fill=G if i==4 else W,ts=16)
b+=text(220,110,"Move up when they succeed;",14,italic=True)+text(220,132,"step down for a new kind of work.",14,italic=True)
svg('08-ladder.svg',440,b)

# 4 blameless
b=text(520,32,"Two ways to review the same incident",19,bold=True)
b+=f'<line x1="520" y1="55" x2="520" y2="370" stroke="#222" stroke-width="1" stroke-dasharray="4 6"/>'
b+=text(260,75,"Blame",18,bold=True)+text(780,75,"Learning",18,bold=True)
bl=["Who changed the timeout?","Why didn't you test it?","Be more careful.","Result: people hide mistakes"]
le=["What did the person know at the time?","Why did the system allow it?","What control stops the whole class?","Result: people report early"]
for i,(a,c) in enumerate(zip(bl,le)):
    f=G if i==3 else W
    b+=box(40,100+i*64,440,52,a,fill=f,ts=15)+box(560,100+i*64,440,52,c,fill=f,ts=15)
b+=text(520,400,"In health software, an engineer who speaks up early is a patient safety control.",15,italic=True)
svg('08-blameless.svg',430,b)

# 5 audiences
b=text(520,32,"One decision, three audiences",19,bold=True)
b+=box(330,60,380,64,"Decision","delay partner launch by 3 weeks",fill=G)
aud=[("CEO / board","what, cost, risk, ask","\"3 weeks later, or we","launch without audit proof\""),
     ("Clinical lead","patient impact first","\"no change to review;","we gain a full trail\""),
     ("Engineers","why + what changes","\"expand/contract on events;","here is the ADR\"")]
for i,(t,s,q1,q2) in enumerate(aud):
    x=30+i*340
    b+=box(x,190,320,64,t,s,ts=17)+arrow(520,124,x+160,186)
    b+=text(x+160,290,q1,14,italic=True)+text(x+160,312,q2,14,italic=True)
b+=text(520,370,"Lead with the decision and its impact in their terms. Details on request.",15,italic=True)
svg('08-audiences.svg',400,b)

# 6 overlap
b=text(520,32,"Hyderabad and Melbourne: protect the overlap",19,bold=True)
def day(y,label,start,blocks):
    s=text(150,y+30,label,15,bold=True,anchor="end")
    for h in range(0,13):
        x=170+h*64
        s+=f'<line x1="{x}" y1="{y-8}" x2="{x}" y2="{y+52}" stroke="#bbb" stroke-width="1"/>'
        v=start+h; s+=text(x,y-14,f"{int(v)%24:02d}:{int(round((v%1)*60)):02d}",12,fill="#444")
    for (a,c,t,f) in blocks:
        s+=f'<rect x="{170+a*64}" y="{y}" width="{(c-a)*64}" height="44" fill="{f}" stroke="#222" stroke-width="2"/>'+text(170+(a+c)*32,y+28,t,14,bold=True)
    return s
b+=day(90,"IST",8,[(1,4,"overlap",G),(4,9,"deep work, reviews",W)])
b+=day(200,"AEST",12.5,[(1,4,"overlap",G),(4,7,"Melbourne afternoon",W)])
b+=text(520,300,"(IST = AEST - 4.5 h; AEDT in summer makes it 5.5 h.)",14,italic=True)
b+=text(520,336,"Overlap: decisions, design debates, pairing. Never status: status is written.",15,bold=True)
b+=text(520,362,"Outside it: async by default. Write the question so it can be answered without you.",15,italic=True)
svg('08-overlap.svg',390,b)
