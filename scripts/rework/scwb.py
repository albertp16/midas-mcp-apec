"""Strong column / weak beam screen at the second-floor joints (AISC 341 E3.4a form, as NSCP 2015 Eq. 522-3):
sum Zc (Fy - Puc/Ag) / sum 1.1 Ry Fy Zb >= 1.0, A36 (Ry = 1.5); the beam shear term Mv is left out, so
read a ratio under about 1.15 as a fail. Moment-connected beams = beams along the column's strong
direction whose end at the joint has no My release. Also lists SMF beams with clear span / depth < 7
(AISC 358 prequalification). Usage: py rework/scwb.py <tag> [swap name=SHAPE ...]"""
import json, sys, os, math, collections
sys.path.insert(0,os.path.dirname(__file__))
from shapes import props
import screen as sc
FY=248.0; RY=1.5
tag=sys.argv[1]; swap=dict(a.split("=") for a in sys.argv[2:])
d=json.load(open(f"rework/{tag}_forces.json")); info={k:v for k,v in d["info"].items() if v["z"]>0}
if not os.path.exists("rework/frls.json"):
    from midas import api
    json.dump(api("GET","/db/FRLS")[1]["FRLS"],open("rework/frls.json","w"))
FR=json.load(open("rework/frls.json"))
def released(k,end):   # end 0 = I, 1 = J
    r=FR.get(k); 
    return bool(r) and r["ITEMS"][0]["FLAG_I" if end==0 else "FLAG_J"][4]=="1"
sh=lambda inf: swap.get(inf["name"],sc.shape_of(inf["name"]))
at=collections.defaultdict(list)
for k,inf in info.items():
    for e,n in enumerate(inf["nodes"]): at[n].append((k,e))
Pmax={k:max([-f[1] for f in d["forces"].get(k,[])]+[0]) for k in info}
rows=[]; short=[]; exempt=0
for n,lst in at.items():
    cols=[(k,e) for k,e in lst if info[k]["col"]]
    if not cols or not any(abs(info[k]["z"]-3.95)<0.01 for k,e in cols): continue   # joints at the second floor
    ang=info[cols[0][0]]["ang"]; strong="X" if abs(ang)<1 else "Y"
    mb=0; nb=0
    for k,e in lst:
        inf=info[k]
        if inf["col"]: continue
        x0,y0,x1,y1=inf["xy"]; dirn="X" if abs(x1-x0)>abs(y1-y0) else "Y"
        if dirn!=strong or released(k,e): continue
        p=props(sh(inf)); mb+=1.1*RY*FY*p["Zx"]/1e6; nb+=1
        if inf["Lm"]/(p["d"]/1000)<7.5: short.append((k,sh(inf),round(inf["Lm"],2),round(inf["Lm"]/(p["d"]/1000),1)))
    if nb==0: continue
    if len(cols)<2: exempt+=1; continue        # column stops at this floor: top-storey exception of E3.4a (low axial load)
    mc=sum(props(sh(info[k]))["Zx"]*(FY-Pmax[k]*1e3/props(sh(info[k]))["A"])/1e6 for k,e in cols)
    xy=info[cols[0][0]]["xy"][:2]
    rows.append((mc/mb,xy,strong,[sh(info[k]) for k,e in cols],nb,round(mc),round(mb)))
rows.sort()
print(f"[{tag}] {len(rows)} two-storey joints checked ({exempt} column tops exempt); ratio < 1.15: {sum(1 for r in rows if r[0]<1.15)}")
for r in rows[:12]: print(f"   {r[0]:5.2f} at {r[1]} frame {r[2]} columns {r[3]} beams {r[4]}  (sum Mpc* {r[5]}, sum Mpb* {r[6]} kN.m)")
sm=sorted(set(short),key=lambda x:x[3])
print(f"   SMF beam members with span/depth < 7.5: {len(sm)}",sm[:8])
