"""Soil pressure under every footing of the model open in MIDAS, from the vertical springs (q = ks x settlement,
ks uniform), for the model's service combinations (NSCP 2015 203-8 to 203-15, LCOM-CONC 'SERVICE') and for the
alternate basic set 203-16 / 203-18 built here by superposition of the load cases (the P-delta stiffness is that of
one fixed combination, so the cases superpose). Usage: py rework/soil_pressure.py <tag>"""
import json, sys, collections, re
from midas import api
tag=sys.argv[1]; QA=123.0
foot=json.load(open("rework/footings.json")); sp={int(k):v["ITEMS"][0]["SDR"][2] for k,v in api("GET","/db/NSPR")[1]["NSPR"].items()}
nodes=sorted({n for f in foot for n in f["nodes"]})
cases=[v["NAME"] for v in api("GET","/db/STLD")[1]["STLD"].values()]
def dz(names,suffix):
    out={}
    for i in range(0,len(names),6):
        arg={"TABLE_NAME":"T","TABLE_TYPE":"DISPLACEMENTG","UNIT":{"FORCE":"kN","DIST":"m"},"STYLES":{"FORMAT":"Scientific","PLACE":6},
             "COMPONENTS":["Node","Load","DZ"],"NODE_ELEMS":{"KEYS":nodes},"LOAD_CASE_NAMES":[c+suffix for c in names[i:i+6]]}
        t=api("POST","/post/TABLE",{"Argument":arg},timeout=600)[1]["T"]; H=t["HEAD"]; a,b,c=H.index("Node"),H.index("Load"),H.index("DZ")
        for r in t["DATA"]: out.setdefault(r[b].replace(suffix,""),{})[int(r[a])]=float(r[c])
    return out
D=dz(cases,"(ST)"); print(f"[{tag}] load cases read: {len(D)} of {len(cases)}; footing nodes {len(nodes)}")
# equilibrium per case: sum of spring forces
tot={c:-sum(sp[n]*D[c][n] for n in nodes) for c in D}; print("   sum of spring reactions by case (kN, + = soil pushes up):",{c:round(v,1) for c,v in tot.items() if abs(v)>0.5})
L=api("GET","/db/LCOM-CONC")[1]["LCOM-CONC"]; combos=[]
for v in L.values():
    if v["ACTIVE"]=="SERVICE": combos.append((v["NAME"],v["DESC"],[(x["LCNAME"],x["FACTOR"]) for x in v["vCOMB"]]))
# alternate basic: 203-16 D + L + Lr ; 203-18 D + L + E/1.4 (E terms as in the model's 203-12 combinations)
Dset=[("DL",1),("SDL",1),("WALL",1),("FDN",1),("SOIL",1),("WALLG",1)]; Lset=[("LL",1),("LLS",1)]
combos.append(("aS016","203-16 D + L + Lr (alternate)",Dset+Lset+[("LR",1)]))
for nm,desc,terms in list(combos):
    if desc.startswith("203-12"): combos.append(("a"+nm[1:],desc.replace("203-12 D","203-18 D + L")+" (alternate)",Dset+Lset+[(c,f) for c,f in terms if c.startswith("E")]))
def q_of(terms): 
    return {n:-9864.0*sum(f*D[c][n] for c,f in terms) for n in nodes}   # kPa (ks = 9864 kN/m3 on every node)
ks_chk=sum(sp[n] for n in nodes)/sum(f["area"] for f in foot); assert abs(ks_chk-9864)<2, ks_chk
# check the superposition against MIDAS's own combination
chk=combos[50]; m=dz([chk[0]],"(CBC)")[chk[0]]; mine=q_of(chk[2]); err=max(abs(-9864*m[n]-mine[n]) for n in nodes); print(f"   superposition check on {chk[0]} '{chk[1]}': largest difference {err:.3f} kPa")
grp=lambda desc: desc.split(" ")[0]
res=collections.defaultdict(dict)   # footing -> group -> (qmax, qmin, qavg, combo)
for nm,desc,terms in combos:
    q=q_of(terms); g=grp(desc)
    for f in foot:
        qs=[q[n] for n in f["nodes"]]; F=sum(sp[n]*q[n]/9864.0 for n in f["nodes"]); r=res[f["id"]].get(g)
        if r is None: r=res[f["id"]][g]=dict(qmax=-1e9,qmin=1e9,qavg=-1e9,cmax=None,cmin=None)
        if max(qs)>r["qmax"]: r["qmax"]=max(qs); r["cmax"]=nm+" "+desc
        if min(qs)<r["qmin"]: r["qmin"]=min(qs); r["cmin"]=nm+" "+desc
        r["qavg"]=max(r["qavg"],F/f["area"])
groups=["203-8","203-9","203-10","203-11","203-12","203-13","203-15","203-16","203-18"]
print(f"[{tag}] soil pressure by footing (kPa): peak node pressure / footing average, by combination group; with the water at -1.30 (buoyant weights)")
print("   footing  size            "+"  ".join(f"{g:>13s}" for g in groups)+"   min 203-15")
worst=collections.defaultdict(lambda:(0,None))
for f in foot:
    r=res[f["id"]]; row=[]
    for g in groups:
        row.append(f"{r[g]['qmax']:6.1f}/{r[g]['qavg']:6.1f}")
        if r[g]["qmax"]>worst[g][0]: worst[g]=(r[g]["qmax"],f["id"],r[g]["cmax"],r[g]["qavg"])
    print(f"   F{f['id']:02d} {f['x1']-f['x0']:.2f}x{f['y1']-f['y0']:.2f} at ({(f['x0']+f['x1'])/2:5.2f},{(f['y0']+f['y1'])/2:5.2f}) "+"  ".join(row)+f"   {r['203-15']['qmin']:6.1f}")
print(f"[{tag}] worst peak pressure by group (limit {QA:.0f} kPa; {QA*4/3:.0f} with the one-third increase):")
for g in groups: print(f"   {g:7s} {worst[g][0]:6.1f} kPa peak ({worst[g][3]:.1f} average) at F{worst[g][1]:02d}  {worst[g][2]}")
mn=min((res[f['id']][g]['qmin'],f['id'],g,res[f['id']][g]['cmin']) for f in foot for g in groups)
print(f"[{tag}] lowest node pressure anywhere: {mn[0]:.1f} kPa at F{mn[1]:02d} in {mn[3]}  ->  {'TENSION in the springs (uplift not modelled)' if mn[0]<0 else 'no spring in tension'}")
neg=sum(1 for f in foot for g in groups if res[f['id']][g]['qmin']<0); print(f"   footing x group cases with a node in tension: {neg}")
json.dump({"res":res,"worst":{g:worst[g] for g in groups},"min":mn},open(f"rework/{tag}_soil.json","w"))
