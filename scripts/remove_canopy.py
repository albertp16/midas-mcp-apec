"""Geometry without the canopy: model json (with canopy) -> model json (no canopy).
Removes every beam of the canopy level (z = 2.70 m: W10X30 face beams, HSS frames, corner diagonals)
and the two Y-supports (PIPE100x6 stems and arms), then joins the building columns that were split
at the canopy level back into one member GF -> 2F, and drops the nodes left unused.
Usage: py remove_canopy.py <in.json> <out.json>"""
import json, sys, collections
src,dst=sys.argv[1],sys.argv[2]
M=json.load(open(src)); N={i+1:n for i,n in enumerate(M["nodes"])}; ZC=2700
keep=[]; removed=collections.Counter()
for m in M["members"]:
    a,b=N[m["na"]],N[m["nb"]]
    if m["sect"]=="PIPE100x6": removed["Y-support "+m["sect"]]+=1
    elif m["role"]=="BEAM" and abs(a[2]-ZC)<1 and abs(b[2]-ZC)<1: removed[m["sect"]]+=1
    else: keep.append(dict(m))
at=collections.defaultdict(list)
for m in keep: at[m["na"]].append(m); at[m["nb"]].append(m)
merged=0; left=[]
for n,ms in at.items():
    if abs(N[n][2]-ZC)>1: continue
    if len(ms)==2 and all(m["role"]=="COL" for m in ms) and ms[0]["sect"]==ms[1]["sect"] and ms[0].get("web")==ms[1].get("web"):
        lo,hi=sorted(ms,key=lambda m:min(N[m["na"]][2],N[m["nb"]][2]))
        lo["na"],lo["nb"]=(lo["na"] if lo["nb"]==n else lo["nb"]),(hi["nb"] if hi["na"]==n else hi["na"])
        keep=[m for m in keep if m is not hi]; merged+=1
    else: left.append((n,[round(v) for v in N[n]],[(m["role"],m["sect"]) for m in ms]))
used=sorted({m["na"] for m in keep}|{m["nb"] for m in keep}); new={o:i+1 for i,o in enumerate(used)}
nodes=[M["nodes"][o-1] for o in used]
for m in keep: m["na"],m["nb"]=new[m["na"]],new[m["nb"]]
bases=[i+1 for i,n in enumerate(nodes) if abs(n[2])<1]
json.dump({"nodes":nodes,"members":keep,"bases":bases,"levels":[z for z in M.get("levels",[]) if z!=ZC]},open(dst,"w"))
deg=collections.Counter(x for m in keep for x in (m["na"],m["nb"]))
print("removed:",dict(removed),"=",sum(removed.values()),"members")
print("columns joined across the canopy level:",merged,"| nodes still at 2.70 m:",left or "none")
print("result:",len(nodes),"nodes,",len(keep),"members",dict(collections.Counter(m["role"] for m in keep)),"| bases",len(bases),
      "| levels",sorted({round(n[2]) for n in nodes}),"| open ends above the base:",sum(1 for i,n in enumerate(nodes,1) if deg[i]==1 and n[2]>1))
print("sections in use:",sorted({m["sect"] for m in keep}))
