"""Springs in tension under the strength and the overstrength combinations (linear springs take tension; the soil cannot).
Usage: py rework/soil_uplift.py <tag>"""
import json, sys, collections
from midas import api
tag=sys.argv[1]; KS=9864.0
foot=json.load(open("rework/footings.json")); nodes=sorted({n for f in foot for n in f["nodes"]})
sp={int(k):v["ITEMS"][0]["SDR"][2] for k,v in api("GET","/db/NSPR")[1]["NSPR"].items()}
cases=[v["NAME"] for v in api("GET","/db/STLD")[1]["STLD"].values()]; D={}
for i in range(0,len(cases),6):
    arg={"TABLE_NAME":"T","TABLE_TYPE":"DISPLACEMENTG","UNIT":{"FORCE":"kN","DIST":"m"},"STYLES":{"FORMAT":"Scientific","PLACE":6},"COMPONENTS":["Node","Load","DZ"],
         "NODE_ELEMS":{"KEYS":nodes},"LOAD_CASE_NAMES":[c+"(ST)" for c in cases[i:i+6]]}
    t=api("POST","/post/TABLE",{"Argument":arg},timeout=600)[1]["T"]; H=t["HEAD"]; a,b,c=H.index("Node"),H.index("Load"),H.index("DZ")
    for r in t["DATA"]: D.setdefault(r[b].replace("(ST)",""),{})[int(r[a])]=float(r[c])
sets={"strength (LCOM-CONC, 111)":[v for v in api("GET","/db/LCOM-CONC")[1]["LCOM-CONC"].values() if v["ACTIVE"]=="STRENGTH"],
      "overstrength 203.5 (LCOM-GEN OM, 64)":[v for v in api("GET","/db/LCOM-GEN")[1]["LCOM-GEN"].values() if v["NAME"].startswith("OM")]}
for name,L in sets.items():
    worst=collections.defaultdict(lambda:(0.0,0.0,None,0.0)); ncomb=0; qmaxall=(0,None,None)
    for v in L:
        if any(x["ANAL"]!="ST" or x["LCNAME"] not in D for x in v["vCOMB"]): print("   skipped",v["NAME"]); continue
        q={n:-KS*sum(x["FACTOR"]*D[x["LCNAME"]][n] for x in v["vCOMB"]) for n in nodes}; hit=False
        for f in foot:
            ten=[n for n in f["nodes"] if q[n]<0]; frac=sum(sp[n] for n in ten)/sum(sp[n] for n in f["nodes"]); qm=min(q[n] for n in f["nodes"]); qx=max(q[n] for n in f["nodes"])
            T=sum(-q[n]*sp[n]/KS for n in ten)
            if qx>qmaxall[0]: qmaxall=(qx,f["id"],v["NAME"]+" "+v["DESC"])
            if ten: hit=True
            if frac>worst[f["id"]][0]: worst[f["id"]]=(frac,qm,v["NAME"]+" "+v["DESC"],T)
        ncomb+=hit
    print(f"[{tag}] {name}: combinations with a spring in tension {ncomb} of {len(L)}; largest pressure {qmaxall[0]:.0f} kPa at F{qmaxall[1]:02d} ({qmaxall[2]})")
    for f in foot:
        w=worst[f["id"]]
        if w[2]: print(f"   F{f['id']:02d} {f['x1']-f['x0']:.2f}x{f['y1']-f['y0']:.2f}: up to {100*w[0]:.0f} % of the base in tension, lowest {w[1]:.0f} kPa, tension held by the springs {w[3]:.0f} kN  ({w[2][:60]})")
