from _draw import *
W,G="#fff",GREY
DARK="#333"

def hot(x,y,w,h,t1,t2):
    return (f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="8" fill="{DARK}" stroke="#222" stroke-width="2"/>'
            +text(x+w/2,y+h/2-4,t1,15,bold=True,fill="#fff")+text(x+w/2,y+h/2+16,t2,14,fill="#fff"))

# 1 event storming board
b=text(520,32,"Event storming: the check's story on one wall",19,bold=True)
b+=f'<line x1="20" y1="215" x2="1020" y2="215" stroke="#222" stroke-width="2" marker-end="url(#a)"/>'
b+=text(1000,240,"time",14,italic=True,fill="#444")
cmds=[(30,"Start check"),(230,"Upload capture"),(630,"Record review")]
for x,t in cmds: b+=box(x,60,180,56,t,"command",ts=16)
evs=[(30,"Check","Started"),(230,"Capture","Uploaded"),(430,"Analysis","Completed"),(630,"Review","Completed"),(830,"Result","Released")]
for x,a,c in evs: b+=box(x,140,180,64,a+" "+c,"event",fill=G,ts=15)
b+=box(430,260,180,64,"If HIGH:","request review",dash=True,ts=16)+text(520,346,"policy",14,italic=True,fill="#444")
b+=arrow(520,204,520,256,dash=True)
b+=hot(630,260,200,64,"Hot spot","nobody on shift?")
b+=hot(840,260,180,64,"Hot spot","user deletes account?")
b+=text(520,400,"Grey = event (past tense). White = command. Dashed = policy (\"whenever X, do Y\"). Black = open question.",14,italic=True)
svg('02-event-storming.svg',430,b)

# 2 one word, three meanings
b=text(520,36,"One word, three meanings",19,bold=True)
cols=[("Analysis","\"result\" = model output",["breathing rate 22/min","cough score 0.81","risk HIGH, p=0.74","model v3.1"]),
      ("Clinical review","\"result\" = assessment",["risk MEDIUM","reason: mild only","reviewer Dr Rao","overrides model"]),
      ("Check (user-facing)","\"result\" = what we said",["\"Medium risk\"","\"Book a GP visit\"","released 11:40","wording v12"])]
for i,(t,sub,lines) in enumerate(cols):
    x=30+i*340
    b+=box(x,60,310,70,t,sub,fill=G)
    for j,l in enumerate(lines): b+=box(x,145+j*52,310,44,l,ts=15)
b+=text(520,385,"Three models, three owners. Forcing them into one \"Result\" class couples them all.",15,italic=True)
svg('02-one-word.svg',410,b)

# 3 context map
b=text(520,32,"Checkwell's bounded contexts",19,bold=True)
b+=box(40,70,240,80,"Accounts","who the user is (PII)")
b+=box(400,70,240,80,"Check","story + release rule",fill=G)
b+=box(760,70,240,80,"Notification","push, in-app")
b+=box(40,250,240,80,"Capture","media in S3")
b+=box(400,250,240,80,"Analysis","runs the model")
b+=box(760,250,240,80,"Clinical review","queue, assessment")
b+=box(400,420,240,70,"Model vendor / ML","outside our control",dash=True)
b+=arrow(280,110,396,110)+text(338,98,"user id",13,italic=True)
b+=arrow(640,110,756,110)+text(698,98,"events",13,italic=True)
b+=arrow(160,250,410,152)+text(250,190,"events",13,italic=True)
b+=arrow(520,250,520,154)+text(560,205,"events",13,italic=True)
b+=arrow(880,250,630,152)+text(790,190,"events",13,italic=True)
b+=arrow(520,420,520,334)
b+=f'<rect x="420" y="352" width="200" height="34" fill="#fff" stroke="#222" stroke-width="2"/>'+text(520,375,"anti-corruption layer",14,bold=True)
b+=text(520,530,"Contexts talk through ids and published events, never through each other's tables.",15,italic=True)
svg('02-context-map.svg',560,b)

# 4 aggregate
b=text(520,32,"The Check aggregate: one rule, one boundary",19,bold=True)
b+=f'<rect x="250" y="60" width="540" height="320" rx="14" fill="{G}" stroke="#222" stroke-width="3"/>'
b+=text(520,92,"Check C-81 (one transaction, one stream)",17,bold=True)
for i,(t,s) in enumerate([("status","AWAITING_REVIEW"),("model risk","HIGH (v3.1)"),("review outcome","none yet"),("released result","none")]):
    b+=box(290,110+i*58,460,48,t+":  "+s,ts=16)
b+=text(520,366,"Rule: a HIGH check is released only after a review outcome.",15,italic=True)
b+=box(20,110,190,56,"user U-7","by id only")+arrow(210,138,286,138,dash=True)
b+=box(830,110,190,56,"media M-12","by id only")+arrow(830,138,754,138,dash=True)
b+=box(20,250,190,56,"review R-4","by id only")+arrow(210,278,286,278,dash=True)
b+=box(830,250,190,56,"Dr Rao","by id only")+arrow(830,278,754,278,dash=True)
b+=text(520,420,"Inside: what the rule needs to be checked atomically. Outside: everything else, referenced by id.",15,italic=True)
svg('02-aggregate.svg',440,b)

# 5 write skew across aggregates
b=text(520,32,"A rule across aggregates: \"at most 20 open reviews per clinician\"",19,bold=True)
b+=box(380,60,280,60,"Dr Rao: 19 open","both read this",fill=G)
b+=box(60,170,330,70,"Assigner A","sees 19, assigns R-50")
b+=box(650,170,330,70,"Assigner B","sees 19, assigns R-51")
b+=arrow(460,120,260,166)+arrow(580,120,780,166)
b+=arrow(225,240,420,316)+arrow(815,240,620,316)
b+=box(380,320,280,64,"Dr Rao: 21 open","rule broken",fill="#fff")
b+=text(520,430,"Each step was valid on its own. Together they broke the rule (write skew).",15,italic=True)
svg('02-write-skew.svg',460,b)

# 6 keep identity apart
b=text(520,32,"Keep who-you-are apart from what-we-found",19,bold=True)
b+=box(40,70,400,180,"","",fill=W)
b+=text(240,100,"Accounts (PII)",18,bold=True)
for i,l in enumerate(["name: Asha K.","date of birth","email, phone","U-7  &#8596;  P-9f3a"]): b+=text(240,135+i*28,l,15)
b+=box(600,70,400,180,"","",fill=G)
b+=text(800,100,"Check, Analysis, Review",18,bold=True)
for i,l in enumerate(["subject: P-9f3a","CheckStarted ...","AnalysisCompleted ...","no name, no email"]): b+=text(800,135+i*28,l,15)
b+=arrow(440,160,596,160)+text(518,148,"pseudonym",13,italic=True)
b+=text(520,300,"Health facts carry a pseudonym. The link to a real person lives in one place.",15,italic=True)
b+=text(520,326,"Deleting a person = removing one link and one key, not rewriting every event.",15,italic=True)
svg('02-pseudonym.svg',350,b)
