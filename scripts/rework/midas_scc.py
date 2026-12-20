"""MIDAS Gen NX's own steel code check (AISC LRFD, as set in the model) through the API, by member:
POST /post/STEELCODECHECK {"Argument": {}} -> vSECT / vELEM with RAT (combined strength ratio), SLN (slenderness ratio),
DEF / DEFA (deflection and its allowable). Usage: py rework/midas_scc.py <tag>   -> rework/scc_<tag>.json"""
import json, sys, time, collections
from midas import api
tag=sys.argv[1]; t=time.time(); s,d=api("POST","/post/STEELCODECHECK",{"Argument":{}},timeout=1800)
assert isinstance(d,dict) and "vELEM" in d,str(d)[:300]
json.dump(d,open(f"rework/scc_{tag}.json","w")); S=api("GET","/db/SECT")[1]["SECT"]; E=api("GET","/db/ELEM")[1]["ELEM"]; N=api("GET","/db/NODE")[1]["NODE"]
nm=lambda e: S[str(E[str(e)]["SECT"])]["SECT_NAME"]
def at(e):
    a,b=(N[str(n)] for n in E[str(e)]["NODE"][:2]); return f"({a['X']:.2f},{a['Y']:.2f})-({b['X']:.2f},{b['Y']:.2f}) z{max(a['Z'],b['Z']):.2f}"
print(f"[{tag}] MIDAS steel code check: {len(d['vELEM'])} members, {round(time.time()-t)} s")
by=collections.defaultdict(list)
for e in d["vELEM"]: by[nm(e["ELEM"])].append(e)
for n in sorted(by):
    L=by[n]; w=max(L,key=lambda e:e["RAT"]); dd=[abs(e["DEF"])/e["DEFA"] for e in L if e["DEFA"]]
    print(f"   {n:13s} members {len(L):3d}  ratio max {w['RAT']:.2f} (elem {w['ELEM']})  over 1.0: {sum(1 for e in L if e['RAT']>1.0)}  slenderness max {max(e['SLN'] for e in L):.2f}  deflection max {max(dd) if dd else 0:.2f}")
bad=[e for e in d["vELEM"] if e["RAT"]>1.0]; print(f"   members over 1.0 in strength: {len(bad)}")
for e in sorted(bad,key=lambda e:-e["RAT"]): print(f"      elem {e['ELEM']} {nm(e['ELEM'])} {e['RAT']:.2f} at {at(e['ELEM'])}")
sl=[e for e in d["vELEM"] if e["SLN"]>1.0]; print("   slenderness over 1.0:",[(e["ELEM"],nm(e["ELEM"]),round(e["SLN"],2),at(e["ELEM"])) for e in sl])
df=[e for e in d["vELEM"] if e["DEFA"] and abs(e["DEF"])>e["DEFA"]]; print(f"   deflection over the allowable: {len(df)}")
for e in sorted(df,key=lambda e:-abs(e["DEF"])/e["DEFA"]): print(f"      elem {e['ELEM']} {nm(e['ELEM'])} {abs(e['DEF'])*1000:.1f} / {e['DEFA']*1000:.1f} mm at {at(e['ELEM'])}")
