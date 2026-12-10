from _draw import *
W,G="#fff",GREY

# 1 command flow
b=text(520,32,"Handling one command",19,bold=True)
steps=[("1. Load","events of C-81"),("2. Replay","into current state"),("3. Decide","rules: allowed?"),("4. Append","new events, v6+")]
for i,(t,s) in enumerate(steps):
    x=30+i*255
    b+=box(x,80,220,80,t,s,fill=G if i==2 else W)
    if i<3: b+=arrow(x+220,120,x+251,120)
b+=box(30,230,300,64,"Command","ReleaseResult")+arrow(180,230,140,164)
b+=box(710,230,300,64,"Rejected","\"review missing\"",dash=True)+arrow(620,160,800,226,dash=True)
b+=text(520,350,"Commands can be refused. Events cannot: they already happened.",15,italic=True)
svg('03-command-flow.svg',380,b)

# 2 replay (fold)
b=text(520,32,"Current state is a left fold over the events",19,bold=True)
ev=["CheckStarted","CaptureUploaded","AnalysisCompleted HIGH","ReviewRequested","ReviewOutcomeRecorded MEDIUM"]
st=["STARTED","CAPTURED","ANALYSED, risk HIGH","AWAITING_REVIEW","REVIEWED, MEDIUM"]
for i,(e,s) in enumerate(zip(ev,st)):
    y=65+i*66
    b+=cells(30,y,[str(i+1)],50,52,[G],16)+box(80,y,370,52,e,ts=16)
    b+=arrow(450,y+26,556,y+26)+box(560,y,450,52,"state: "+s,ts=16,fill=G if i==4 else W)
b+=text(520,420,"Same events, same code, same state. Every time.",15,italic=True)
svg('03-replay.svg',450,b)

# 3 optimistic concurrency
b=text(520,32,"Two writers, one stream: expected version",19,bold=True)
b+=box(380,60,280,60,"C-81 at version 5",fill=G)
b+=box(40,170,360,80,"Dr Rao signs review","loaded v5, appends at 6")
b+=box(640,170,360,80,"Overdue timer escalates","loaded v5, appends at 6")
b+=arrow(470,120,230,166)+arrow(570,120,810,166)
b+=arrow(220,250,220,316)+arrow(820,250,820,316)
b+=box(40,320,360,70,"Accepted","stream now at 6")
b+=box(640,320,360,70,"Rejected: conflict","expected 5, found 6",dash=True)
b+=arrow(820,390,820,436)+box(640,440,360,70,"Reload, decide again","already reviewed: do nothing")
b+=text(260,470,"no lock was held while",14,italic=True,fill="#444")+text(260,492,"anyone was deciding",14,italic=True,fill="#444")
svg('03-concurrency.svg',530,b)

# 4 event table
b=text(520,32,"An event store can be one Postgres table",19,bold=True)
hdr=["global","stream","ver","type","data","metadata"]
ws=[90,120,70,240,220,240]
def row(y,vals,fill):
    s='';x=30
    for v,w in zip(vals,ws):
        s+=f'<rect x="{x}" y="{y}" width="{w}" height="46" fill="{fill}" stroke="#222" stroke-width="2"/>'+text(x+w/2,y+29,v,14,bold=(fill==G))
        x+=w
    return s
b+=row(60,hdr,G)
rows=[["1041","C-81","4","ReviewRequested","{reason: HIGH}","{actor: system}"],
      ["1042","C-90","1","CheckStarted","{subject: P-2c}","{actor: P-2c}"],
      ["1047","C-81","5","ReviewOutcomeRecorded","{MEDIUM, note}","{actor: Dr Rao}"],
      ["1048","C-81","6","ResultReleased","{MEDIUM, wording v12}","{cause: 1047}"]]
for i,r in enumerate(rows): b+=row(106+i*46,r,W)
b+=text(520,340,"UNIQUE (stream, ver): two appends at the same version cannot both succeed.",15,bold=True)
b+=text(520,368,"global: one order across all streams, for readers (Chapter 4).",15,italic=True)
b+=text(520,394,"metadata: who, why, caused by what, which model. This is the audit.",15,italic=True)
svg('03-event-table.svg',420,b)

# 5 snapshot
b=text(520,32,"Snapshots: a shortcut, never the truth",19,bold=True)
b+=text(30,85,"Without:",16,bold=True,anchor="start")
b+=cells(130,60,[str(i) for i in range(1,13)],60,44,size=14)+text(870,88,"replay 12",15,anchor="start")
b+=text(30,175,"With:",16,bold=True,anchor="start")
b+=cells(130,150,[str(i) for i in range(1,13)],60,44,[G]*10+[W,W],size=14)
b+=box(130,215,600,50,"snapshot at v10: state + version + schema",fill=G,ts=15)
b+=text(870,178,"load snapshot,",15,anchor="start")+text(870,200,"replay 2",15,anchor="start")
b+=text(520,320,"Delete every snapshot and nothing is lost. A Checkwell check has ~8 events: no snapshot needed.",15,italic=True)
svg('03-snapshot.svg',350,b)

# 6 upcasting
b=text(520,32,"Changing events you can never edit",19,bold=True)
b+=box(30,70,300,90,"Stored (2025)","AnalysisCompleted v1")
b+=text(180,185,"{risk: \"HIGH\"}",15)
b+=box(380,70,280,90,"Upcaster","v1 to v2, in memory",fill=G)
b+=text(520,185,"adds model: \"unknown-pre-v3\"",15)
b+=box(710,70,300,90,"Code sees","AnalysisCompleted v2")
b+=text(860,185,"{risk, model}",15)
b+=arrow(330,115,376,115)+arrow(660,115,706,115)
opts=[("Add optional field","cheapest; old events lack it"),("Upcast on read","old stays on disk, code sees new"),("New event type","when the meaning changed"),("Copy-transform stream","last resort; audit the copy")]
for i,(t,s) in enumerate(opts):
    y=230+i*50
    b+=cells(30,y,[str(i+1)],44,40,[G],15)+text(90,y+27,t,16,bold=True,anchor="start")+text(400,y+27,s,15,anchor="start",fill="#444")
svg('03-upcast.svg',450,b)
