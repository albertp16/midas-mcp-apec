"""Loads layer, on the basis of the calculation report (APEC-JB-Dumagette, Chapter 4 "Design Loads"):
load cases (Table "Static Load Cases"), self-weight, line and point loads, mass source, eigenvalue.
  - SLAB area loads (second floor: DL slab + SDL + LL/LLS by zone) are floor loads -> floor_loads.py.
  - NO-SLAB areas are member line loads here, one-way along the purlins:
      roofs   SDL 1.35 kPa (roofing with solar provision), LR 1.00 kPa   (Tables area-dead-loads, 205-3)
      canopy  SDL 1.18 kPa (roofing),                      LR 1.00 kPa
  - parapets 3.78 kN/m (SDL) on the second-floor edge beams (report Table "Parapet Line Loads", 55.73 m)
  - stairs: interior 10.05 / 15.46 kN/m (SDL / LL) on the trimmer at the head of the stair opening;
            exterior counter-balance 6.9 / 22.2 kN at grid A / 6A
  - RC canopy strip 1.79 kN/m (SDL) on the J W10X30 (permit ST-03; not in the report)
  - walls: cases WALL (second-floor walls) and WALLM (mass only), from the report's loads_wall_lines.csv
    scaled to this model's storey heights
Stories (/db/STOR) are created in the UI and survive rebuilds; checked only.
Run order: build_core.py -> build_loads.py -> floor_loads.py -> member_assign.py -> build_combos3.py"""
import json, math, collections, csv
from midas import api
from panels import faces_at, deck_axis, oneway_edge_area, elem_of, N, E
from report_zones import zones, REPORT

M=json.load(open("model_v5.json")); nodes=M["nodes"]; members=M["members"]
L2F, LROOF, LCAN = 3450, 5450, 2700

def put(path,assign,label):
    s,d=api("PUT",path,{"Assign":assign})
    ok=s==200 and not (isinstance(d,dict) and "error" in d)
    print(f"  {('OK ' if ok else 'ERR')} {label:22s} {s}"+("" if ok else f" {str(d)[:140]}")); return ok

# ---- clean slate: everything that hangs on a load case, then the cases ----
for c in ("LCOM-GEN","FBLA","FBLD","BMLD","CNLD","BODF","LTOM","SPLC","SEIS","WIND","STLD"): api("DELETE","/db/"+c)

# ---- load cases (report Table "Static Load Cases") ----
CASES=[("DL","D","Self weight + deck slabs"),("SDL","D","Superimposed dead, parapets, stairs"),
       ("LL","L","Floor live"),("LLS","L","Dry-storage live (25% in seismic weight)"),("LR","LR","Roof live"),
       ("WLX","W","Wind along X"),("WLY","W","Wind along Y"),
       ("EXPE","E","Earthquake X, positive eccentricity"),("EXNE","E","Earthquake X, negative eccentricity"),
       ("EYPE","E","Earthquake Y, positive eccentricity"),("EYNE","E","Earthquake Y, negative eccentricity"),
       # the walls of the report's data/loads/loads_wall_lines.csv (not in the report's load-case table)
       ("WALL","D","Second-floor walls and glazing (gravity + lower-half mass)"),
       ("WALLM","D","MASS ONLY: upper half of GF walls at 2F, of 2F walls at roof - in no combination")]
put("/db/STLD",{str(i+1):{"NAME":n,"TYPE":t,"DESC":d} for i,(n,t,d) in enumerate(CASES)},f"load cases ({len(CASES)})")
put("/db/BODF",{"1":{"LCNAME":"DL","FV":[0,0,-1.0]}},"self weight")

bmld={}; tot=collections.defaultdict(float)
def add(k,lc,w,d0=0.0,d1=1.0,what=""):
    its=bmld.setdefault(str(k),{"ITEMS":[]})["ITEMS"]
    its.append({"ID":len(its)+1,"LCNAME":lc,"CMD":"BEAM","TYPE":"UNILOAD","DIRECTION":"GZ",
                "USE_PROJECTION":False,"D":[round(d0,4),round(d1,4),0,0],"P":[-round(w,4),-round(w,4),0,0]})
    L=math.dist(N[E[k]["na"]],N[E[k]["nb"]])/1000*(d1-d0); tot[(what,lc)]+=w*L
def length(k): return math.dist(N[E[k]["na"]],N[E[k]["nb"]])/1000

# ---- RC canopy strip (150 slab x 496 wide) on the hidden J W10X30, grid 1->5 (permit ST-03) ----
W_RC=0.15*24*0.496
jx=max(n[0] for n in nodes if abs(n[2])<1 and n[0]<16200)
for k,m in E.items():
    a=N[m["na"]]; b=N[m["nb"]]
    if m["role"]=="BEAM" and abs(a[2]-LCAN)<1 and abs(b[2]-LCAN)<1 and abs(a[0]-jx)<60 and abs(b[0]-jx)<60 \
       and min(a[1],b[1])>=17800 and max(a[1],b[1])<=25800: add(k,"SDL",W_RC,what="RC canopy strip")

# ---- no-slab areas: one-way along the purlins, each panel edge at a strip end takes half the strip ----
def area_lines(panels,sdl,lr,what):
    trib=collections.defaultdict(float); A=0.0
    for a,f,axis in panels:
        A+=a
        for (i,j),t in oneway_edge_area(f,axis).items(): trib[elem_of[frozenset((i,j))]]+=t
    for k,t in trib.items(): add(k,"SDL",sdl*t/length(k),what=what); add(k,"LR",lr*t/length(k),what=what)
    print(f"  {what}: {A:.1f} m2 on {len(trib)} members")
# roofs: ROOFY falls north -> rafters along Y, purlins along X -> load lands on the Y members (axis X);
#        ROOFX falls west  -> rafters along X, purlins along Y -> load lands on the X members (axis Y)
RZ=zones(LROOF)
area_lines([(a,f,"X") for z,a,f,_ in RZ if z=="ROOFY"],1.35,1.00,"main roof")
area_lines([(a,f,"Y") for z,a,f,_ in RZ if z=="ROOFX"],1.35,1.00,"dry-storage roof")
area_lines([(a,f,deck_axis(LCAN,f)) for a,f in faces_at(LCAN,maxarea=30.0)],1.18,1.00,"canopy")

# ---- parapets: 3.78 kN/m (200 x 800 concrete) on the runs of the report's Table "Parapet Line Loads"
# and Figure "Parapet Load Map", in the report's model metres (x0, y0, x1, y1). NOT the w_kNm of
# data/loads/loads_wall_lines.csv: that file smears each parapet over its whole supporting beam of the
# APEC tool's model (0.66 to 3.83 kN/m), which is not the load of the table. ----
W_PAR=3.78
RUNS={"utility deck (17.30 m)":[(0.1,17.5,0.1,22.55),(0.1,22.55,1.7,22.55),(1.7,22.55,1.7,25.8),(1.7,25.8,9.1,25.8)],
      "balcony front, grid 13 (13.85 m)":[(2.15,0.1,16.0,0.1)],
      "balcony and ledge east, grid G (17.75 m)":[(16.0,0.1,16.0,17.85)],
      "claim booth (6.83 m)":[(2.15,0.1,2.15,2.019),(0.1,2.019,2.15,2.019),(0.1,2.019,0.1,4.88)]}
par=[(W_PAR,x0*1000,y0*1000,x1*1000,y1*1000) for segs in RUNS.values() for x0,y0,x1,y1 in segs]
n2f=[n for n in N.values() if abs(n[2]-L2F)<1]
def snap(v,c,ia,ip,tol=150.0):
    """run end -> the model's joint on the same line (the tool's grid is up to 0.1 m off the permit's)"""
    cand=[n[ia] for n in n2f if abs(n[ip]-c)<=200 and abs(n[ia]-v)<=tol]
    return min(cand,key=lambda u:abs(u-v)) if cand else v
TOL=200.0; cover=collections.defaultdict(list); Lrep=0.0
for w,x0,y0,x1,y1 in par:
    horiz=abs(y1-y0)<1; ia,ip=(0,1) if horiz else (1,0)
    p0,p1=(x0,y0),(x1,y1); c=p0[ip]; Lrep+=abs(p1[ia]-p0[ia])/1000
    lo,hi=sorted((snap(p0[ia],c,ia,ip),snap(p1[ia],c,ia,ip)))
    for k,m in E.items():
        a,b=N[m["na"]],N[m["nb"]]
        if m["role"]!="BEAM" or abs(a[2]-L2F)>1 or abs(b[2]-L2F)>1: continue
        if abs(a[ip]-c)>TOL or abs(b[ip]-c)>TOL or abs(a[ia]-b[ia])<1: continue
        s0,s1=max(lo,min(a[ia],b[ia])),min(hi,max(a[ia],b[ia]))
        if s1-s0<50: continue
        t0,t1=sorted(((s0-a[ia])/(b[ia]-a[ia]),(s1-a[ia])/(b[ia]-a[ia])))
        cover[k].append((max(0,t0),min(1,t1),w))
for k,iv in cover.items():
    iv.sort(); merged=[list(iv[0])]
    for t0,t1,w in iv[1:]:
        if t0<=merged[-1][1]+1e-6: merged[-1][1]=max(merged[-1][1],t1)
        else: merged.append([t0,t1,w])
    for t0,t1,w in merged:
        if t1-t0>0.999: t0,t1=0.0,1.0
        add(k,"SDL",w,t0,t1,what="parapets")
Lpar=tot[("parapets","SDL")]/W_PAR
print(f"  parapets: report runs {Lrep:.2f} m, {Lrep*W_PAR:.1f} kN -> applied {Lpar:.2f} m, {tot[('parapets','SDL')]:.1f} kN on {len(cover)} beams")

# ---- stairs (report Table "Stair Loads at Their Supports") ----
# interior: trimmer at the head (south end) of the stair opening = the OPEN panel's lowest X edge
op=[f for z,a,f,_ in zones(L2F) if z=="OPEN"][0]
ymin=min(N[k][1] for k in op)
head=[elem_of[frozenset((op[i],op[(i+1)%len(op)]))] for i in range(len(op))
      if abs(N[op[i]][1]-ymin)<1 and abs(N[op[(i+1)%len(op)]][1]-ymin)<1]
for k in head: add(k,"SDL",10.05,what="interior stair"); add(k,"LL",15.46,what="interior stair")
print("  interior stair on element(s)",head,[[round(v) for v in N[E[k]['na']][:2]]+[round(v) for v in N[E[k]['nb']][:2]] for k in head])

# ---- walls: the report's data/loads/loads_wall_lines.csv (APEC tool: CHB 2.4 kPa, glazing 0.5 kPa, clear
# height = storey less 0.55 m, all ASSUMED there), scaled to THIS model's storey heights (permit levels):
#   WALL  @2F    second-floor walls, whole weight on the second floor      x (H2 - 0.55) / (4.00 - 0.55)
#   WALLM @2F    upper half of the ground-floor walls, mass only           x (H1 - 0.55) / (3.95 - 0.55)
#   WALLM @roof  upper half of the second-floor walls, mass only           x (H2 - 0.55) / (4.00 - 0.55)
# Mass: WALL x 0.5 (lower half stays at the second floor) + WALLM x 1.0 (LTOM). WALLM is in no combination.
# Each line of the file is a beam of the tool's model with its walls smeared on it; it is sampled every
# 0.1 m and put on the beam under it here, else on the two sides of its deck strip (one way along X). ----
H1,H2=L2F/1000,(LROOF-L2F)/1000
KW={("WALL","3.95"):(H2-0.55)/(4.00-0.55),("WALLM","3.95"):(H1-0.55)/(3.95-0.55),("WALLM","7.95"):(H2-0.55)/(4.00-0.55)}
ZW={"3.95":L2F,"7.95":LROOF}
from panels import faces_at as _faces
from report_zones import inside
def beams_at(z): return [k for k,m in E.items() if m["role"]=="BEAM" and abs(N[m["na"]][2]-z)<1 and abs(N[m["nb"]][2]-z)<1]
def proj(k,x,y):
    a,b=N[E[k]["na"]],N[E[k]["nb"]]; dx,dy=b[0]-a[0],b[1]-a[1]; L2=dx*dx+dy*dy
    t=max(0.0,min(1.0,((x-a[0])*dx+(y-a[1])*dy)/L2)); return t,math.hypot(a[0]+t*dx-x,a[1]+t*dy-y)
BEAMS={z:beams_at(z) for z in ZW.values()}; PAN=[f for a,f in _faces(L2F)]
BIN=250.0; bins=collections.defaultdict(lambda:collections.defaultdict(float)); how=collections.Counter(); far=0.0
def drop(case,k,t,p):
    L=length(k)*1000; n=max(1,math.ceil(L/BIN)); bins[(case,k)][min(n-1,int(t*L/BIN))]+=p
for r in csv.DictReader([l for l in open(REPORT+r"\data\loads\loads_wall_lines.csv") if not l.startswith("#")]):
    if r["case"] not in ("WALL","WALLM"): continue
    case,z=r["case"],ZW[r["z_m"]]; w=float(r["w_kNm"])*KW[(case,r["z_m"])]
    x0,y0,x1,y1=(float(r[c])*1000 for c in ("x0_m","y0_m","x1_m","y1_m")); Lr=math.hypot(x1-x0,y1-y0); n=max(1,round(Lr/100))
    for i in range(n):
        u=(i+0.5)/n; x,y=x0+u*(x1-x0),y0+u*(y1-y0); p=w*Lr/n/1000
        d,t,k=min((proj(k,x,y)[1],proj(k,x,y)[0],k) for k in BEAMS[z])
        if d<=200 or case=="WALLM" or z!=L2F: drop(case,k,t,p); how["on the beam under it" if d<=200 else "nearest beam (mass)"]+=1; far=max(far,d); continue
        f=next((f for f in PAN if inside(x,y,[(N[q][0],N[q][1]) for q in f])),None); hits=[]
        if f:
            P=[N[q] for q in f]
            for j in range(len(P)):
                a,b=P[j],P[(j+1)%len(P)]
                if (a[1]-y)*(b[1]-y)<0: hits.append((a[0]+(y-a[1])/(b[1]-a[1])*(b[0]-a[0]),elem_of[frozenset((f[j],f[(j+1)%len(f)]))]))
            hits.sort()
        if len(hits)>=2 and hits[0][0]<=x<=hits[-1][0]:
            (xl,kl),(xr,kr)=max(h for h in hits if h[0]<=x),min(h for h in hits if h[0]>=x)
            for kk,share in ((kl,(xr-x)/(xr-xl)),(kr,(x-xl)/(xr-xl))): drop(case,kk,proj(kk,x,y)[0],p*share)
            how["deck strip, both sides"]+=1
        else: drop(case,k,t,p); how["nearest beam"]+=1; far=max(far,d)
for (case,k),b in sorted(bins.items()):
    L=length(k)*1000; n=max(1,math.ceil(L/BIN)); idx=sorted(b); run=[idx[0]]
    for i in idx[1:]+[None]:
        if i is not None and i==run[-1]+1: run.append(i); continue
        d0,d1=run[0]*BIN/L,min(1.0,(run[-1]+1)*BIN/L); tot_run=sum(b[j] for j in run)
        add(k,case,tot_run/((d1-d0)*L/1000),d0,d1,what="walls @%s"%("2F" if abs(N[E[k]["na"]][2]-L2F)<1 else "roof"))
        if i is not None: run=[i]
print(f"  walls: factors {dict((k,round(v,4)) for k,v in KW.items())}; mapping {dict(how)}; farthest {far:.0f} mm")
put("/db/BMLD",bmld,f"line loads ({len(bmld)} elems)")
# exterior counter-balance stair: point load at grid A / 6A on the second floor
nA=min((math.hypot(n[0]-100,n[1]-16403),i) for i,n in N.items() if abs(n[2]-L2F)<1)
print(f"  exterior stair at node {nA[1]} {[round(v) for v in N[nA[1]]]} ({nA[0]:.0f} mm from the report point)")
put("/db/CNLD",{str(nA[1]):{"ITEMS":[{"ID":1,"LCNAME":"SDL","GROUP_NAME":"","FX":0,"FY":0,"FZ":-6.9,"MX":0,"MY":0,"MZ":0},
                                     {"ID":2,"LCNAME":"LL","GROUP_NAME":"","FX":0,"FY":0,"FZ":-22.2,"MX":0,"MY":0,"MZ":0}]}},"exterior stair point")
tot[("exterior stair","SDL")]+=6.9; tot[("exterior stair","LL")]+=22.2
for (what,lc),v in sorted(tot.items()): print(f"     {what:18s} {lc:4s} {v:8.2f} kN")
json.dump({f"{w}|{lc}":v for (w,lc),v in tot.items()},open("line_load_totals.json","w"))

# ---- structure type: self-weight -> mass ----
styp=api("GET","/db/STYP")[1]["STYP"]["1"]; styp["bSELFWEIGHT"]=True
put("/db/STYP",{"1":styp},"STYP selfwt->mass")
# ---- eigenvalue: 30 modes, subspace dimension 2*Nf (iITER is capped at 20 by MIDAS) ----
put("/db/EIGV",{"1":{"TYPE":"EIGEN","iFREQ":30,"iITER":20,"iDIM":60,"TOL":1e-10,"bMINMAX":False,
                     "FRMIN":0,"FRMAX":0,"bSTRUM":False}},"eigen 30 modes")
# ---- mass source: DL (deck slabs) + SDL + 25% of the dry-storage live load (NSCP 208.5.1.1) ----
put("/db/LTOM",{"1":{"DIR":"XY","bNODAL":True,"bBEAM":True,"bFLOOR":True,"bPRES":True,"GRAV":9.806,
                     "vLC":[{"LCNAME":"DL","FACTOR":1.0},{"LCNAME":"SDL","FACTOR":1.0},{"LCNAME":"LLS","FACTOR":0.25},
                            {"LCNAME":"WALL","FACTOR":0.5},{"LCNAME":"WALLM","FACTOR":1.0}]}},"LTOM +0.5WALL+WALLM")
g=api("GET","/db/STOR")[1]; st=g.get("STOR",{}) if isinstance(g,dict) else {}
print("stories:",[(v.get("STORY_NAME"),v.get("STORY_LEVEL"),v.get("bFLOOR_DIAPHRAGM")) for v in st.values()] or "NONE - create in UI")
print("load cases:",[v["NAME"] for v in api("GET","/db/STLD")[1]["STLD"].values()])
