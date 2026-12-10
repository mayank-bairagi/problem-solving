from _draw import *
W,G="#fff",GREY

# 1 hazard chain
b=text(520,32,"From a software fault to a person harmed",19,bold=True)
chain=[("Hazard","model underestimates","breathing rate"),("Sequence","dim light + real","chest infection"),("Hazardous situation","result says LOW;","user feels reassured"),("Harm","treatment delayed","by days")]
for i,(t,a,c) in enumerate(chain):
    x=30+i*252
    f=G if i==3 else W
    b+=f'<rect x="{x}" y="70" width="222" height="130" rx="8" fill="{f}" stroke="#222" stroke-width="2"/>'
    b+=text(x+111,105,t,17,bold=True)+text(x+111,140,a,14)+text(x+111,162,c,14)
    if i<3: b+=arrow(x+222,135,x+248,135)
b+=text(155,240,"P1: how likely the sequence",14,italic=True)+text(155,260,"leads to the situation",14,italic=True)
b+=text(785,240,"P2: how likely the situation",14,italic=True)+text(785,260,"leads to harm",14,italic=True)
b+=text(520,310,"Risk = how likely the harm (P1 x P2) combined with how bad it is (severity).",15,bold=True)
b+=text(520,336,"A bug is not yet a risk. A risk is a path from a bug to a person.",15,italic=True)
svg('06-harm-chain.svg',360,b)

# 2 risk matrix + controls
b=text(520,32,"Estimate, then control in a fixed order",19,bold=True)
sev=["negligible","minor","serious","critical"]
prob=["frequent","occasional","remote","improbable"]
fills={(0,2):"#555",(0,3):"#555",(1,2):"#555",(1,3):"#555",(0,1):G,(1,1):G,(2,2):G,(2,3):G,(3,3):G,(1,0):G,(0,0):G}
b+=text(270,70,"severity  ->",14,italic=True)
for j,s in enumerate(sev): b+=text(150+j*90+45,92,s,13,bold=True)
for i,p in enumerate(prob):
    b+=text(140,120+i*50+10,p,13,bold=True,anchor="end")
    for j in range(4):
        f=fills.get((i,j),W)
        b+=f'<rect x="{150+j*90}" y="{100+i*50}" width="90" height="50" fill="{f}" stroke="#222" stroke-width="2"/>'
b+=text(330,330,"dark = unacceptable, grey = reduce if practicable",13,italic=True)
b+=text(780,70,"Risk control options, in order",16,bold=True)
ctl=[("1. Safe by design","HIGH always reviewed; reject dim video"),("2. Protective measures","timers, reconciliation alarms"),("3. Information for safety","\"not a diagnosis; seek care if...\"")]
for i,(t,s) in enumerate(ctl):
    b+=box(560,95+i*80,450,66,t,s,fill=G if i==0 else W,ts=16)
b+=text(780,350,"A warning label is the weakest control, not the first.",14,italic=True)
svg('06-risk-matrix.svg',380,b)

# 3 software items by class
b=text(520,32,"Draw borders so the strict class stays small",19,bold=True)
items=[("Release rule + Check","C",G),("Clinical review + timers","C",G),("Analysis + model","B",G),("Capture","B",W),("Notification","B",W),("Accounts, settings","A",W),("Marketing site, analytics","A",W)]
for i,(n,c,f) in enumerate(items):
    y=65+i*48
    b+=cells(40,y,[c],56,42,[f],17)+box(96,y,420,42,n,ts=15)
b+=box(600,70,410,120,"","",fill=W)
b+=text(805,100,"SOUP (third-party software)",16,bold=True)
for i,l in enumerate(["Postgres 16, Temporal SDK, JSON lib","each: version, purpose, known","anomalies, how we watch for updates"]):
    b+=text(805,128+i*22,l,14)
b+=text(805,240,"Classes are illustrative. The rule:",14,italic=True)
b+=text(805,262,"an item may take a lower class only if",14,italic=True)
b+=text(805,284,"the architecture keeps its failures from",14,italic=True)
b+=text(805,306,"reaching the higher-class items.",14,italic=True)
b+=text(520,420,"Bounded contexts (Chapter 2) are also the segregation that keeps most code out of the strict class.",14,italic=True)
svg('06-software-items.svg',440,b)

# 4 V model
b=text(520,32,"Design controls: each step on the left is checked on the right",19,bold=True)
L=[("User needs","\"know if I should see a GP\""),("Design inputs","REQ-14: HIGH reviewed first"),("Design outputs","code, config, model, IFU")]
R=[("Validation","real users, clinical study"),("Verification","tests prove REQ-14"),("Design review","outputs match inputs?")]
for i,(t,s) in enumerate(L):
    b+=box(30+i*60,70+i*100,340,70,t,s,ts=16)
for i,(t,s) in enumerate(R):
    b+=box(670-i*60,70+i*100,340,70,t,s,fill=G,ts=16)
for i in range(3):
    b+=arrow(370+i*60,105+i*100,666-i*60,105+i*100,dash=True)
b+=arrow(200,140,230,166)+arrow(260,240,290,266)
b+=arrow(780,266,810,240)+arrow(840,166,870,140)
b+=box(330,380,380,60,"Design transfer","release: what shipped, with which evidence",fill=W,ts=16)
b+=arrow(520,340,520,376)
b+=text(520,480,"Verification: did we build it right? Validation: did we build the right thing?",15,bold=True)
svg('06-v-model.svg',500,b)

# 5 traceability chain
b=text(520,32,"Traceability: every link is a fact the build can check",19,bold=True)
top=[(30,"RISK-07","missed HIGH",G),(390,"CTRL-03","release rule",W),(750,"REQ-14","review before release",G)]
bot=[(750,"Check.decide()","commit a1f3",W),(390,"TEST-221","given HIGH, no review",W),(30,"Release 2.8","passed, signed",W)]
for x,t,sub,f in top: b+=box(x,70,260,70,t,sub,fill=f,ts=16)
for x,t,sub,f in bot: b+=box(x,250,260,70,t,sub,fill=f,ts=16)
b+=arrow(290,105,386,105)+text(338,92,"controlled by",13,italic=True)
b+=arrow(650,105,746,105)+text(698,92,"specified as",13,italic=True)
b+=arrow(880,140,880,246)+text(900,198,"implemented in",13,italic=True,anchor="start")
b+=arrow(750,285,654,285)+text(702,272,"verified by",13,italic=True)
b+=arrow(390,285,294,285)+text(342,272,"passed in",13,italic=True)
b+=text(520,380,"Ids live in tickets, commits, test names and release notes. CI builds the matrix on every merge.",15,italic=True)
b+=text(520,406,"A requirement with no test, or a risk with no control, fails the build.",15,bold=True)
svg('06-trace.svg',430,b)

# 6 model change
b=text(520,32,"Changing the model: a release, not a file copy",19,bold=True)
st=[("Train v3.2","data + code versioned"),("Frozen test set","incl. subgroups"),("Shadow","runs, not shown"),("Canary","5% of LOW/MED"),("Full","v3.1 kept for rollback")]
for i,(t,s) in enumerate(st):
    x=20+i*204
    b+=box(x,80,184,74,t,s,fill=G if i in (1,2) else W,ts=16)
    if i<4: b+=arrow(x+184,117,x+200,117)
b+=text(520,210,"Acceptance criteria are written before training: sensitivity for HIGH >= v3.1, per subgroup.",15)
b+=text(520,240,"Each gate is recorded as evidence. A failed gate stops the release.",15)
b+=text(520,290,"Every AnalysisCompleted event names the model version (Chapter 3), so any result can be traced to it.",14,italic=True)
svg('06-model-change.svg',320,b)
