"""Earthquake terms of the load combinations for a smaller R: factor x (R of the static cases / R).  The static cases stay at R = 8
(/db/SEIS is not writable).  Usage: py rework/combo_R.py <Rx> <Ry>   rewrites LCOM-GEN, LCOM-STEEL, LCOM-CONC; run once per copy"""
import sys,json
from midas import api
fx,fy=8/float(sys.argv[1]),8/float(sys.argv[2])
for c in("LCOM-GEN","LCOM-STEEL","LCOM-CONC"):
    L=api("GET","/db/"+c)[1][c]; n=0; new={}
    assert not any("R7" in v["DESC"] or "R6" in v["DESC"] for v in L.values()),"already scaled"
    for k,v in L.items():
        hit=False
        for t in v["vCOMB"]:
            if t["LCNAME"] in("EXPE","EXNE"): t["FACTOR"]=round(t["FACTOR"]*fx,6); hit=True
            if t["LCNAME"] in("EYPE","EYNE"): t["FACTOR"]=round(t["FACTOR"]*fy,6); hit=True
        if hit: v["DESC"]=(v["DESC"]+f" R{sys.argv[1]}")[:80]; new[k]=v; n+=1
    r=api("PUT","/db/"+c,{"Assign":new},timeout=300); b=api("GET","/db/"+c)[1][c]
    ok=all(abs(x["FACTOR"]-y["FACTOR"])<1e-5 for k in new for x,y in zip(new[k]["vCOMB"],b[k]["vCOMB"])); print(c,"rewritten",n,"of",len(L),"| read back","ok" if ok and len(b)==len(L) else "DIFFERS "+str(r)[:200])
