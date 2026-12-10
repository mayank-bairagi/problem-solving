from _draw import *
W,G="#fff",GREY

def region(x,y,w,h,label):
    return (f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="14" fill="none" stroke="#222" stroke-width="2" stroke-dasharray="8 6"/>'
            + text(x+16,y+24,label,15,bold=True,anchor="start"))

# 1 context map
b=text(520,32,"One paid check, five bounded contexts",19,bold=True)
b+=box(30,80,180,70,"Wallet","credits, ledger",fill=G)
b+=box(300,80,180,70,"Check","the scan itself",fill=G)
b+=box(570,80,180,70,"Analysis","AI model")
b+=box(840,80,170,70,"Review","clinician")
b+=box(300,260,180,70,"Notification","push, email")
b+=box(30,260,180,70,"Payments ACL","translates Stripe")
b+=box(30,400,180,56,"Stripe","external",dash=True)
b+=arrow(120,400,120,334)
b+=arrow(120,260,120,154)+text(130,215,"CreditsPurchased",13,italic=True,anchor="start")
b+=arrow(296,106,214,106)+text(255,96,"Reserve",13,italic=True)
b+=arrow(214,128,296,128)+text(255,146,"Reserved",13,italic=True)
b+=arrow(480,115,566,115)+text(523,105,"media",13,italic=True)
b+=arrow(750,115,836,115)+text(793,105,"HIGH",13,italic=True)
b+=arrow(390,150,390,256)+text(400,215,"ResultReleased",13,italic=True,anchor="start")
b+=text(760,280,"Same word, different meaning:",15,bold=True)
b+=text(760,306,"\"balance\" in Wallet = credits left",15,italic=True)
b+=text(760,330,"\"result\" in Check = what the user is told",15,italic=True)
b+=text(760,354,"\"result\" in Analysis = raw model output",15,italic=True)
b+=text(640,440,"Each context: own model, own words, own database. Talk across borders by events or APIs.",15,italic=True)
svg('11-context-map.svg',470,b)

# 2 aggregate
b=text(520,32,"The Wallet aggregate: one boundary, one rule, one transaction",19,bold=True)
b+=f'<rect x="40" y="60" width="560" height="330" rx="14" fill="{G}" stroke="#222" stroke-width="2" stroke-dasharray="8 6"/>'
b+=text(60,86,"Aggregate boundary",15,bold=True,anchor="start")
b+=box(200,100,240,70,"Wallet W-7","root entity, has identity")
b+=box(70,230,220,70,"Credits(9)","value object: no id",fill=W)
b+=box(330,230,240,70,"Reservation R-1","entity inside, C-112",fill=W)
b+=arrow(280,170,190,226)+arrow(360,170,440,226)
b+=text(320,350,"Invariant: available = credits - reserved >= 0",15,bold=True)
b+=box(720,100,280,70,"Check C-112","another aggregate")
b+=arrow(574,265,716,150,dash=True)+text(612,176,"by id only",13,italic=True,anchor="start")
b+=text(860,240,"Rules of thumb",16,bold=True)
for i,t in enumerate(["Only the root is reachable from outside","Small: only what the rule needs","Change one aggregate per transaction","Other aggregates: eventually consistent"]):
    b+=text(860,272+i*26,t,14)
svg('11-aggregate.svg',410,b)

# 3 decide / evolve
b=text(520,32,"Hello, event sourcing: decide, then evolve",19,bold=True)
b+=box(30,70,210,64,"Command","ReserveCredit(C-112)")
b+=arrow(240,102,296,102)
b+=box(300,62,240,80,"decide(state, cmd)","rules only, no I/O",fill=G)
b+=arrow(540,102,596,102)
b+=box(600,70,200,64,"Events","CreditReserved")
b+=arrow(800,102,856,102)
b+=box(860,70,150,64,"append","to stream W-7",fill=G)
b+=text(520,190,"Current state = fold(evolve, empty, all events of W-7)",17,bold=True)
ev=["Purchased 10","Reserved C-110","Captured C-110","Reserved C-112"]
st=["10 / 0","10 / 1","9 / 0","9 / 1"]
for i,(e,s) in enumerate(zip(ev,st)):
    x=40+i*245
    b+=box(x,220,215,56,e,ts=16)
    b+=arrow(x+107,276,x+107,306)
    b+=box(x+37,310,140,50,s,fill=G,ts=17)
    if i<3: b+=arrow(x+177,335,x+282,335)
b+=text(520,400,"Second row: credits / reserved after each event. Nothing is overwritten; state is derived.",15,italic=True)
svg('11-decide-evolve.svg',420,b)

# 4 concurrency
b=text(520,32,"Two taps, one credit: optimistic concurrency",19,bold=True)
b+=box(30,70,220,60,"Phone A: Reserve","reads W-7 at v41")
b+=box(30,170,220,60,"Phone B: Reserve","reads W-7 at v41")
b+=arrow(250,100,396,100)+arrow(250,200,396,200)
b+=box(400,70,300,60,"append expect v41","OK: now v42",fill=G)
b+=box(400,170,300,60,"append expect v41","FAIL: stream is v42",dash=True)
b+=arrow(550,230,550,276)
b+=box(400,280,300,60,"reload v42, decide again","available 0: rejected")
b+=text(870,110,"UNIQUE(stream_id, version)",15,bold=True)
b+=text(870,136,"makes the second insert fail",14,italic=True)
b+=text(870,220,"No locks held while",14,italic=True)
b+=text(870,244,"the user is thinking",14,italic=True)
b+=text(520,385,"The rule runs on fresh state every time. A stale read can cost a retry, never an overdraft.",15,italic=True)
svg('11-concurrency.svg',405,b)

# 5 projection
b=text(520,32,"A projection: a loop with a bookmark, writing a table",19,bold=True)
b+=text(150,72,"Event log (all wallets)",15,bold=True)
b+=cells(30,85,["40","41","42","43","44"],48,50,[G,G,G,W,W],16)
b+=text(150,160,"bookmark = 42",15,italic=True)
b+=arrow(270,110,346,110)
b+=f'<rect x="350" y="60" width="330" height="170" rx="10" fill="{G}" stroke="#222" stroke-width="2"/>'
b+=text(515,88,"BEGIN",15,bold=True)
b+=box(370,100,290,46,"apply event 43 to row W-7",ts=15)
b+=box(370,154,290,46,"bookmark = 43",ts=15)
b+=text(515,222,"COMMIT",15,bold=True)
b+=arrow(680,145,746,145)
b+=box(750,80,260,130,"","",fill=W)
b+=text(880,106,"wallet_balance",16,bold=True)
b+=text(880,134,"W-7 | 9 | 1 | v43",15)
b+=text(880,160,"W-8 | 4 | 0 | v17",15)
b+=text(880,190,"read by the app",13,italic=True,fill="#444")
b+=text(520,280,"Crash before COMMIT: nothing happened, redo 43. After: bookmark says 43, skip.",15,bold=True)
b+=text(520,306,"Different stores? Make the write idempotent: UPDATE ... WHERE version &lt; 43.",15,italic=True)
b+=text(520,332,"Bug in the view? Delete it, set bookmark = 0, replay. Events are the truth; views are disposable.",15,italic=True)
svg('11-projection.svg',350,b)

# 6 read your writes
b=text(520,32,"Asha taps Check. The view is 40 ms behind. What does she see?",19,bold=True)
b+=f'<line x1="40" y1="130" x2="1000" y2="130" stroke="#222" stroke-width="2" marker-end="url(#a)"/>'
b+=box(40,64,260,48,"command OK, W-7 v43",ts=15)+box(340,64,250,48,"app reads view: v42",ts=15)+box(640,64,320,48,"projector applies v43",ts=15)
rows=[("Answer from the command","response carries the new balance: no read needed"),
      ("Wait for version","read blocks until view >= v43 (with a timeout)"),
      ("Push when ready","websocket / push says v43; app re-reads the view"),
      ("Never","read the view to decide if a credit is available")]
for i,(t,s) in enumerate(rows):
    y=165+i*54
    b+=cells(40,y,[str(i+1) if i<3 else "X"],44,44,[G],15)+text(100,y+29,t,16,bold=True,anchor="start")+text(400,y+29,s,15,anchor="start",fill="#444")
svg('11-read-your-writes.svg',390,b)

# 7 outbox + idempotency
b=text(520,32,"At-least-once delivery + idempotent handlers = exactly-once effect",19,bold=True)
b+=box(30,80,170,64,"Phone","key: scan-uuid")
b+=arrow(200,112,256,112)+text(228,100,"retry",13,italic=True)
b+=box(260,72,200,80,"Wallet service","seen scan-uuid?",fill=G)
b+=arrow(460,112,516,112)
b+=box(520,72,190,80,"Event store","is the outbox",fill=G)
b+=arrow(615,152,615,206)
b+=box(520,210,190,64,"Relay","publishes, retries")
b+=arrow(710,242,766,242)
b+=box(770,210,240,64,"Kafka topic","key = walletId")
b+=arrow(890,274,890,316)
b+=box(770,320,240,70,"Consumer","skip if (stream, ver) seen")
b+=text(160,230,"Three places to dedupe:",16,bold=True)
b+=text(160,258,"1. request: idempotency key",15)
b+=text(160,282,"2. stream: expected version",15)
b+=text(160,306,"3. consumer: (stream, version)",15)
b+=text(520,430,"Never write the DB and the broker separately: one commit, then relay.",15,italic=True)
svg('11-outbox.svg',450,b)

# 8 saga
b=text(520,32,"The paid-check saga: reserve, analyse, then capture or release",19,bold=True)
b+=box(30,70,180,60,"Reserve 1","Wallet",fill=G)
b+=arrow(210,100,266,100)
b+=box(270,70,190,60,"Analyse","timeout 10 min")
b+=arrow(460,100,516,100)+text(488,90,"ok",13,italic=True)
b+=box(520,70,200,60,"Capture 1","PIVOT: money taken",fill="#333")
b=b.replace('fill="#111">Capture 1','fill="#fff">Capture 1').replace('fill="#444">PIVOT: money taken','fill="#fff">PIVOT: money taken')
b+=arrow(720,100,776,100)
b+=box(780,70,230,60,"Release result","retry until done")
b+=arrow(365,130,365,206,dash=True)+text(375,175,"fail / timeout",13,italic=True,anchor="start")
b+=box(270,210,190,60,"Release 1","compensation",dash=True)
b+=f'<rect x="30" y="310" width="980" height="120" rx="10" fill="{G}" stroke="#222" stroke-width="2"/>'
b+=text(520,338,"Orchestrator (one workflow per check, e.g. Temporal)",16,bold=True)
b+=text(520,366,"owns: current step, the 10-minute timer, retries, which compensation to run",15)
b+=text(520,392,"does not own: the rule. Wallet still refuses a capture without a reservation.",15,italic=True)
b+=text(520,418,"Before the pivot: undo. After the pivot: only forward (retry until it succeeds).",15,bold=True)
b+=text(760,240,"Reserve-then-capture: the user never",14,italic=True)
b+=text(760,262,"sees a charge and refund pair",14,italic=True)
svg('11-saga.svg',450,b)

# 9 versioning + snapshots
b=text(520,32,"Long streams and old events: snapshots and upcasters",19,bold=True)
b+=f'<line x1="520" y1="55" x2="520" y2="290" stroke="#222" stroke-width="1" stroke-dasharray="4 6"/>'
b+=text(270,75,"Snapshot: load faster",17,bold=True)+text(780,75,"Upcaster: read old shapes",17,bold=True)
b+=box(40,100,200,60,"snapshot @1000","9 / 0",fill=G)
b+=arrow(240,130,276,130)
b+=cells(280,105,["1001","...","1012"],70,50,None,15)
b+=text(270,200,"load = snapshot + 12 events,",15,italic=True)
b+=text(270,224,"not 1012 events",15,italic=True)
b+=text(270,270,"A cache. Delete it and you lose",14)
b+=text(270,292,"nothing but speed.",14)
b+=box(560,100,200,64,"stored v1","CreditReserved{check}")
b+=arrow(760,132,806,132)
b+=box(810,100,200,64,"upcast v1 to v2","+ reason = \"check\"",fill=G)
b+=arrow(910,164,910,206)
b+=box(810,210,200,56,"code sees v2 only",ts=16)
b+=text(660,240,"History is never",14,italic=True)+text(660,262,"rewritten",14,italic=True)
b+=text(520,320,"Golden files: one stored JSON per event version, replayed in CI on every build.",15,italic=True)
svg('11-versioning.svg',340,b)

# 10 scale
b=text(520,32,"50 M wallets, 2 M checks a day: partition by wallet",19,bold=True)
b+=text(150,80,"2 M / day",18,bold=True)+text(150,106,"= 23 per second average",15)
b+=text(150,132,"x10 peak = about 230/s",15)+text(150,158,"x4 events per check",15)
b+=text(150,184,"= about 1,000 events/s",15,bold=True)
b+=box(330,70,200,60,"Wallet service","one writer per W")
for i in range(4):
    y=64+i*58
    b+=arrow(530,88+i*8,596,y+22)
    b+=box(600,y,140,44,f"partition {i}",ts=15,fill=G)
    b+=arrow(740,y+22,786,y+22)
    b+=box(790,y,200,44,f"projector {i}",ts=15)
b+=text(520,330,"Order matters per wallet, not globally: key = walletId keeps each wallet's events in order.",15,bold=True)
b+=text(520,356,"Watch: projection lag (seconds behind), not CPU. Alert when lag > SLO.",15,italic=True)
b+=text(520,382,"Rebuild: new projector writes wallet_balance_v2 from position 0; switch reads when caught up.",15,italic=True)
svg('11-scale.svg',400,b)

# 11 crypto-shredding
b=text(520,32,"Immutable events, erasable people: crypto-shredding",19,bold=True)
b+=box(30,80,300,90,"","",fill=W)
b+=text(180,108,"event CheckCompleted",16,bold=True)
b+=text(180,134,"subject: S-91 (pseudonym)",14)
b+=text(180,158,"payload: AES(key_S-91, ...)",14)
b+=arrow(330,125,436,125)+text(383,113,"needs",13,italic=True)
b+=box(440,90,220,70,"Key store","key_S-91",fill=G)
b+=arrow(660,125,766,125)+text(713,113,"erase",13,italic=True)
b+=box(770,90,240,70,"key_S-91 deleted","payload unreadable",dash=True)
b+=text(520,220,"Keep out of events: name, email, raw video. Keep in: ids, amounts, risk level.",15,bold=True)
b+=text(520,246,"Copies in backups, Kafka and the lake become unreadable too: no rewrite of history.",15,italic=True)
b+=text(520,272,"Check retention first: medical records may have to be kept for years.",15,italic=True)
svg('11-crypto-shred.svg',290,b)

# 12 strangler
b=text(520,32,"V1 to V2 without a big bang: strangle, run in parallel, reconcile",19,bold=True)
b+=box(30,90,170,64,"Mobile app","old + new versions")
b+=arrow(200,122,276,122)
b+=box(280,90,170,64,"Router","by feature flag",fill=G)
b+=arrow(450,110,566,80)+arrow(450,134,566,184)
b+=box(570,50,220,64,"V1 wallet","balance column")
b+=box(570,160,220,64,"V2 wallet","event sourced",fill=G)
b+=arrow(790,82,856,130)+arrow(790,192,856,150)
b+=box(860,105,150,70,"Reconcile","nightly diff")
b+=text(520,280,"1. Shadow: V2 gets copies, V1 still answers. 2. Diff every night until zero.",15,bold=True)
b+=text(520,306,"3. Flip one cohort at a time. 4. Remove V1 when nobody reads it.",15,bold=True)
b+=text(520,336,"Each step is reversible; the ADR records why, what we gave up, and when to revisit.",15,italic=True)
svg('11-strangler.svg',355,b)
