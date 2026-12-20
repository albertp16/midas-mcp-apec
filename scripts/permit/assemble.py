"""Assemble the permit model: ST-04 2F beams, ST-02 ground columns (size+web), ST-04 upper/planted
columns (size+web), roof framing from the roof reference image. -> model_v5_pre.json (mm)"""
import json, math, statistics as st
Z2F, ZRF, ZSC = 3450, 5450, 2700
G=json.load(open("st04_graph.json"))
nodes=[]; reg={}; mem=[]
def nid(x,y,z):
    k=(round(x),round(y),round(z))
    if k not in reg: nodes.append([float(k[0]),float(k[1]),float(k[2])]); reg[k]=len(nodes)
    return reg[k]
# ---- 2F beams (ST-04) ----
for b in G["H"]:
    mem.append({"sect":b["sect"],"role":"BEAM","na":nid(b["a"],b["c"],Z2F),"nb":nid(b["b"],b["c"],Z2F),"src":"ST-04"})
for b in G["V"]:
    mem.append({"sect":b["sect"],"role":"BEAM","na":nid(b["c"],b["a"],Z2F),"nb":nid(b["c"],b["b"],Z2F),"src":"ST-04"})
f2=[(k[0],k[1]) for k in reg if k[2]==Z2F]
segs2f=[]
for b in G["H"]: segs2f.append(((b["a"],b["c"]),(b["b"],b["c"])))
for b in G["V"]: segs2f.append(((b["c"],b["a"]),(b["c"],b["b"])))
def snap2f(x,y,tol=400):
    p=min(f2,key=lambda q:math.hypot(q[0]-x,q[1]-y)); d=math.hypot(p[0]-x,p[1]-y)
    if d<=250: return p, round(d)
    best=None
    for (ax,ay),(bx,by) in segs2f:
        dx,dy=bx-ax,by-ay; L2=dx*dx+dy*dy
        if L2==0: continue
        t=max(0,min(1,((x-ax)*dx+(y-ay)*dy)/L2)); qx,qy=ax+t*dx,ay+t*dy; dd=math.hypot(qx-x,qy-y)
        if best is None or dd<best[0]: best=(dd,(round(qx),round(qy)))
    if best and best[0]<=450: return best[1], round(best[0])
    return (p if d<=600 else (round(x),round(y))), round(d)
# ---- ground columns (ST-02): mark, x, y, section, web ----
GC=[("B1",1875,25680,"W21X93","X"),("C1",6105,25680,"W21X93","X"),("E1",9163,25680,"W21X93","X"),("J1",15837,25680,"W21X93","X"),
    ("A2",274,22545,"W21X93","X"),("J3",16006,21023,"W21X55","Y"),("F3",9862,20989,"W14X43","Y"),("C3",6105,20825,"W21X55","Y"),
    ("A4",105,18385,"W21X55","Y"),("E5",9061,17765,"W21X93","X"),("J5",15837,17765,"W21X93","X"),("A6",105,16332,"W14X43","Y"),
    ("C6",6105,16227,"W21X55","Y"),("J6",15956,15915,"W21X101","Y"),("A7",105,12379,"W21X93","Y"),("C7",6156,12379,"W21X122","Y"),
    ("C8",6127,8460,"BU635X250","Y"),("J8",15956,8367,"W21X101","Y"),("A9",122,6652,"BU635X250","Y"),("B10",2146,4840,"W14X43","Y"),
    ("J10",16006,4793,"W21X55","Y"),("B12",2154,267,"W21X55","Y"),("D12",7346,119,"W24X103","X"),("F12",10666,115,"W24X103","X"),
    ("J12",15803,115,"W24X103","X")]
CAN=json.load(open("canopy.json")); ZC=CAN["z"]
splits=[tuple(s) for s in CAN["colsplits"]]
pos={}; log=[]; nsplit=0
for mk,x,y,s,w in GC:
    (px,py),d=snap2f(x,y); pos[mk]=(px,py); log.append(f"{mk}:{d}")
    if any(abs(px-sx)<60 and abs(py-sy)<60 for sx,sy in splits):   # canopy beam frames in at 2.70 m
        nsplit+=1
        mem.append({"sect":s,"role":"COL","na":nid(px,py,0),"nb":nid(px,py,ZC),"web":w,"mark":mk,"src":"ST-02"})
        mem.append({"sect":s,"role":"COL","na":nid(px,py,ZC),"nb":nid(px,py,Z2F),"web":w,"mark":mk,"src":"ST-02"})
    else:
        mem.append({"sect":s,"role":"COL","na":nid(px,py,0),"nb":nid(px,py,Z2F),"web":w,"mark":mk,"src":"ST-02"})
print("ground col snap distances (mm):"," ".join(log))
# ---- SC-1 stiffener posts (SHS) 0 -> 2.70, free top ----
for x,y in []:   # SC-1 stair posts removed per client
    mem.append({"sect":"SHS100X100X5","role":"COL","na":nid(x,y,0),"nb":nid(x,y,ZSC),"web":"X","mark":"SC-1","src":"ST-02"})
# ---- upper columns 2F -> roof (ST-04 tags/symbols) ----
UC=[("E1","W21X93","X"),("J1","W21X93","X"),("C3","W21X55","Y"),("J3","W21X55","Y"),("E5","W21X55","Y"),("J5","W21X93","X"),
    ("A6","W14X43","Y"),("C6","W21X55","Y"),("A7","W21X55","Y"),("C7","W21X122","Y"),("C8","BU635X250","Y"),("A9","BU635X250","Y")]
for mk,s,w in UC: pos["U"+mk]=pos[mk]
PL=[("H6",14340,16131,"X"),("H8",14498,8364,"Y"),("C10",5934,4877,"X"),("Hb",14502,4388,"Y")]
log=[]
for mk,x,y,w in PL:
    (px,py),d=snap2f(x,y,260); pos["U"+mk]=(px,py); log.append(f"{mk}:{d}")
print("planted col snap distances (mm):"," ".join(log))
for mk,s,w in UC+[(m,"W21X55",w) for m,_,_,w in PL]:
    px,py=pos["U"+mk]
    mem.append({"sect":s,"role":"COL","na":nid(px,py,Z2F),"nb":nid(px,py,ZRF),"web":w,"mark":mk+"-up","src":"ST-04"})
# ---- roof framing (roof reference image), on the upper-column lines ----
P=lambda k:pos["U"+k]
xA=st.median([P(k)[0] for k in ("A6","A7","A9")]); xC=st.median([P(k)[0] for k in ("C3","C6","C7","C8","C10")])
xE=st.median([P(k)[0] for k in ("E1","E5")]); xJ=st.median([P(k)[0] for k in ("J1","J3","J5")])
xH=st.median([P(k)[0] for k in ("H8","Hb")]); xH6=P("H6")[0]; xX3=3116
y1=st.median([P(k)[1] for k in ("E1","J1")]); y3=st.median([P(k)[1] for k in ("C3","J3")]); y5=st.median([P(k)[1] for k in ("E5","J5")])
y6A=P("A6")[1]; y6C=st.median([P(k)[1] for k in ("C6","H6")]); y7=st.median([P(k)[1] for k in ("A7","C7")])
y8=st.median([P(k)[1] for k in ("C8","H8")]); y9=P("A9")[1]; y10=P("C10")[1]; yb=P("Hb")[1]
CH=[xC+k*(xH-xC)/4 for k in (1,2,3)]; EJ=[xE+k*(xJ-xE)/3 for k in (1,2)]
print(f"roof lines x: A {xA} X3 {xX3} C {xC} E {xE} H6 {xH6} H {xH} J {xJ}; CH {[round(v) for v in CH]} EJ {[round(v) for v in EJ]}")
print(f"roof lines y: 1 {y1} 3 {y3} 5 {y5} 6A {y6A} 6C {y6C} 7 {y7} 8 {y8} 9 {y9} 10 {y10} b {yb}")
R=[]
def rb(p,q,s): R.append((p,q,s))
for yy in (y1,y3,y5): rb((xE,yy),(xJ,yy),"W8X40")
rb((xE,y1),(xE,y3),"W8X40"); rb((xE,y3),(xE,y5),"W8X40"); rb((xE,y5),(xE,y6C),"W8X40")
for xx in [xJ]+EJ: rb((xx,y1),(xx,y3),"W6X20"); rb((xx,y3),(xx,y5),"W6X20")
rb((xC,y3),(xE,y3),"W8X40"); rb((xC,y5),(xE,y5),"W6X20")
rb((xC,y3),(xC,y5),"W6X20"); rb((xC,y5),(xC,y6C),"W6X20")
rb((xE,y3),(xH6,y6C),"W12X30")                       # diagonal
rb((xH,y5),(xH,y6C),"W8X40"); rb((xC,y6C),(xH,y6C),"W12X30")
rb((xA,y5),(xC,y5),"W6X20"); rb((xA,y6A),(xC,y6A),"W6X20")
rb((xA,y5),(xA,y6A),"W6X20"); rb((xA,y6A),(xA,y7),"W6X20"); rb((xA,y7),(xA,y8),"W8X40"); rb((xA,y8),(xA,y10),"W8X40")
for a,b in ((y5,y6A),(y6A,y7),(y7,y8),(y8,y9),(y9,y10)): rb((xX3,a),(xX3,b),"W6X20")
rb((xA,y7),(xC,y7),"W8X40"); rb((xA,y8),(xC,y8),"W8X40"); rb((xA,y9),(xC,y9),"W6X20"); rb((xA,y10),(xC,y10),"W12X30")
rb((xC,y6C),(xC,y7),"W6X20"); rb((xC,y7),(xC,y8),"BU675x200"); rb((xC,y8),(xC,y10),"BU675x200"); rb((xC,y10),(xC,yb),"W12X30")
rb((xC,y7),(xH,y7),"W12X30"); rb((xC,y8),(xH,y8),"W12X30"); rb((xC,yb),(xH,yb),"W12X30")
rb((xH,y6C),(xH,y7),"W12X30"); rb((xH,y7),(xH,y8),"W12X30"); rb((xH,y8),(xH,yb),"W12X30")
for xx in CH: rb((xx,y6C),(xx,yb),"W6X20")
for (p,q,s) in R:
    mem.append({"sect":s,"role":"BEAM","na":nid(p[0],p[1],ZRF),"nb":nid(q[0],q[1],ZRF),"src":"ROOF-ref"})
# ---- canopy (ST-03) at 2.70 m + Y-supports ----
for x1,y1,x2,y2,s in CAN["beams"]:
    mem.append({"sect":s,"role":"BEAM","na":nid(x1,y1,ZC),"nb":nid(x2,y2,ZC),"src":"ST-03"})
for x1,y1,z1,x2,y2,z2,s in CAN["ysupports"]:
    role="COL" if (abs(x1-x2)<1 and abs(y1-y2)<1) else "BEAM"
    mem.append({"sect":s,"role":role,"na":nid(x1,y1,z1),"nb":nid(x2,y2,z2),"web":"X","src":"ST-03 Y-support"})
print("columns split at canopy level:",nsplit)
bases=[i+1 for i,n in enumerate(nodes) if n[2]==0]
json.dump({"nodes":nodes,"members":mem,"bases":bases,"levels":[0,ZC,Z2F,ZRF]},open("model_v5_pre.json","w"))
import collections
print("members:",len(mem),collections.Counter(m["role"] for m in mem)," nodes:",len(nodes)," bases:",len(bases))
