"""Post-analysis load audit against what was applied (run after POST /doc/ANAL):
  1. floor-load coverage on the slab level (every 2F beam borders >= 1 panel, except the stair opening)
  2. reactions per static case = floor loads + line loads + point loads
  3. one-way load path on the second floor (SDL: X-direction beams carry no distributed floor load)
  4. static earthquake base shear and torsion = applied story loads
Usage: py check_loads.py"""
import json, collections, math
from midas import api
M=json.load(open("model_v5.json")); N={i+1:n for i,n in enumerate(M["nodes"])}
E={k:m for k,m in enumerate(M["members"],1)}; bases=M["bases"]

F=api("GET","/db/FBLA")[1]["FBLA"]
FB={v["NAME"]:{i["LCNAME"]:-i["FLOOR_LOAD"] for i in v["ITEM"]} for v in api("GET","/db/FBLD")[1]["FBLD"].values()}
edge=collections.Counter(); area=collections.defaultdict(float); dist=collections.Counter(); exp=collections.defaultdict(float)
for r in F.values():
    ns=r["NODES"]; p=[N[n] for n in ns]
    a=abs(sum(p[i][0]*p[(i+1)%len(p)][1]-p[(i+1)%len(p)][0]*p[i][1] for i in range(len(p))))/2e6
    area[r["FLOOR_LOAD_TYPE_NAME"]]+=a; dist[(r["FLOOR_LOAD_TYPE_NAME"],r["FLOOR_DIST_TYPE"])]+=1
    for lc,q in FB[r["FLOOR_LOAD_TYPE_NAME"]].items(): exp[lc]+=q*a
    for i in range(len(ns)): edge[frozenset((ns[i],ns[(i+1)%len(ns)]))]+=1
print("floor load panels (type, distribution): count ->",dict(dist))
for t,a in area.items(): print(f"  {t:10s} {a:7.2f} m2  {FB[t]}")
lv=[(k,m) for k,m in E.items() if m["role"]=="BEAM" and abs(N[m["na"]][2]-3450)<1 and abs(N[m["nb"]][2]-3450)<1]
un=[(k,m["sect"],[round(v) for v in N[m["na"]][:2]],[round(v) for v in N[m["nb"]][:2]]) for k,m in lv if edge[frozenset((m["na"],m["nb"]))]==0]
print(f"2F: {len(lv)} beams, {len(un)} border no panel",un or "")
B=api("GET","/db/BMLD")[1].get("BMLD",{})
for k,v in B.items():
    L=math.dist(N[E[int(k)]["na"]],N[E[int(k)]["nb"]])/1000
    for it in v["ITEMS"]: exp[it["LCNAME"]]+=-it["P"][0]*L*(it["D"][1]-it["D"][0])
CN=api("GET","/db/CNLD")[1].get("CNLD",{}); eq=collections.defaultdict(lambda:[0.0,0.0,0.0])
for k,v in CN.items():
    x,y=N[int(k)][0]/1000,N[int(k)][1]/1000
    for it in v["ITEMS"]:
        exp[it["LCNAME"]]+=-it["FZ"]
        e=eq[it["LCNAME"]]; e[0]+=it["FX"]; e[1]+=it["FY"]; e[2]+=it["MZ"]+x*it["FY"]-y*it["FX"]

def table(tt,comps,keys,lcs,extra=None):
    arg={"TABLE_NAME":"T","TABLE_TYPE":tt,"UNIT":{"FORCE":"kN","DIST":"m"},"STYLES":{"FORMAT":"Fixed","PLACE":3},
         "COMPONENTS":comps,"NODE_ELEMS":{"KEYS":keys},"LOAD_CASE_NAMES":lcs}
    if extra: arg.update(extra)
    t=api("POST","/post/TABLE",{"Argument":arg},timeout=300)[1]; t=t.get("T",{}) if isinstance(t,dict) else {}
    return t.get("HEAD",[]),t.get("DATA",[])
def reac(lc,kind="ST"):
    H,rows=table("REACTIONG",["Node","Load","FX","FY","FZ","MX","MY","MZ"],bases,[f"{lc}({kind})"])
    if not rows: return None
    c={h:i for i,h in enumerate(H)}; s=dict(FX=0.0,FY=0.0,FZ=0.0,MZO=0.0)
    for r in rows:
        n=N[int(r[c["Node"]])]; fx,fy,fz,mz=(float(r[c[k]]) for k in ("FX","FY","FZ","MZ"))
        s["FX"]+=fx; s["FY"]+=fy; s["FZ"]+=fz; s["MZO"]+=mz+n[0]/1000*fy-n[1]/1000*fx
    return s
tot={}
print("gravity: reactions vs applied")
for lc in ("DL","SDL","LL","LLS","LR","WALL","WALLM"):
    r=reac(lc)
    if not r: print(f"  {lc}: no data (analysis not run?)"); continue
    tot[lc]=r["FZ"]
    print(f"  {lc:4s} sum FZ {r['FZ']:9.2f} kN   applied {exp[lc]:9.2f}"+(f"  ratio {r['FZ']/exp[lc]:.4f}" if lc!="DL" else f"  + self weight {r['FZ']-exp[lc]:.2f}"))
if len(tot)==7: print(f"  seismic weight incl. bases, DL + SDL + 0.25 LLS + 0.5 WALL + WALLM = {tot['DL']+tot['SDL']+0.25*tot['LLS']+0.5*tot['WALL']+tot['WALLM']:.1f} kN")
print("static earthquake: base reactions vs applied story loads (kN, kN.m about the origin)")
for lc in ("EXPE","EXNE","EYPE","EYNE"):
    r=reac(lc)
    if r: print(f"  {lc}: FX {-r['FX']:8.2f} / {eq[lc][0]:8.2f}   FY {-r['FY']:8.2f} / {eq[lc][1]:8.2f}   Mz {-r['MZO']:10.1f} / {eq[lc][2]:10.1f}")
keys=[k for k,m in E.items() if m["role"]=="BEAM"]
H,rows=table("BEAMFORCE",["Elem","Load","Part","Shear-z"],keys,["SDL(ST)"],{"PARTS":["PartI","PartJ"]})
V=collections.defaultdict(dict)
for r in rows: V[int(r[H.index("Elem")])][r[H.index("Part")][0]]=float(r[H.index("Shear-z")])
agg=collections.defaultdict(lambda:[0,0.0])
for k,v in V.items():
    a,b=N[E[k]["na"]],N[E[k]["nb"]]
    if abs(a[2]-b[2])>1 or "I" not in v or "J" not in v: continue
    d="X-dir" if abs(a[1]-b[1])<1 else ("Y-dir" if abs(a[0]-b[0])<1 else "diag")
    agg[(round(a[2]),d)][0]+=1; agg[(round(a[2]),d)][1]+=abs(v["I"]-v["J"])
print("SDL distributed load carried, by level and beam direction (2F X-dir = parapets + stair only):")
for key in sorted(agg): print(f"  z={key[0]} {key[1]:5s} {agg[key][0]:3d} elems  {agg[key][1]:9.2f} kN")
