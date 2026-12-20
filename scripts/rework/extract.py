"""Drift, steel weight and frame layout of the model open in MIDAS (REV-J3 family). Usage: py rework/extract.py <tag>"""
import json, sys, math, collections
from midas import api
tag=sys.argv[1] if len(sys.argv)>1 else "base"
R=8.0
N={int(k):(v["X"],v["Y"],v["Z"]) for k,v in api("GET","/db/NODE")[1]["NODE"].items()}
E={int(k):v for k,v in api("GET","/db/ELEM")[1]["ELEM"].items()}
S={int(k):v for k,v in api("GET","/db/SECT")[1]["SECT"].items()}
name={k:v["SECT_NAME"] for k,v in S.items()}
def area(s):
    b=s["SECT_BEFORE"]; 
    if b.get("DATATYPE")==1: return None
    v=b["SECT_I"]["vSIZE"]; sh=b["SHAPE"]
    return 2*v[1]*v[3]+(v[0]-2*v[3])*v[2] if sh=="H" else None
beams={k:e for k,e in E.items() if e["TYPE"]=="BEAM"}
steel={k:e for k,e in beams.items() if name[e["SECT"]].upper().startswith("W")}
cols={k:e for k,e in steel.items() if abs(N[e["NODE"][0]][2]-N[e["NODE"][1]][2])>0.5}
L=lambda e: math.dist(N[e["NODE"][0]],N[e["NODE"][1]])
# steel weight from the AISC database weights (lb/ft in the shape name)
wt=collections.defaultdict(float); ln=collections.defaultdict(float)
for k,e in steel.items():
    nm=name[e["SECT"]]; plf=float(nm.upper().replace("_COL","").split("X")[1]); wt[nm]+=plf*1.48816*L(e)/1000; ln[nm]+=L(e)
print(f"[{tag}] steel by section (t, m):"); tot=0
for nm in sorted(wt): print(f"   {nm:14s} {wt[nm]:6.2f} t  {ln[nm]:7.1f} m"); tot+=wt[nm]
print(f"   TOTAL {tot:.2f} t")
# drift per column element
keys=sorted({n for e in cols.values() for n in e["NODE"][:2]})
def disp(lc):
    arg={"TABLE_NAME":"T","TABLE_TYPE":"DISPLACEMENTG","UNIT":{"FORCE":"kN","DIST":"m"},"STYLES":{"FORMAT":"Fixed","PLACE":6},
         "COMPONENTS":["Node","Load","DX","DY","DZ"],"NODE_ELEMS":{"KEYS":keys},"LOAD_CASE_NAMES":[lc+"(ST)"]}
    t=api("POST","/post/TABLE",{"Argument":arg},timeout=300)[1]["T"]; H=t["HEAD"]
    return {int(r[H.index("Node")]):(float(r[H.index("DX")]),float(r[H.index("DY")])) for r in t["DATA"]}
out={}; worst={}
for lc in ("EXPE","EXNE","EYPE","EYNE"):
    d=disp(lc); i=0 if lc.startswith("EX") else 1; rows=[]
    for k,e in cols.items():
        a,b=e["NODE"][:2]; h=abs(N[a][2]-N[b][2]); dr=abs(d[a][i]-d[b][i])/h*0.7*R
        zt=max(N[a][2],N[b][2]); rows.append((dr,k,name[e["SECT"]],round(N[a][0],2),round(N[a][1],2),round(zt,2),e.get("ANGLE",0)))
    rows.sort(reverse=True); out[lc]=rows
    for st,zt in (("GF",3.95),("2F",7.95)):
        r=[x for x in rows if abs(x[5]-zt)<0.01]; worst[(lc,st)]=r[0]
        print(f"[{tag}] {lc} {st}-storey drift 0.7R dS/h: max {r[0][0]:.4f} at column ({r[0][3]},{r[0][4]}) {r[0][2]}; min {r[-1][0]:.4f}")
json.dump({"steel_t":tot,"by_sect":wt,"drift":{f"{lc}|{st}":v[0] for (lc,st),v in worst.items()},"rows":out},open(f"rework/{tag}_summary.json","w"))
# frame layout: columns with orientation; moment-connected beam ends
print(f"[{tag}] columns:",collections.Counter((name[e['SECT']],e.get('ANGLE',0),round(max(N[e['NODE'][0]][2],N[e['NODE'][1]][2]),2)) for e in cols.values()))
