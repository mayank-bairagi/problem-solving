from _draw import *
W,G="#fff",GREY

def diamond(cx,cy,w,h,t):
    return (f'<polygon points="{cx},{cy-h/2} {cx+w/2},{cy} {cx},{cy+h/2} {cx-w/2},{cy}" fill="#fff" stroke="#222" stroke-width="2"/>'
            +text(cx,cy+6,t,15,bold=True))

# 1 high-risk path
b=text(520,32,"The high-risk path: minutes of code, hours of waiting",19,bold=True)
b+=box(30,70,170,60,"Analyse","model, ~10 s")+arrow(200,100,256,100)
b+=diamond(320,100,120,70,"HIGH?")+arrow(380,100,436,100)+text(408,90,"yes",13,italic=True)
b+=box(440,70,190,60,"Request review","assign clinician")+arrow(630,100,686,100)
b+=box(690,70,320,60,"Wait for outcome","up to 2 h",fill=G)
b+=arrow(320,135,320,356)+text(340,250,"no",13,italic=True,anchor="start")
b+=arrow(850,130,850,176)+text(870,158,"no outcome",13,italic=True,anchor="start")
b+=box(690,180,320,60,"Escalate to on-call","wait up to 6 h more",fill=G)
b+=arrow(850,240,850,286)+text(870,268,"still none",13,italic=True,anchor="start")
b+=box(690,290,320,60,"Safe fallback","\"could not review; seek care if unwell\"")
b+=box(240,360,280,60,"Release result","command on Check",fill=G)+arrow(520,390,586,390)+box(590,360,180,60,"Notify user")
b+=arrow(690,150,500,356,dash=True)+text(560,250,"outcome",13,italic=True)
b+=arrow(760,350,700,356,dash=True)
b+=text(520,470,"Grey steps can take hours and must survive deploys, crashes and weekends.",15,italic=True)
svg('05-high-risk-path.svg',500,b)

# 2 choreography vs orchestration
b=text(520,32,"Choreography vs orchestration",19,bold=True)
b+=f'<line x1="520" y1="55" x2="520" y2="420" stroke="#222" stroke-width="1" stroke-dasharray="4 6"/>'
b+=text(260,75,"Choreography: everyone reacts",17,bold=True)+text(780,75,"Orchestration: one owner",17,bold=True)
cs=[(60,"Analysis"),(200,"Review"),(340,"Check"),(480,"Notify")]
pts=[(60,110),(280,110),(60,250),(280,250)]
names=["Analysis","Clinical review","Check","Notification"]
for (x,y),n in zip(pts,names): b+=box(x,y,200,60,n,ts=16)
b+=arrow(260,140,276,140)+arrow(380,170,260,246)+arrow(260,280,276,280)
b+=text(160,200,"AnalysisCompleted",13,italic=True)+text(400,215,"ReviewCompleted",13,italic=True)
b+=text(260,360,"No one place knows where C-81 is.",15,bold=True)
b+=text(260,386,"Rename an event: a step silently stops.",15,italic=True)
b+=box(660,110,240,70,"Workflow C-81","knows the step it is on",fill=G)
for i,n in enumerate(["Analysis","Review","Check","Notify"]):
    x=560+i*115
    b+=box(x,260,105,56,n,ts=15)+arrow(780,180,x+52,256)
b+=text(780,360,"Commands out, events back.",15,bold=True)
b+=text(780,386,"Owner is a single point to watch.",15,italic=True)
svg('05-choreo-orch.svg',420,b)

# 3 compensation
b=text(520,32,"No distributed transaction: undo by compensating",19,bold=True)
steps=[("Store media","delete media"),("Analyse","(nothing to undo)"),("Assign review","unassign, free slot"),("Release result","PIVOT: no undo"),("Notify","send correction")]
for i,(s,c) in enumerate(steps):
    x=30+i*202
    pivot=(i==3)
    b+=box(x,80,182,64,s,fill=G if pivot else W,ts=16)
    if i<4: b+=arrow(x+182,112,x+200,112)
    b+=box(x,200,182,64,c,dash=True,ts=14)
    b+=arrow(x+91,144,x+91,196,dash=True)
b+=text(520,320,"User deletes account during review: run compensations backwards from the last done step.",15,italic=True)
b+=text(520,348,"After the pivot, there is no going back, only forward: corrections, not erasures.",15,bold=True)
svg('05-compensation.svg',380,b)

# 4 durable timers
b=text(520,32,"A timer is state, not a sleeping thread",19,bold=True)
b+=f'<line x1="40" y1="150" x2="1010" y2="150" stroke="#222" stroke-width="2" marker-end="url(#a)"/>'
for x,t in [(60,"09:05 review requested"),(330,"10:00 deploy"),(560,"11:05 timer fires"),(820,"11:06 escalated")]:
    b+=f'<line x1="{x+80}" y1="140" x2="{x+80}" y2="160" stroke="#222" stroke-width="3"/>'+text(x+80,128,t,14,bold=True)
b+=box(60,190,420,70,"Thread.sleep(2 h)","dies in the 10:00 deploy: no escalation, ever",dash=True)
b+=box(560,190,440,70,"timers table: (C-81, escalate, 11:05)","any worker fires it after restart",fill=G)
b+=text(520,310,"Deadlines in a health workflow are clinical rules. Store them like data.",15,italic=True)
svg('05-timers.svg',340,b)

# 5 retries + idempotency
b=text(520,32,"Every step can run twice",19,bold=True)
b+=box(40,70,240,70,"Workflow","call: assign review")
b+=box(760,70,240,70,"Clinical review","handles it")
b+=arrow(280,95,756,95)+text(520,85,"1. request (key: C-81/assign/1)",14)
b+=arrow(756,125,500,125,dash=True)+text(620,145,"2. reply lost",14,italic=True)
b+=text(390,160,"timeout",14,italic=True)
b+=arrow(280,190,756,190)+text(520,180,"3. retry, same key",14)
b+=arrow(756,220,284,220)+text(520,240,"4. \"already done\": same answer",14)
b+=f'<rect x="760" y="270" width="240" height="64" rx="8" fill="{G}" stroke="#222" stroke-width="2"/>'+text(880,298,"processed keys",15,bold=True)+text(880,318,"C-81/assign/1 -> R-4",14)
b+=text(520,380,"Retry what is safe to retry. Make the receiver idempotent so retries are always safe.",15,italic=True)
svg('05-retry.svg',410,b)

# 6 durable execution replay
b=text(520,32,"Durable execution: the workflow is event sourced too",19,bold=True)
b+=text(250,70,"Workflow code",17,bold=True)+text(780,70,"History (stored by engine)",17,bold=True)
code=["r = analyse(id)","if r == HIGH:","  request_review(id)","  await outcome, 2 h","release(id)"]
for i,l in enumerate(code):
    b+=f'<rect x="40" y="{90+i*50}" width="420" height="44" fill="{G if i<3 else W}" stroke="#222" stroke-width="2"/>'+text(60,118+i*50,l,16,anchor="start",bold=True)
hist=["ActivityCompleted: HIGH","ActivityCompleted: R-4","TimerStarted: 2 h","(worker crashed here)"]
for i,l in enumerate(hist):
    b+=box(600,90+i*50,410,44,l,ts=15,dash=(i==3))
b+=arrow(596,112,464,112,dash=True)+arrow(596,162,464,212,dash=True)
b+=text(520,370,"New worker replays the code against the history: finished steps return their recorded",15,italic=True)
b+=text(520,394,"results instead of running again. Code must be deterministic for this to work.",15,italic=True)
svg('05-durable-replay.svg',420,b)
