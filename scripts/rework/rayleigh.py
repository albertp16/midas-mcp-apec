"""Period by NSCP 2015 Eq. 208-14 (Rayleigh) from the model's own static seismic forces and displacements, and the
drift-force factor of Sec. 208.6.5.2 (period without the 30/40 % cap; plateau up to Ts = Cv / 2.5 Ca).
Usage: py rework/rayleigh.py <tag>"""
import json, sys, math
from midas import api
tag=sys.argv[1]; CA,CV=0.572,1.024; TS=CV/(2.5*CA)
N={int(k):(v["X"],v["Y"],v["Z"]) for k,v in api("GET","/db/NODE")[1]["NODE"].items()}
E=api("GET","/db/ELEM")[1]["ELEM"]; S={int(k):v["SECT_NAME"] for k,v in api("GET","/db/SECT")[1]["SECT"].items()}
tops={3.95:set(),7.95:set()}
for e in E.values():
    if e["TYPE"]=="BEAM" and S[e["SECT"]].endswith("_col"):
        for n in e["NODE"][:2]:
            for z in tops:
                if abs(N[n][2]-z)<0.01: tops[z].add(n)
keys=sorted(tops[3.95]|tops[7.95])
def disp(lc):
    arg={"TABLE_NAME":"T","TABLE_TYPE":"DISPLACEMENTG","UNIT":{"FORCE":"kN","DIST":"m"},"STYLES":{"FORMAT":"Fixed","PLACE":6},
         "COMPONENTS":["Node","Load","DX","DY"],"NODE_ELEMS":{"KEYS":keys},"LOAD_CASE_NAMES":[lc+"(ST)"]}
    t=api("POST","/post/TABLE",{"Argument":arg},timeout=300)[1]["T"]; H=t["HEAD"]
    return {int(r[H.index("Node")]):(float(r[H.index("DX")]),float(r[H.index("DY")])) for r in t["DATA"]}
se=api("GET","/db/SEIS")[1]["SEIS"]; out={}
for d,i,cases in (("X",0,("EXPE","EXNE")),("Y",1,("EYPE","EYNE"))):
    prof=None
    for r in se.values():
        p=r["PROFILE"].get(f"ALONG_{d}_PROFILE")
        if p and any(x["STORY_FORCE"]>0 for x in p): prof={x["STORY_NAME"]:x for x in p}
    D=[disp(c) for c in cases]
    dl={z:sum(abs(sum(dd[n][i] for dd in D)/len(D)) for n in ns)/len(ns) for z,ns in tops.items()}
    w={3.95:prof["2F"]["STORY_WEIGHT"],7.95:prof["Roof"]["STORY_WEIGHT"]}; f={3.95:prof["2F"]["STORY_FORCE"],7.95:prof["Roof"]["STORY_FORCE"]}
    T=2*math.pi*math.sqrt(sum(w[z]*dl[z]**2 for z in dl)/(9.806*sum(f[z]*dl[z] for z in dl))); k=min(1,TS/T)
    out[d]=dict(T=T,factor=k,d2F=dl[3.95],dRoof=dl[7.95])
    print(f"[{tag}] {d}: mean elastic displacement 2F {dl[3.95]*1000:.1f} mm, roof {dl[7.95]*1000:.1f} mm; Rayleigh T = {T:.2f} s; drift-force factor min(1, Ts/T) = {k:.2f} (Ts {TS:.3f} s)")
json.dump(out,open(f"rework/{tag}_period.json","w"))
