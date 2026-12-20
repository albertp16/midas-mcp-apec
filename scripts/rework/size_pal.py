"""Beam sizing on a short list of shapes: for every steel beam design member of an analysed, MIDAS-checked scheme, which shapes
pass (predicted MIDAS ratio = MIDAS ratio of the present shape x outside screen of the new shape / of the present one on the same
forces; deflection scaled by Ix, slenderness by ry), then the lightest set of N shapes that leaves every member a passing shape.
Usage: py rework/size_pal.py <tag> <N> [target] [must=W24X162,..] [floor=M1:W21X44,..]  -> rework/<tag>_pal.json {element: SHAPE}
needs rework/<tag>_forces.json, scc_<tag>.json, groups_<tag>.json, frls_<tag>.json"""
import json, sys, os, itertools, collections
sys.path.insert(0,os.path.dirname(__file__))
from shapes import props
import screen as sc
tag=sys.argv[1]; NS=int(sys.argv[2]); opt=[a for a in sys.argv[3:] if "=" in a]; num=[a for a in sys.argv[3:] if "=" not in a]
TGT=float(num[0]) if num else 0.95
must=[]; floor={}; cand=None; heavy=[]; HMAX=115.0
for a in opt:
    k,v=a.split("=",1)
    if k=="must": must=v.split(",")
    if k=="floor": floor=dict(x.split(":") for x in v.split(","))
    if k=="cand": cand=v.split(",")
    if k=="heavy": heavy=v.split(",")
    if k=="hmax": HMAX=float(v)
CAND=cand or ["W12X16","W12X22","W16X26","W18X35","W21X44","W21X55","W24X55","W24X68","W24X76","W24X84","W24X94","W24X104","W24X117","W24X131","W24X146","W24X162"]
d=json.load(open(f"rework/{tag}_forces.json")); info=d["info"]; F=d["forces"]; G=json.load(open(f"rework/groups_{tag}.json")); FR=json.load(open(f"rework/frls_{tag}.json"))
scc={str(e["ELEM"]):e for e in json.load(open(f"rework/scc_{tag}.json"))["vELEM"]}
def fx(k,end):
    r=FR.get(k); return not (r and r["ITEMS"][0]["FLAG_I" if end==0 else "FLAG_J"][4]=="1")
def h1max(ks,sh):
    u=0; v=0
    for k in ks:
        inf=info[k]; lb=inf["Lb"] if inf["Lb"]<inf["Lm"]-1e-6 or len(ks)==1 else inf["L"]      # MIDAS: no LENG record = element length
        cap=sc.caps(sh,lb*1000,inf["Lm"]*1000)
        for lc,P,Vz,My,Mz in F.get(k,[]): u=max(u,sc.h1(P,My,Mz,cap)); v=max(v,abs(Vz)/cap[4])
    return u,v
COLS=[(v["xy"][0],v["xy"][1]) for v in info.values() if v["col"]]
mem={}
for g,ks in G.items():
    ks=[k for k in ks if k in info]
    if not ks or info[ks[0]]["col"]: continue
    inf=info[ks[0]]; old=sc.shape_of(inf["name"]); m=[scc[k] for k in ks if k in scc]
    rat=max([e["RAT"] for e in m] or [0]); dfl=max([abs(e["DEF"])/e["DEFA"] for e in m if e["DEFA"]] or [0]); sln=max([e["SLN"] for e in m] or [0])
    ea=info[ks[0]]["xy"]; eb=info[ks[-1]]["xy"]; ends=[(ea[0],ea[1]),(ea[2],ea[3]),(eb[0],eb[1]),(eb[2],eb[3])]
    far=max(((p_,q_) for p_ in ends for q_ in ends),key=lambda pq:(pq[0][0]-pq[1][0])**2+(pq[0][1]-pq[1][1])**2)
    bothcol=all(any(abs(c[0]-e[0])<0.35 and abs(c[1]-e[1])<0.35 for c in COLS) for e in far)
    u0,_=h1max(ks,old); po=props(old); mom=fx(ks[0],0) or fx(ks[-1],1); L=sum(info[k]["L"] for k in ks); ok={}
    for sh in CAND:
        p=props(sh)
        nd=lambda x:int(x[1:x.index("X")])
        if mom and bothcol and inf["Lm"]/(p["d"]/1000)<7.0 and nd(sh)>nd(old): continue  # frame beam between two columns, too short for a deeper series
        if g in floor and p["Ix"]<props(floor[g])["Ix"]-1: continue
        if heavy and g not in heavy and p["kgm"]>HMAX: continue                           # only the carrier girders take the heavy shapes
        u1,v1=h1max(ks,sh); pred=rat*u1/u0 if u0>0.02 else u1; dp=dfl*po["Ix"]/p["Ix"]; sp=sln*po["ry"]/p["ry"]
        if pred<=TGT and dp<=0.95 and sp<=0.98 and v1<=0.9: ok[sh]=(pred,dp,sp)
    a=info[ks[0]]["xy"]; b=info[ks[-1]]["xy"]; box=[min(a[0],b[0]),min(a[1],b[1]),max(a[2],b[2]),max(a[3],b[3])]
    mem[g]=dict(ks=ks,old=old,L=L,rat=rat,dfl=dfl,ok=ok,mom=mom,box=box,z=inf["z"],dir="X" if box[2]-box[0]>box[3]-box[1] else "Y")
print(f"[{tag}] {len(mem)} beam members; no passing shape in the candidate list:",[(g,m["old"],round(m["rat"],2)) for g,m in mem.items() if not m["ok"]])
kg=lambda sh,L: props(sh)["kgm"]*L
now=sum(kg(m["old"],m["L"]) for m in mem.values())
best=[]
for sub in itertools.combinations(CAND,NS):
    if any(x not in sub for x in must): continue
    tot=0; feas=True
    for m in mem.values():
        c=[sh for sh in sub if sh in m["ok"]]
        if not c: feas=False; break
        tot+=min(kg(sh,m["L"]) for sh in c)
    if feas: best.append((tot,sub))
best.sort(); print(f"   beams now {now/1000:.2f} t in {len({m['old'] for m in mem.values()})} shapes; lightest sets of {NS} (target ratio {TGT}):")
for tot,sub in best[:8]: print(f"      {tot/1000:6.2f} t ({(tot-now)/1000:+.2f})  {', '.join(sub)}")
if best:
    pick=None
    for a in opt:
        if a.startswith("set="): pick=tuple(a[4:].split(","))
    sub=pick or best[0][1]; out={}; ch=collections.Counter(); rows=[]
    for g,m in mem.items():
        sh=min((s for s in sub if s in m["ok"]),key=lambda s:props(s)["kgm"]); ch[(m["old"],sh)]+=1
        rows.append((m["old"],sh,g,m["L"],m["rat"],m["ok"][sh][0],m["ok"][sh][1],m["mom"],m["dir"],m["z"],m["box"]))
        for k in m["ks"]: out[k]=sh
    print("   set taken:",sub,"| changes:",{f"{a}>{b}":n for (a,b),n in sorted(ch.items()) if a!=b})
    for r in sorted(rows,key=lambda r:-props(r[1])["kgm"]):
        if props(r[1])["kgm"]>60 or r[7]: print(f"      {r[0]:8s} > {r[1]:8s} {r[2]:6s} L {r[3]:5.2f} MIDAS {r[4]:.2f} -> pred {r[5]:.2f} defl {r[6]:.2f} {'moment' if r[7] else 'pinned'} {r[8]} z{r[9]} {r[10]}")
    json.dump(out,open(f"rework/{tag}_pal.json","w"))
if not best or "why" in sys.argv:
    cl=collections.defaultdict(list)
    for g,m in mem.items(): cl[tuple(sh for sh in CAND if sh in m["ok"])].append(g)
    print("   members by the shapes that pass (lightest first):")
    for k,v in sorted(cl.items(),key=lambda kv:-props(kv[0][0])["kgm"] if kv[0] else 0):
        print(f"      {len(v):3d} members: {', '.join(k[:6])}{' ...' if len(k)>6 else ''}   e.g. {v[:4]}")
