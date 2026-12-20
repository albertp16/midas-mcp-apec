"""moment-connected beam ends at columns, per joint. py rework/momends.py <tag>"""
import json,sys,collections
sys.path.insert(0,"rework"); import screen as sc
t=sys.argv[1]; d=json.load(open(f"rework/{t}_forces.json"))["info"]; FR=json.load(open(f"rework/frls_{t}.json"))
rel=lambda k,e: bool(FR.get(k)) and FR[k]["ITEMS"][0]["FLAG_I" if e==0 else "FLAG_J"][4]=="1"
cn=collections.defaultdict(list)
for k,v in d.items():
    if v["col"]:
        for n in v["nodes"]: cn[n].append((k,v["name"],v["ang"]))
for z in(3.95,7.95):
    print("== level",z)
    for n,c in sorted(cn.items(),key=lambda q:(d[q[1][0][0]]["xy"][1],d[q[1][0][0]]["xy"][0])):
        B=[]
        for k,v in d.items():
            if v["col"] or n not in v["nodes"] or abs(v["z"]-z)>.01: continue
            e=v["nodes"].index(n); x0,y0,x1,y1=v["xy"]; dr="X" if x1-x0>y1-y0 else "Y"; B.append(f"{dr}:{k} {v['name']} {'pin' if rel(k,e) else 'MOM'}")
        if B: print("  ",d[c[0][0]]["xy"][:2],"depth along","X" if abs(c[0][2])<1 else "Y",len(c),"col |"," ; ".join(sorted(B)))
