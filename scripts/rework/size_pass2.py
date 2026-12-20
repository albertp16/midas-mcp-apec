"""Second sizing pass on an analysed, MIDAS-checked scheme: every beam member that still has room gets the next lighter
shape of its ladder whose predicted MIDAS ratio is <= target (prediction = MIDAS ratio x outside screen of the new shape /
of the present one, on the same forces; deflection scaled by Ix). X-direction moment-connected beams are left alone (the X
drift has no room), except the ones listed in FREE (shown not to move the governing drift). Carriers and W24x55 stay.
Usage: py rework/size_pass2.py <tag> [target]  -> rework/<tag>_pass2.json {element: SHAPE}; needs rework/groups_<tag>.json, frls_<tag>.json"""
import json, sys, os, collections
sys.path.insert(0,os.path.dirname(__file__))
from shapes import props
import screen as sc
tag=sys.argv[1]; TGT=float(sys.argv[2]) if len(sys.argv)>2 else 0.92
d=json.load(open(f"rework/{tag}_forces.json")); info=d["info"]; F=d["forces"]; G=json.load(open(f"rework/groups_{tag}.json")); FR=json.load(open(f"rework/frls_{tag}.json"))
scc={str(e["ELEM"]):e for e in json.load(open(f"rework/scc_{tag}.json"))["vELEM"]}
LAD={"W12X22":["W12X16"],"W16X26":["W12X16","W12X22"],"W18X35":["W12X22","W16X26"],"W21X44":["W16X26","W18X35"],
     "W18X60":["W18X35","W21X44","W18X50"],"W18X71":["W21X44","W18X50","W18X60"],"W21X55":["W21X44","W21X50"]}
FREE={"M58","M50"}
def fx(k,end):
    r=FR.get(k); return not (r and r["ITEMS"][0]["FLAG_I" if end==0 else "FLAG_J"][4]=="1")
def h1max(ks,sh):
    u=0; v=0
    for k in ks:
        inf=info[k]; lb=inf["Lb"] if inf["Lb"]<inf["Lm"]-1e-6 or len(ks)==1 else inf["L"]      # MIDAS: no LENG record = element length
        cap=sc.caps(sh,lb*1000,inf["Lm"]*1000)
        for lc,P,Vz,My,Mz in F.get(k,[]): u=max(u,sc.h1(P,My,Mz,cap)); v=max(v,abs(Vz)/cap[4])
    return u,v
out={}; rows=[]; kg=0
for g,ks in G.items():
    inf=info[ks[0]]; old=sc.shape_of(inf["name"])
    if inf["col"] or old not in LAD: continue
    a=info[ks[0]]["xy"]; b=info[ks[-1]]["xy"]; alongx=(max(a[2],b[2])-min(a[0],b[0]))>(max(a[3],b[3])-min(a[1],b[1])); mom=fx(ks[0],0) or fx(ks[-1],1)
    if alongx and mom and g not in FREE: continue
    m=[scc[k] for k in ks if k in scc]
    if not m: continue
    rat=max(e["RAT"] for e in m); dfl=max([abs(e["DEF"])/e["DEFA"] for e in m if e["DEFA"]] or [0]); u0,_=h1max(ks,old); pick=None
    for sh in LAD[old]:
        p=props(sh)
        if mom and inf["Lm"]/(p["d"]/1000)<7.5 and p["d"]>props(old)["d"]: continue
        u1,v1=h1max(ks,sh); pred=rat*u1/u0 if u0>0.02 else u1; dp=dfl*props(old)["Ix"]/p["Ix"]
        if pred<=TGT and dp<=0.95 and v1<=0.9: pick=(sh,pred,dp); break
    if pick:
        L=sum(info[k]["L"] for k in ks); dk=(props(pick[0])["kgm"]-props(old)["kgm"])*L; kg+=dk
        rows.append((old,pick[0],g,round(inf["Lm"],2),round(rat,2),round(pick[1],2),round(pick[2],2),"moment" if mom else "pinned","X" if alongx else "Y",inf["z"],round(dk)))
        for k in ks: out[k]=pick[0]
for r in sorted(rows,key=lambda r:(r[0],r[1],-r[4])): print(f"   {r[0]:7s} -> {r[1]:7s} {r[2]:6s} L {r[3]:5.2f} MIDAS {r[4]:.2f} -> pred {r[5]:.2f} defl {r[6]:.2f} {r[7]:6s} {r[8]} z{r[9]} {r[10]:+5d} kg")
print(f"   members {len(rows)}, {kg/1000:+.2f} t; by change:",dict(collections.Counter((r[0],r[1]) for r in rows)))
json.dump(out,open(f"rework/{tag}_pass2.json","w"))
