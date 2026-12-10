from _draw import *
W,G="#fff",GREY

# 1 api versions in the wild
b=text(520,32,"You cannot upgrade the phones",19,bold=True)
vers=[("app 4.2","38%",380),("app 4.1","41%",410),("app 4.0","15%",150),("app 3.x","6%",60)]
for i,(v,p,w) in enumerate(vers):
    y=70+i*56
    b+=text(130,y+30,v,16,bold=True,anchor="end")+bar(150,y+6,w,40,G if i<3 else W)+text(160+w,y+32,p,15,anchor="start")
b+=box(640,70,370,200,"","")
b+=text(825,100,"API rules",17,bold=True)
for i,l in enumerate(["add fields, never remove or rename","tolerant readers ignore unknowns","contract tests per live app version","sunset 3.x: forced-update screen","POST /checks needs Idempotency-Key"]):
    b+=text(825,132+i*28,l,14)
b+=text(520,330,"Every app version still installed is a client you must keep working, or retire on purpose.",15,italic=True)
svg('07-api-versions.svg',360,b)

# 2 test portfolio
b=text(520,32,"Tests shaped by risk, not by habit",19,bold=True)
layers=[("End-to-end, few","two users at once; HIGH path with timers",360,G),
        ("Workflow replay","production histories vs new code",480,W),
        ("Contract","each live app version; each integration event",600,W),
        ("Model evaluation","frozen test set, per subgroup",740,W),
        ("Domain: given / when / then, many","every rule of every aggregate; properties of evolve",900,G)]
for i,(t,s,w,f) in enumerate(layers):
    y=60+i*66
    x=520-w/2
    b+=box(x,y,w,56,t,s,fill=f,ts=15)
b+=text(520,420,"Model evaluation is a test suite too: it runs in CI and gates the release (Chapter 6).",15,italic=True)
svg('07-tests.svg',450,b)

# 3 pipeline with evidence
b=text(520,32,"A pipeline that ships code and evidence together",19,bold=True)
st=[("Build","unit + domain"),("Contracts","apps, events"),("Trace check","gaps fail"),("Security","SAST, SCA"),("Sign","image + SBOM")]
for i,(t,s) in enumerate(st):
    x=20+i*204
    b+=box(x,70,184,66,t,s,ts=16,fill=G if t=="Trace check" else W)
    if i<4: b+=arrow(x+184,103,x+200,103)
st2=[("Staging","e2e, replay, DAST"),("Approval","only strict-class"),("Canary","5%, SLO watch"),("Full","or auto rollback"),("Release record","stored, immutable")]
for i,(t,s) in enumerate(st2):
    x=836-i*204
    b+=box(x,200,184,66,t,s,ts=16,fill=G if t=="Release record" else W)
    if i<4: b+=arrow(x,233,x-16,233)
b+=arrow(928,136,928,196)
b+=text(520,320,"Nothing reaches users without passing every gate; every gate leaves a record.",15,italic=True)
svg('07-pipeline.svg',350,b)

# 4 SLOs from promises
b=text(520,32,"Measure the promises, not just the servers",19,bold=True)
hdr=["promise","indicator","objective","when broken"]
ws=[160,370,200,230]
def row(y,vals,fill,bold=False):
    s='';x=40
    for v,w in zip(vals,ws):
        s+=f'<rect x="{x}" y="{y}" width="{w}" height="48" fill="{fill}" stroke="#222" stroke-width="2"/>'+text(x+w/2,y+30,v,14,bold=bold)
        x+=w
    return s
b+=row(60,hdr,G,True)
rows=[["Timely","HIGH reviewed within 2 h","99% / 28 days","burn-rate page"],
      ["Timely","result visible within 60 s","99.5% / 28 days","burn-rate page"],
      ["Correct","released without review","exactly 0","page on any one"],
      ["Provable","checks with full audit chain","100% (daily job)","ticket + incident"],
      ["Private","PHI found in logs","exactly 0","page, purge, review"]]
for i,r in enumerate(rows): b+=row(108+i*48,r,W)
b+=text(520,385,"Some promises get error budgets. Safety invariants get none: one breach is an incident.",15,italic=True)
svg('07-slos.svg',410,b)

# 5 trust boundaries
b=text(520,32,"Where health data flows, and who may touch it",19,bold=True)
b+=f'<rect x="300" y="60" width="710" height="310" rx="12" fill="none" stroke="#222" stroke-width="2" stroke-dasharray="8 6"/>'
b+=text(655,84,"Checkwell cloud account",14,italic=True)
b+=box(30,150,200,70,"Phone app","token, TLS")+arrow(230,185,336,185)+text(283,174,"TLS",13,italic=True)
b+=box(340,150,190,70,"Check API","authn, authz")
b+=arrow(530,170,606,120)+box(610,95,200,60,"Check + Review","sees pseudonym",fill=G)
b+=arrow(530,200,606,250)+box(610,225,200,60,"Media (S3)","KMS key, 15 min URLs",fill=G)
b+=box(840,95,160,60,"Accounts","PII, own key")
b+=box(840,225,160,60,"Access log","who read what")
b+=arrow(810,125,836,125,dash=True)+arrow(810,255,836,255,dash=True)
b+=box(340,290,190,60,"Logs, traces","ids only, no PHI",dash=True)
b+=text(520,410,"Each context gets its own role and keys. Reads of health data are logged, not only writes.",15,italic=True)
svg('07-trust.svg',430,b)

# 6 expand / contract
b=text(520,32,"Change shape in steps that old and new code both survive",19,bold=True)
st=[("Expand","add new field/column/event v2; old code ignores it"),("Write both","new code writes old + new; readers still read old"),("Migrate readers","readers switch to new; backfill or upcast old data"),("Contract","stop writing old; remove only when nothing reads it")]
for i,(t,s) in enumerate(st):
    y=60+i*72
    b+=cells(40,y,[str(i+1)],56,60,[G],18)+box(96,y,900,60,t,s,ts=16)
b+=text(520,370,"Each step is its own deploy. Any step can be rolled back without the others.",15,italic=True)
b+=text(520,396,"Same rule for API fields, database columns, integration events and workflow code.",15,italic=True)
svg('07-expand-contract.svg',420,b)
