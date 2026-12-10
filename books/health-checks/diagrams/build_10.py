from _draw import *
W,G="#fff",GREY

# 1 architecture
b=text(520,32,"Temporal: the service keeps state, your workers run code",19,bold=True)
b+=f'<rect x="30" y="60" width="560" height="320" rx="12" fill="{G}" stroke="#222" stroke-width="2"/>'
b+=text(310,86,"Temporal Service (self-hosted or Cloud)",16,bold=True)
b+=box(60,105,240,60,"Frontend","API, auth, rate limits")
b+=box(320,105,240,60,"History","event histories, timers")
b+=box(320,195,240,60,"Matching","task queues")
b+=box(60,195,240,60,"Persistence","Cassandra / Postgres / MySQL",fill=W)
b+=box(60,285,500,60,"Visibility","list and search workflows",fill=W)
b+=box(680,70,330,70,"Your client","start, signal, query, update")
b+=arrow(680,105,594,135)
b+=box(680,200,330,80,"Your workers","poll task queue \"checks\"")
b+=text(845,296,"workflow code + activity code",14,italic=True)
b+=arrow(676,235,564,225)+text(620,215,"long-poll",13,italic=True)
b+=text(520,420,"The service never runs your code. Workers pull tasks, run them, and report results back.",15,italic=True)
svg('10-architecture.svg',450,b)

# 2 commands vs events
b=text(520,32,"Workflow code emits commands; the service records events",19,bold=True)
b+=text(250,70,"Workflow code (worker)",16,bold=True)+text(790,70,"History (service)",16,bold=True)
rows=[("schedule activity analyse","ActivityTaskScheduled"),("(waits)","ActivityTaskCompleted: HIGH"),
      ("start timer 2 h","TimerStarted"),("(waits)","WorkflowExecutionSignaled: outcome"),
      ("schedule activity release","ActivityTaskScheduled")]
for i,(c,e) in enumerate(rows):
    y=90+i*58
    b+=box(40,y,420,48,c,ts=15,fill=W if c.startswith("(") else G)
    b+=box(580,y,420,48,e,ts=15)
    if c.startswith("("): b+=arrow(576,y+24,464,y+24,dash=True)
    else: b+=arrow(460,y+24,576,y+24)
b+=text(520,410,"On replay the code emits the same commands; the service matches them to recorded events.",15,italic=True)
b+=text(520,436,"A different command at the same point = non-determinism error.",15,bold=True)
svg('10-commands-events.svg',460,b)

# 3 activity timeouts
b=text(520,32,"Four activity timeouts, measured from different points",19,bold=True)
b+=f'<line x1="60" y1="150" x2="1000" y2="150" stroke="#222" stroke-width="2" marker-end="url(#a)"/>'
for x,t in [(80,"scheduled"),(330,"worker picks up"),(640,"attempt fails, retry"),(900,"done")]:
    b+=f'<line x1="{x}" y1="140" x2="{x}" y2="160" stroke="#222" stroke-width="3"/>'+text(x,128,t,14,bold=True)
b+=bar(80,180,250,30,W)+text(205,201,"Schedule-To-Start",14,bold=True)
b+=bar(330,225,310,30,G)+text(485,246,"Start-To-Close (one attempt)",14,bold=True)
b+=bar(80,270,820,30,W)+text(490,291,"Schedule-To-Close (all attempts together)",14,bold=True)
for x in range(330,640,70): b+=f'<line x1="{x}" y1="315" x2="{x}" y2="335" stroke="#222" stroke-width="2"/>'
b+=text(485,355,"Heartbeat: max gap between heartbeats of a long attempt",14,bold=True)
b+=text(520,400,"Always set Start-To-Close. Retries stop at Schedule-To-Close, max attempts, or a non-retryable error.",15,italic=True)
svg('10-timeouts.svg',430,b)

# 4 continue as new
b=text(520,32,"Long-lived workflows: continue-as-new before history gets big",19,bold=True)
for i,(t,s) in enumerate([("Run 1","events 1..9,000"),("Run 2","starts from carried state"),("Run 3","current")]):
    x=40+i*330
    b+=box(x,80,290,80,"follow-ups-P-9f3a / "+t,s,fill=G if i==2 else W,ts=15)
    if i<2: b+=arrow(x+290,120,x+326,120)
    if i<2: b+=text(x+308,105,"CAN",12,italic=True)
b+=text(520,215,"Same workflow id, new run id, fresh history. State is passed as the new run's input.",15)
b+=text(520,245,"Hard limit: 51,200 events or 50 MB (warning at 10,240 / 10 MB). Plan well below it.",15,bold=True)
b+=text(520,275,"Also the natural moment to pick up new code (Topic 6).",15,italic=True)
svg('10-continue-as-new.svg',300,b)

# 5 versioning options
b=text(520,32,"Three ways to change code while workflows are running",19,bold=True)
opts=[("Patch in code","getVersion / patched: old runs take old branch","small changes; code keeps both paths until old runs finish",W),
      ("Worker Versioning: pinned","each run stays on the build it started on","long runs; old workers kept until drained",G),
      ("Worker Versioning: auto-upgrade","runs move to the new build","short or replay-safe changes; often with patches",W)]
for i,(t,a,c,f) in enumerate(opts):
    y=70+i*100
    b+=f'<rect x="40" y="{y}" width="960" height="84" rx="8" fill="{f}" stroke="#222" stroke-width="2"/>'
    b+=text(60,y+30,t,17,bold=True,anchor="start")+text(60,y+56,a,15,anchor="start")+text(60,y+76,"use for: "+c,14,italic=True,anchor="start",fill="#444")
b+=text(520,390,"Whatever you choose: replay recorded production histories against new code in CI.",15,bold=True)
svg('10-versioning.svg',420,b)

# 6 engines
b=text(520,32,"Choosing a workflow engine",19,bold=True)
hdr=["","workflow written as","long human waits","best fit"]
rows=[["Temporal","code (Java, Go, TS, Py...)","yes: timers, signals","complex per-entity flows"],
      ["Step Functions","JSON state machine","yes: up to 1 year","AWS-native orchestration"],
      ["Camunda","BPMN diagram","yes: user tasks","business-visible processes"],
      ["Airflow","Python DAG on a schedule","not its job","batch data pipelines"],
      ["Own process manager","aggregate + timers table","yes, if you build it","one or two simple flows"]]
ws=[200,280,230,270]
x0=30
def cell(x,y,w,v,f,bold):
    return f'<rect x="{x}" y="{y}" width="{w}" height="46" fill="{f}" stroke="#222" stroke-width="2"/>'+text(x+w/2,y+28,v,14,bold=bold)
x=x0
for v,w in zip(hdr,ws): b+=cell(x,60,w,v,G,True); x+=w
for i,r in enumerate(rows):
    x=x0
    for j,(v,w) in enumerate(zip(r,ws)): b+=cell(x,106+i*46,w,v,W,j==0); x+=w
b+=text(520,400,"Ask: how long do runs last, who must read the flow, where must data live, who will operate it?",15,italic=True)
svg('10-engines.svg',430,b)
