from _draw import *
W,G="#fff",GREY

# 1 cqrs
b=text(520,32,"One write model, many read models",19,bold=True)
b+=box(30,70,200,64,"Commands","release, review")+arrow(230,102,286,102)
b+=box(290,60,240,84,"Check aggregate","decide + append",fill=G)
b+=arrow(410,144,410,186)+box(290,190,240,70,"Event store","the truth",fill=G)
b+=arrow(530,225,586,225)+box(590,190,180,70,"Projectors","one per view")
views=[("user_results","latest per subject"),("clinician_queue","by priority, wait"),("audit_timeline","every fact per check")]
for i,(t,s) in enumerate(views):
    y=60+i*130
    b+=box(820,y,200,70,t,s,ts=16)+arrow(770,225,816,y+35)
b+=box(820,440,200,64,"Queries","read views only")+arrow(920,440,920,394)
b+=text(410,300,"Write side: small, strict,",15,italic=True)+text(410,322,"one rule at a time",15,italic=True)
b+=text(400,540,"Read side: one table per screen, shaped for its query, rebuilt at will.",15,italic=True)
svg('04-cqrs.svg',570,b)

# 2 checkpoint
b=text(520,32,"Where a projector crashes decides what repeats",19,bold=True)
b+=text(260,75,"Separate steps",18,bold=True)+text(780,75,"One transaction",18,bold=True)
b+=f'<line x1="520" y1="55" x2="520" y2="420" stroke="#222" stroke-width="1" stroke-dasharray="4 6"/>'
b+=box(60,100,400,56,"1. update view (event 1048)")
b+=arrow(260,156,260,186)
b+=box(60,190,400,56,"CRASH",fill="#333",ts=18).replace('fill="#111">CRASH','fill="#fff">CRASH')
b+=arrow(260,246,260,276,dash=True)+box(60,280,400,56,"2. save checkpoint = 1048",dash=True)
b+=text(260,380,"Restart from 1047: 1048 applied twice.",15,bold=True)
b+=text(260,404,"Fine only if the update is idempotent.",15,italic=True)
b+=f'<rect x="580" y="100" width="400" height="160" rx="10" fill="{G}" stroke="#222" stroke-width="2"/>'
b+=text(780,128,"BEGIN",15,bold=True)
b+=box(600,140,360,48,"update view (1048)",ts=16)+box(600,196,360,48,"checkpoint = 1048",ts=16)
b+=text(780,285,"COMMIT",15,bold=True)
b+=text(780,380,"Both or neither. No repeats.",15,bold=True)
b+=text(780,404,"Only when view and checkpoint share a DB.",15,italic=True)
svg('04-checkpoint.svg',440,b)

# 3 gap
b=text(520,32,"Positions are handed out in one order and committed in another",19,bold=True)
b+=f'<line x1="60" y1="250" x2="1000" y2="250" stroke="#222" stroke-width="2" marker-end="url(#a)"/>'+text(990,275,"time",14,italic=True,fill="#444")
b+=box(80,80,300,56,"Txn A gets 1047","slow: still open",fill=G)
b+=box(420,80,260,56,"Txn B gets 1048","commits fast")
b+=box(780,80,220,56,"Txn A commits","1047 now visible",fill=G)
b+=arrow(230,136,230,246)+arrow(550,136,550,246)+arrow(890,136,890,246)
b+=box(420,300,300,70,"Projector reads","sees 1046, 1048",dash=True)+arrow(570,250,570,296,dash=True)
b+=text(520,410,"It saves checkpoint 1048 and never looks back: 1047 is skipped for ever.",15,bold=True)
b+=text(520,436,"At Checkwell, 1047 was ReviewRequested. The check never reached the queue.",15,italic=True)
svg('04-gap.svg',460,b)

# 4 read your writes
b=text(520,32,"The user acted. Has the view caught up?",19,bold=True)
b+=f'<line x1="60" y1="140" x2="1000" y2="140" stroke="#222" stroke-width="2" marker-end="url(#a)"/>'
b+=box(60,70,230,50,"command OK, v7",ts=16)+box(330,70,260,50,"screen reads view",ts=16)+box(640,70,330,50,"projector applies v7",ts=16)
b+=text(460,165,"view still at v6: \"processing...\"",15,italic=True)
rows=[("Wait for version","command returns v7; read waits until view >= v7 (with timeout)"),
      ("Answer from the command","the command's response carries the result for this screen"),
      ("Inline projection","update this one view in the same transaction as the append"),
      ("Honest UI","show \"Updating...\" and refresh; never show an old final answer")]
for i,(t,s) in enumerate(rows):
    y=200+i*56
    b+=cells(40,y,[str(i+1)],44,44,[G],15)+text(100,y+29,t,16,bold=True,anchor="start")+text(410,y+29,s,15,anchor="start",fill="#444")
svg('04-read-your-writes.svg',440,b)

# 5 outbox
b=text(520,32,"Telling other systems: dual write vs outbox",19,bold=True)
b+=f'<line x1="520" y1="55" x2="520" y2="400" stroke="#222" stroke-width="1" stroke-dasharray="4 6"/>'
b+=text(260,75,"Dual write",18,bold=True)+text(780,75,"Store is the outbox",18,bold=True)
b+=box(60,100,180,60,"Service")+arrow(240,120,316,100)+arrow(240,140,316,180)
b+=box(320,70,170,56,"Database","commit OK")+box(320,160,170,56,"Broker","publish FAILS",dash=True)
b+=text(260,280,"Event stored, never published.",15,bold=True)
b+=text(260,306,"Or published, then the DB rolls back.",15,italic=True)
b+=box(570,100,180,60,"Service")+arrow(750,130,806,130)+box(810,100,190,60,"Event store","one commit",fill=G)
b+=arrow(905,160,905,206)+box(810,210,190,60,"Relay","reads, publishes")
b+=arrow(905,270,905,316)+box(810,320,190,60,"Broker / Notify","at least once")
b+=text(660,250,"one write only;",15,italic=True)+text(660,274,"the relay retries",15,italic=True)
b+=text(260,370,"Two systems, no shared",15,italic=True)+text(260,394,"transaction.",15,italic=True)
svg('04-outbox.svg',420,b)

# 6 rebuild
b=text(520,32,"Rebuilding a view without downtime",19,bold=True)
b+=box(30,80,260,70,"Event store","positions 1 .. now",fill=G)
b+=arrow(290,100,446,80)+arrow(290,130,446,180)
b+=box(450,50,300,64,"clinician_queue_v1","live, serving reads")
b+=box(450,150,300,64,"clinician_queue_v2","replaying from 1",dash=True)
b+=arrow(750,182,826,182)+box(830,150,180,64,"caught up?","lag under 1 s")
b+=arrow(920,214,920,276)+box(700,280,310,64,"switch reads to v2","then drop v1",fill=G)
b+=text(330,320,"Readers never see a half-built view.",15,italic=True)
b+=text(330,346,"The old one serves until the new one is ready.",15,italic=True)
svg('04-rebuild.svg',380,b)
