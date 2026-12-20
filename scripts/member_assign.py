"""Design member assignment (/db/MEMB) from support-to-support chains.
Rule (APEC, user-instructed 2026-12-04: "after column and middle of the beam"):
  a design member is a run of collinear elements of the SAME section that ends
  - at a column (beam members never run through a column node), and
  - where the beam lands on the middle of a supporting beam: another beam line passes THROUGH the node
    (elements on both sides) and is at least as deep. A beam that only frames INTO ours (T-stem) is a
    brace point, not a support: ours stays continuous.
  Columns: run between story levels (2F 3.45, roof 5.45); the canopy (2.70) and Y-support (0.60) splits
  stay inside the member.
Schema: PUT /db/MEMB {"Assign":{"<id>":{"AELEM":[elem ids in order],"bREVERSE":false}}}.
Usage: py member_assign.py [--dry]"""
import json, sys, math, collections
from midas import api
M=json.load(open("model_v5.json")); N={i+1:n for i,n in enumerate(M["nodes"])}
E={k:m for k,m in enumerate(M["members"],1)}
DEPTH={"W21X55":528,"W14X43":347,"W12X30":313,"W6X20":157,"W8X40":210,"W18X71":469,"W21X93":549,
       "BU675x200":675,"BU635X250":635,"SHS100X100X5":100,"W24X62":602,"W18X40":455,"W8X58":222,
       "W21X101":543,"W21X122":554,"W24X103":623,"BU650x250":650,"W10X30":266,"HSS175x100x3":175,
       "HSS150x100x3":150,"PIPE100x6":114}
STORY_Z=(3450,5450)
at=collections.defaultdict(list)
for k,m in E.items(): at[m["na"]].append(k); at[m["nb"]].append(k)
def other(e,n): return E[e]["nb"] if E[e]["na"]==n else E[e]["na"]
def unit(e,n):   # direction leaving node n along element e
    a,b=N[n],N[other(e,n)]; d=[b[i]-a[i] for i in range(3)]; L=math.sqrt(sum(c*c for c in d)); return [c/L for c in d]
def collinear_next(e,n):
    """element continuing e straight through node n (opposite direction, same role), else None"""
    u=unit(e,n)
    for f in at[n]:
        if f!=e and E[f]["role"]==E[e]["role"]:
            v=unit(f,n)
            if sum(u[i]*v[i] for i in range(3))<-0.9999: return f
    return None
def breaks(e,f,n):
    """True if the member must end at node n between collinear elements e and f"""
    if E[e]["sect"]!=E[f]["sect"]: return True
    others=[g for g in at[n] if g not in (e,f)]
    if E[e]["role"]=="COL":
        return any(abs(N[n][2]-z)<1 for z in STORY_Z)
    if any(E[g]["role"]=="COL" for g in others): return True                  # "after column"
    for g in others:                                                           # "middle of the beam"
        if E[g]["role"]!="BEAM": continue
        h=collinear_next(g,n)
        if h is not None and h in others and DEPTH[E[g]["sect"]]>=DEPTH[E[e]["sect"]]: return True
    return False
seen=set(); chains=[]
for k in E:
    if k in seen: continue
    # walk back to the start of this chain, then forward
    e,n=k,E[k]["na"]
    while True:
        f=collinear_next(e,n)
        if f is None or breaks(e,f,n): break
        n=other(f,n); e=f
    start=e; n=other(e,n) if e!=k or True else None
    # forward walk from 'start' leaving the end that is the chain start
    ch=[start]; seen.add(start)
    s_node=n if False else None
    # determine the far end of start (the node not at the chain beginning)
    e=start
    # chain beginning node: the end of 'start' whose continuation breaks or is absent
    ends=[E[e]["na"],E[e]["nb"]]
    beg=None
    for nd in ends:
        f=collinear_next(e,nd)
        if f is None or breaks(e,f,nd): beg=nd; break
    n=other(e,beg)
    while True:
        f=collinear_next(e,n)
        if f is None or breaks(e,f,n) or f in seen: break
        ch.append(f); seen.add(f); n=other(f,n); e=f
    chains.append(ch)
multi=[c for c in chains if len(c)>1]
cnt=collections.Counter((E[c[0]]["role"],E[c[0]]["sect"]) for c in multi)
print(f"elements {len(E)} -> {len(chains)} design members ({len(multi)} multi-element, "
      f"{sum(len(c) for c in multi)} elements grouped)")
for (r,s),n in sorted(cnt.items()): print(f"  {r:4s} {s:14s} {n}")
json.dump(multi,open("memb_rule.json","w"))
if "--dry" in sys.argv: sys.exit()
api("DELETE","/db/MEMB")
rec={str(i+1):{"AELEM":c,"bREVERSE":False} for i,c in enumerate(multi)}
s,d=api("PUT","/db/MEMB",{"Assign":rec})
g=api("GET","/db/MEMB")[1]
print("PUT",s,str(d)[:120] if isinstance(d,dict) and "error" in d else "ok","| stored:",len(g.get("MEMB",{})) if isinstance(g,dict) else g)
