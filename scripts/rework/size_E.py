"""Lighter scheme on D+A's pattern: for every steel beam member of the analysed scheme, the lightest shape of its ladder whose
predicted MIDAS ratio passes. Prediction = MIDAS steel-code-check ratio of the present shape x (screen H1 of the new shape /
screen H1 of the present shape) on the same forces; deflection scaled by Ix. D+A's shapes (W21x44, W14x26, W12x22, W12x16)
come first at equal weight. Columns are not touched here; the frame beams were then stiffened and three columns
trimmed by hand (scheme_E_assign.json is the scheme as built).
Usage: py rework/size_E.py <forces tag> <scc json> [target]   -> rework/E_assign.json {element: SHAPE}"""
import json, sys, os, collections
sys.path.insert(0,os.path.dirname(__file__))
from shapes import props
import screen as sc
tag,sccf=sys.argv[1],sys.argv[2]; TGT=float(sys.argv[3]) if len(sys.argv)>3 else 0.92
d=json.load(open(f"rework/{tag}_forces.json")); info=d["info"]; F=d["forces"]
scc={str(e["ELEM"]):e for e in json.load(open(sccf))["vELEM"]}
if not (os.path.exists("rework/groups_D.json") and os.path.exists("rework/frls_D.json")):      # design members and end releases of the open model
    from midas import api
    json.dump(api("GET","/db/FRLS")[1]["FRLS"],open("rework/frls_D.json","w")); mem={}
    for mk,v in api("GET","/db/MEMB")[1]["MEMB"].items():
        for e in v["AELEM"]:
            if str(e) in info: mem[str(e)]="M"+mk
    gr=collections.defaultdict(list)
    for k in info: gr[mem.get(k,"E"+k)].append(k)
    json.dump(gr,open("rework/groups_D.json","w"))
groups=json.load(open("rework/groups_D.json")); FR=json.load(open("rework/frls_D.json"))
LAD={"W16X26":["W12X16","W12X22","W16X26"],
     "W18X35":["W12X16","W12X22","W16X26","W18X35"],
     "W18X60":["W21X44","W21X50","W21X55","W18X60"],
     "W18X71":["W21X44","W21X50","W21X55","W18X60","W21X62","W18X71"],
     "W24X117":["W21X44","W21X50","W21X62","W24X76","W24X84","W24X94","W24X104","W24X117"],
     "W24X146":["W24X104","W24X117","W24X131","W24X146"],
     "W24X192":["W24X117","W24X131","W24X146","W24X162","W24X176","W24X192"]}
def fixed_end(ks):
    def f(k,end):
        r=FR.get(k); return not (r and r["ITEMS"][0]["FLAG_I" if end==0 else "FLAG_J"][4]=="1")
    return f(ks[0],0) or f(ks[-1],1)
def h1max(ks,sh):
    u=0; v=0
    for k in ks:
        inf=info[k]; cap=sc.caps(sh,inf["Lb"]*1000,inf["Lm"]*1000)
        for lc,P,Vz,My,Mz in F.get(k,[]):
            u=max(u,sc.h1(P,My,Mz,cap)); v=max(v,abs(Vz)/cap[4])
    return u,v
out={}; rows=[]; kg0=kg1=0
for g,ks in groups.items():
    inf=info[ks[0]]; old=sc.shape_of(inf["name"])
    if inf["col"] or old not in LAD: continue
    m=[scc[k] for k in ks if k in scc]; rat=max(e["RAT"] for e in m); dfl=max([abs(e["DEF"])/e["DEFA"] for e in m if e["DEFA"]] or [0])
    u0,v0=h1max(ks,old); Lm=inf["Lm"]; fx=fixed_end(ks); pick=old; why=""
    for sh in LAD[old]:
        if sh==old: break
        p=props(sh)
        if fx and Lm/(p["d"]/1000)<7.5 and p["d"]>props(old)["d"]: continue          # moment-connected and too short for the deeper shape
        u1,v1=h1max(ks,sh); pred=rat*u1/u0 if u0>0.02 else u1; dp=dfl*props(old)["Ix"]/p["Ix"]
        if pred<=TGT and dp<=0.95 and v1<=0.9: pick=sh; why=f"pred {pred:.2f} defl {dp:.2f}"; break
    L=sum(info[k]["L"] for k in ks); kg0+=props(old)["kgm"]*L; kg1+=props(pick)["kgm"]*L
    rows.append((old,pick,g,round(Lm,2),round(rat,2),round(dfl,2),"moment" if fx else "pinned",why,inf["xy"],inf["z"]))
    if pick!=old:
        for k in ks: out[k]=pick
for r in sorted(rows,key=lambda r:(r[0],r[1],-r[4])): print(f"   {r[0]:8s} -> {r[1]:8s} {r[2]:6s} L {r[3]:5.2f} MIDAS {r[4]:.2f} defl {r[5]:.2f} {r[6]:6s} {r[7]:22s} at {r[8]} z{r[9]}")
c=collections.Counter((r[0],r[1]) for r in rows); print("   changes:",{f"{a}->{b}":n for (a,b),n in c.items() if a!=b})
print(f"   beam members considered: {kg0/1000:.2f} t -> {kg1/1000:.2f} t ({(kg1-kg0)/1000:+.2f} t)")
json.dump(out,open("rework/E_assign.json","w"))
