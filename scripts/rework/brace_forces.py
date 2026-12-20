"""Axial force in each brace (static cases), share of the storey shear, and the code checks that do not need R.  py rework/brace_forces.py <tag>"""
import json,sys,math
from midas import api
tag=sys.argv[1]; B=json.load(open(f"rework/braces_{tag}.json")); LC=["DL","SDL","WALL","LL","LLS","LR","EXPE","EXNE","EYPE","EYNE"]
t=api("POST","/post/TABLE",{"Argument":{"TABLE_NAME":"T","TABLE_TYPE":"TRUSSFORCE","UNIT":{"FORCE":"kN","DIST":"m"},"STYLES":{"FORMAT":"Fixed","PLACE":2},"NODE_ELEMS":{"KEYS":[int(k) for k in B]},"LOAD_CASE_NAMES":[c+"(ST)" for c in LC]}},timeout=300)[1]
t=t.get("T",t); H=t["HEAD"]; F={}
for r in t["DATA"]: F.setdefault(str(r[H.index("Elem")]),{})[r[H.index("Load")].replace("(ST)","")]=float(r[H.index("Force-I")])
json.dump(F,open(f"rework/{tag}_brace.json","w")); print("   "+" "*18+"".join(f"{c:>8}" for c in LC))
for k,v in B.items(): print(f"   {k} {v['name']:13}"+"".join(f"{F[k].get(c,0):8.0f}" for c in LC))
for d,cs in (("Y",("EYPE","EYNE")),("X",("EXPE","EXNE"))):
    i=1 if d=="Y" else 0
    for c in cs:
        for st,z in(("GF",0),("2F",3.95)):
            q=sum(abs(F[k][c])*abs(v["p"][1][i]-v["p"][0][i])/v["L"] for k,v in B.items() if abs(v["p"][0][2]-z)<.01); print(f"   {c} {st}: braces take {q:.0f} kN",end=" |")
    print()
