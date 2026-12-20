"""Checker-compatible NSCP D/L/E strength combos (verify tool implements only D,L,E)."""
from midas import api
import json
def C(*t): return [{"ANAL":"ST","LCNAME":n,"FACTOR":f} for n,f in t]
D=lambda f:[("DL",f),("SDL",f)]
api("DELETE","/db/LCOM-GEN")
combos={
 1:("1.4D",           C(*D(1.4))),
 2:("1.2D+1.6L",      C(*D(1.2),("LL",1.6))),
 3:("1.2D+1.0Ex+1.0L",C(*D(1.2),("Ex",1.0),("LL",1.0))),
 4:("1.2D-1.0Ex+1.0L",C(*D(1.2),("Ex",-1.0),("LL",1.0))),
 5:("1.2D+1.0Ey+1.0L",C(*D(1.2),("Ey",1.0),("LL",1.0))),
 6:("1.2D-1.0Ey+1.0L",C(*D(1.2),("Ey",-1.0),("LL",1.0))),
 7:("0.9D+1.0Ex",     C(*D(0.9),("Ex",1.0))),
 8:("0.9D-1.0Ex",     C(*D(0.9),("Ex",-1.0))),
 9:("0.9D+1.0Ey",     C(*D(0.9),("Ey",1.0))),
 10:("0.9D-1.0Ey",    C(*D(0.9),("Ey",-1.0))),
}
assign={str(i):{"NAME":nm,"KIND":"GEN","vCOMB":v} for i,(nm,v) in combos.items()}
s,d=api("PUT","/db/LCOM-GEN",{"Assign":assign})
g=api("GET","/db/LCOM-GEN")[1]
print("PUT",s,"count",len(g.get("LCOM-GEN",{})))
print([g["LCOM-GEN"][k]["NAME"] for k in sorted(g["LCOM-GEN"],key=int)])
