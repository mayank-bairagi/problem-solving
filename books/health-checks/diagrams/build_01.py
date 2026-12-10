from _draw import *
W,G="#fff",GREY

# 1 big picture
b=box(20,60,150,70,"Phone app","video + cough")
b+=arrow(170,95,226,95)+box(230,60,170,70,"Check API","auth, validate")
b+=arrow(400,95,456,95)+box(460,50,200,90,"Check service","the check's story",fill=G)
b+=arrow(560,140,560,186)+box(460,190,200,70,"Analysis","AI model v3")
b+=arrow(660,225,736,225)+box(740,190,260,70,"Clinician review","only for HIGH risk")
b+=arrow(660,95,736,95)+box(740,60,260,70,"Notify user","push + in-app result")
b+=box(230,190,170,70,"Capture store","raw media (S3)",dash=True)+arrow(456,225,404,225,dash=True)
b+=arrow(560,260,560,316)+box(300,320,520,70,"Event store","every fact about every check, in order",fill=G)
b+=arrow(420,390,250,446)+arrow(560,390,560,446)+arrow(700,390,870,446)
b+=box(110,450,280,64,"User's history","views")+box(420,450,280,64,"Clinician queue","views")+box(730,450,280,64,"Audit report","views")
b+=text(520,30,"One health check, end to end",19,bold=True)
b+=text(520,560,"Facts go down into one store. Every screen is a view built from those facts.",15,italic=True)
svg('01-big-picture.svg',590,b)

# 2 a row forgets
b=text(520,36,"A table row keeps only the latest answer",19,bold=True)
hdr=["check","risk","status","model"]
b+=text(40,100,"3 March, 09:01",15,anchor="start",bold=True)
b+=cells(250,70,hdr,170,48,[G]*4,16)+cells(250,118,["C-81","HIGH","in review","v3.1"],170,48,size=16)
b+=text(40,230,"3 March, 11:40",15,anchor="start",bold=True)
b+=cells(250,200,hdr,170,48,[G]*4,16)+cells(250,248,["C-81","MEDIUM","released","v3.1"],170,48,size=16)
b+=arrow(520,170,520,196)
b+=text(520,345,"Was MEDIUM the model's answer or a clinician's? Who changed it? What did the user see first?",15,italic=True)
b+=text(520,372,"The row cannot say. The UPDATE erased the first answer.",16,bold=True)
svg('01-row-forgets.svg',400,b)

# 3 facts vs views
ev=[("1","CheckStarted","user U-7, 09:00"),("2","CaptureUploaded","video, cough"),("3","AnalysisCompleted","HIGH, model v3.1"),
    ("4","ReviewAssigned","Dr Rao"),("5","ReviewCompleted","MEDIUM, reason noted"),("6","ResultReleased","MEDIUM, 11:40")]
b=text(220,36,"Facts (append only)",19,bold=True)+text(800,36,"Views (rebuilt from facts)",19,bold=True)
for i,(n,t,s) in enumerate(ev):
    y=60+i*68
    b+=cells(30,y,[n],50,58,[G],16)+box(80,y,330,58,t,s,ts=16)
b+=box(620,70,370,90,"User's screen","\"Medium risk. Book a GP visit.\"")
b+=box(620,200,370,90,"Clinician queue","C-81 done, 0 waiting")
b+=box(620,330,370,90,"Audit report","model HIGH, Dr Rao MEDIUM, why",fill=G)
for y in (115,245,375): b+=arrow(420,265,616,y)
b+=text(520,500,"Lose a view? Rebuild it from the facts. Lose a fact? It is gone for good.",15,italic=True)
svg('01-facts-vs-views.svg',530,b)

# 4 four promises
ps=[("Correct","the right result","to the right person","wrong user's result shown"),
    ("Provable","what, why, which model,","who reviewed","\"we can't say what we told her\""),
    ("Timely","result in under a minute,","reviews within hours","HIGH result waits all weekend"),
    ("Private","health data seen only","by those who must","cough audio in a debug log")]
b=text(520,36,"Four promises Checkwell makes on every check",19,bold=True)
for i,(t,a,c,bad) in enumerate(ps):
    x=30+i*250
    b+=f'<rect x="{x}" y="70" width="230" height="170" rx="8" fill="{G}" stroke="#222" stroke-width="2"/>'
    b+=text(x+115,110,t,20,bold=True)+text(x+115,150,a,14)+text(x+115,172,c,14)
    b+=text(x+115,280,"broken when:",14,italic=True,fill="#444")+text(x+115,304,bad,14,italic=True)
b+=text(520,360,"Most systems are judged on speed and uptime. Health software is judged on the first two.",15,italic=True)
svg('01-four-promises.svg',390,b)

# 5 intended purpose -> rigour
b=text(520,36,"What you claim decides how you must build",19,bold=True)
b+=box(30,80,440,90,"\"See your breathing trends\"","wellness: general well-being")
b+=box(570,80,440,90,"\"Flags possible respiratory illness\"","medical purpose: may be a device",fill=G)
b+=text(520,215,"If it is a medical device, its software safety class sets the rigour:",16,bold=True)
rows=[("A","no injury possible",180),("B","non-serious injury possible",400),("C","death or serious injury possible",620)]
for i,(c,d,w) in enumerate(rows):
    y=245+i*70
    b+=cells(30,y,[c],60,52,[G],20)+bar(110,y+6,w,40)+text(120+w,y+33,d,15,anchor="start")
b+=text(520,480,"Bar = documentation, design control and testing required (illustrative, after IEC 62304).",15,italic=True)
svg('01-intended-purpose.svg',510,b)
