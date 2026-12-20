"""Second step on combinations already written for R = a in both directions: EX terms x a/Rx, EY terms x a/Ry. py rework/combo_XY.py <a> <Rx> <Ry>"""
import sys
from midas import api
a,rx,ry=map(float,sys.argv[1:4]); tag=f"R{a:g}"; names=set()
for c in("LCOM-GEN","LCOM-STEEL","LCOM-CONC"):
    L=api("GET","/db/"+c)[1][c]; new={}
    for k,v in L.items():
        hit=False
        for t in v["vCOMB"]:
            names.add(t["LCNAME"])
            if t["LCNAME"][:2]=="EX": t["FACTOR"]=round(t["FACTOR"]*a/rx,6); hit=True
            if t["LCNAME"][:2]=="EY": t["FACTOR"]=round(t["FACTOR"]*a/ry,6); hit=True
        if hit: assert v["DESC"].endswith(tag),v["DESC"]; v["DESC"]=v["DESC"][:-len(tag)]+f"RX{rx:g} RY{ry:g}"; new[k]=v
    r=api("PUT","/db/"+c,{"Assign":new},timeout=300); b=api("GET","/db/"+c)[1][c]
    print(c,len(new),"of",len(L),"ok" if len(b)==len(L) and all(abs(x["FACTOR"]-y["FACTOR"])<1e-5 for k in new for x,y in zip(new[k]["vCOMB"],b[k]["vCOMB"])) else str(r)[:200])
print(sorted(names))
