from _draw import *
W,G="#fff",GREY

def table(y0,hdr,rows,ws,x0=30,h=46,size=14):
    s='';x=x0
    for v,w in zip(hdr,ws):
        s+=f'<rect x="{x}" y="{y0}" width="{w}" height="{h}" fill="{G}" stroke="#222" stroke-width="2"/>'+text(x+w/2,y0+h/2+5,v,size,bold=True)
        x+=w
    for i,r in enumerate(rows):
        x=x0;y=y0+h*(i+1)
        for j,(v,w) in enumerate(zip(r,ws)):
            s+=f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="#fff" stroke="#222" stroke-width="2"/>'+text(x+w/2,y+h/2+5,v,size,bold=(j==0))
            x+=w
    return s

# 1 stores
b=text(520,32,"Four places to keep events",19,bold=True)
hdr=["","append with expected version","read one entity","subscriptions"]
rows=[["Postgres table","unique (stream, version)","index scan","build it yourself"],
      ["KurrentDB","built in (expected revision)","read stream","catch-up + persistent"],
      ["Akka Persistence","sequence nr + single writer","journal by id","Akka Projections"],
      ["Kafka alone","not per key","scan a partition","consumer groups"]]
b+=table(60,hdr,rows,[200,300,220,260])
b+=text(520,330,"Kafka is a fine way to move events. On its own it is a poor place to decide them.",15,italic=True)
svg('09-stores.svg',360,b)

# 2 single writer with sharding
b=text(520,32,"Single writer per entity, with the journal as the safety net",19,bold=True)
b+=box(30,70,220,64,"Command for C-81","from any node")+arrow(250,102,326,102)
b+=box(330,70,260,64,"Shard region","hash(C-81) -> shard 17",fill=G)
b+=arrow(460,134,300,196)+arrow(460,134,620,196,dash=True)
b+=box(160,200,280,70,"Node A: actor C-81","the one live owner")
b+=box(480,200,300,70,"Node B: stale C-81?","network split, slow failover",dash=True)
b+=arrow(300,270,420,336)+arrow(630,270,540,336,dash=True)
b+=box(330,340,360,64,"Journal","unique (persistence id, seq nr)",fill=G)
b+=text(520,450,"Sharding makes two owners rare. The unique sequence number makes them harmless.",15,italic=True)
svg('09-single-writer.svg',480,b)

# 3 golden files
b=text(520,32,"Every event version ever written stays readable",19,bold=True)
vs=[("v1 (2025)","{risk}"),("v2 (2026)","{risk, model}"),("v3 (2026)","{level, scale, model}")]
for i,(t,s) in enumerate(vs):
    y=70+i*80
    b+=box(30,y,260,64,"AnalysisCompleted "+t.split()[0],s,ts=15)
    b+=arrow(290,y+32,386,y+32)
    b+=box(390,y,220,64,"upcaster" if i<2 else "(current)","to v3" if i<2 else "no change",fill=G if i<2 else W,ts=15)
    b+=arrow(610,y+32,706,y+32)
    b+=box(710,y,300,64,"domain sees v3",ts=15)
b+=text(520,340,"CI keeps one stored sample (golden file) of each version and checks it still loads.",15,italic=True)
b+=text(520,366,"Delete a golden file only when no event of that version exists in any environment.",15,italic=True)
svg('09-golden.svg',390,b)

# 4 closing the books
b=text(520,32,"Long-lived entity? Close the books and start a new stream",19,bold=True)
b+=text(40,95,"One stream:",16,bold=True,anchor="start")
b+=bar(170,70,830,40,G)+text(585,96,"workload-DrRao: 40,000 events since 2025",15,bold=True)
b+=text(40,185,"Per period:",16,bold=True,anchor="start")
for i,(t,s) in enumerate([("2026-10","closed: summary"),("2026-11","closed: summary"),("2026-12","open, ~600 events")]):
    x=170+i*285
    b+=box(x,155,265,64,"workload-DrRao-"+t,s,fill=W if i<2 else G,ts=14)
    if i<2: b+=arrow(x+265,187,x+283,187)
b+=text(520,270,"The closing event carries what the next period needs (open reviews, totals).",15,italic=True)
b+=text(520,296,"Replays stay short; old streams can be archived; the domain gains a real \"month end\".",15,italic=True)
svg('09-close-books.svg',320,b)

# 5 parallel projections
b=text(520,32,"Scaling a projection without losing per-check order",19,bold=True)
b+=box(30,140,220,70,"Event store","all streams",fill=G)
for i in range(4):
    y=60+i*70
    b+=arrow(250,175,346,y+28)
    b+=box(350,y,300,56,f"worker {i}",f"streams where hash % 4 = {i}",ts=15)
    b+=arrow(650,y+28,746,175)
b+=box(750,140,260,70,"clinician_queue","rows keep last version",fill=G)
b+=text(520,370,"Same check, same worker: order holds. Different checks: parallel.",15,bold=True)
b+=text(520,396,"Each worker has its own checkpoint. Changing worker count means a planned rebalance.",15,italic=True)
svg('09-parallel.svg',420,b)

# 6 crypto shredding
b=text(520,32,"Crypto-shredding: erase by destroying a key",19,bold=True)
b+=box(30,70,300,80,"Event (kept for ever)","notes: ENC_k7(\"lives alone...\")")
b+=box(30,200,300,80,"Event (kept for ever)","subject: P-9f3a (pseudonym)")
b+=box(420,70,260,80,"Key store","k7 for subject P-9f3a",fill=G)
b+=arrow(330,110,416,110,dash=True)+text(373,98,"needs",13,italic=True)
b+=box(760,70,250,80,"Erasure request","delete k7 + P-9f3a link")
b+=arrow(760,110,684,110)
b+=box(420,200,260,80,"After deletion","ENC_k7(...) = unreadable",dash=True)
b+=text(520,340,"Health measurements stay as anonymous facts; personal fields become noise.",15,italic=True)
b+=text(520,366,"Backups need the same key policy, or the shredded data comes back.",15,bold=True)
svg('09-crypto-shred.svg',390,b)
