"""Load combinations on the basis of the calculation report (APEC-JB-Dumagette, Section "Load Combinations").
Two sets, kept apart on purpose:
  /db/LCOM-STEEL  (Steel Design tab) - the report's strength combinations "as applied" (Table
                  "Strength Design Load Combinations"), with E = rho*Eh + Ev, Ev = 0.5*Ca*I*D = 0.286D,
                  rho = 1.0, and the orthogonal effects of Table "Horizontal Earthquake Effect":
                  Eh = +/-(EXPE or EXNE) +/- 0.3(EYPE or EYNE), and Y primary likewise.
  /db/LCOM-GEN    (General tab) - the basic D/L/E set of NSCP 2015 Sec. 203.3.1 that apec-mcp-verify
                  implements (L1/L2): it reads only LCOM-GEN and marks Lr/W combinations unverifiable.
                  Also here, flagged SERVICE: the allowable stress design set of Table "Allowable Stress
                  Design Load Combinations" (203-8 to 203-15).
D = DL + SDL + WALL, L = LL + LLS, Lr = LR (WALLM is mass only). The wind combinations are written, but
WLX/WLY carry no load yet (/db/WIND rejects API writes in this build; the report has q_h as TBD).
Names are capped at 20 characters by MIDAS."""
import itertools
from midas import api
def C(*t): return [{"ANAL":"ST","LCNAME":n,"FACTOR":f} for n,f in t if abs(f)>1e-12]
D=lambda f:[("DL",f),("SDL",f),("WALL",f)]   # WALLM is mass only: in no combination
L=lambda f:[("LL",f),("LLS",f)]
X=("EXPE","EXNE"); Y=("EYPE","EYNE")

# ---- steel design set (report) ----
steel=[("1 1.4D",C(*D(1.4))),
       ("2 1.2D+1.6L+0.5Lr",C(*D(1.2),*L(1.6),("LR",0.5))),
       ("3 1.2D+1.6Lr+1.0L",C(*D(1.2),("LR",1.6),*L(1.0)))]
def eh():
    for prim,sec,tag in ((X,Y,"X"),(Y,X,"Y")):
        for a,b in itertools.product(prim,sec):
            for sa,sb in itertools.product((1,-1),(1,-1)):
                yield f"{'+' if sa>0 else '-'}{a}{'+' if sb>0 else '-'}.3{b}",[(a,1.0*sa),(b,0.3*sb)]
for nm,e in eh(): steel.append((f"5 {nm}",C(*D(1.486),*e,*L(1.0))))
for nm,e in eh(): steel.append((f"7a {nm}",C(*D(0.614),*e)))
for nm,e in eh(): steel.append((f"7b {nm}",C(*D(1.186),*e)))
# wind, both senses along X and Y (203-3 with W, 203-4, 203-6). WLX / WLY carry NO load until the wind
# is generated: until then these repeat the gravity part only.
W=[(f"{'+' if sg>0 else '-'}",w,sg) for w in ("WLX","WLY") for sg in (1,-1)]
for sn,w,sg in W: steel.append((f"3 1.2D+1.6Lr{sn}.5{w}",C(*D(1.2),("LR",1.6),(w,0.5*sg))))
for sn,w,sg in W: steel.append((f"4 1.2D{sn}{w}+L+.5Lr",C(*D(1.2),(w,1.0*sg),*L(1.0),("LR",0.5))))
for sn,w,sg in W: steel.append((f"6 0.9D{sn}{w}",C(*D(0.9),(w,1.0*sg))))
assert all(len(n)<=20 for n,_ in steel), [n for n,_ in steel if len(n)>20]
DESC={"1":"203-1: 1.4D","2":"203-2","3":"203-3","4":"203-4: 1.2D + 1.0W + 1.0L + 0.5Lr","5":"203-5: 1.486D + Eh + 1.0L (Ev = 0.286D)",
      "6":"203-6: 0.9D + 1.0W","7a":"203-7: 0.614D + Eh (Ev up)","7b":"203-7: 1.186D + Eh (Ev down)"}
recs=[(n,"STRENGTH",DESC[n.split()[0]],v) for n,v in steel]

# ---- allowable stress design set (report Table "Allowable Stress Design Load Combinations", Sec. 203.4):
# foundation bearing, stability and service-level checks. Ev = 0 in ASD (Sec. 208.6.1); Eh is one static
# case at a time, both senses (the 100 % + 30 % rule of the report is for Eq. 203-5 and 203-7).
# In the Steel Design tab as SERVICEABILITY: in General the 0.6D ones would count as strength
# combinations for apec-mcp-verify (L2 fail, and L1/L2 unverifiable through W).
E4=[(f"{'+' if sg>0 else '-'}{e}",e,sg) for e in X+Y for sg in (1,-1)]
asd=[("8 D","203-8: D",C(*D(1.0))),("9 D+L","203-9: D + L",C(*D(1.0),*L(1.0))),
     ("10 D+Lr","203-10: D + Lr",C(*D(1.0),("LR",1.0))),
     ("11 D+0.75(L+Lr)","203-11: D + 0.75(L + Lr)",C(*D(1.0),*L(0.75),("LR",0.75)))]
for sn,w,sg in W: asd.append((f"12 {sn}{w}",f"203-12: D {sn} 0.6{w}",C(*D(1.0),(w,0.6*sg))))
for nm,e,sg in E4: asd.append((f"12 {nm}",f"203-12: D {nm}/1.4",C(*D(1.0),(e,sg/1.4))))
for sn,w,sg in W: asd.append((f"13 {sn}{w}",f"203-13: D + 0.75(L + Lr {sn} 0.6{w})",C(*D(1.0),*L(0.75),("LR",0.75),(w,0.45*sg))))
for nm,e,sg in E4: asd.append((f"13 {nm}",f"203-13: D + 0.75(L + Lr {nm}/1.4)",C(*D(1.0),*L(0.75),("LR",0.75),(e,0.75*sg/1.4))))
for sn,w,sg in W: asd.append((f"14 {sn}{w}",f"203-14: 0.6D {sn} 0.6{w}",C(*D(0.6),(w,0.6*sg))))
for nm,e,sg in E4: asd.append((f"15 {nm}",f"203-15: 0.6D {nm}/1.4",C(*D(0.6),(e,sg/1.4))))
recs+=[(n,"SERVICE",d,v) for n,d,v in asd]
names=[r[0] for r in recs]; assert len(set(names))==len(names) and all(len(n)<=20 for n in names)
api("DELETE","/db/LCOM-STEEL")
s,d=api("PUT","/db/LCOM-STEEL",{"Assign":{str(i+1):{"NAME":n,"ACTIVE":act,"bCB":False,"iTYPE":0,"DESC":desc,"vCOMB":v} for i,(n,act,desc,v) in enumerate(recs)}})
g=api("GET","/db/LCOM-STEEL")[1].get("LCOM-STEEL",{})
import collections
print("LCOM-STEEL PUT",s,str(d)[:120] if isinstance(d,dict) and "error" in d else "ok","| stored",len(g),"of",len(recs),dict(collections.Counter(v["ACTIVE"] for v in g.values())))

# ---- verification set (apec-mcp-verify D/L/E) ----
gen=[("1.4D",C(*D(1.4))),("1.2D+1.6L",C(*D(1.2),*L(1.6)))]
for e in X+Y:
    for sg in (1,-1):
        gen.append((f"1.2D{'+' if sg>0 else '-'}{e}+1.0L",C(*D(1.2),(e,1.0*sg),*L(1.0))))
        gen.append((f"0.9D{'+' if sg>0 else '-'}{e}",C(*D(0.9),(e,1.0*sg))))
# the response-spectrum cases stand in for the static earthquake cases (report, Sec. "Load Cases", Dynamic)
RS=lambda n,f:[{"ANAL":"RS","LCNAME":n,"FACTOR":f}]
for e in ("RSX","RSY"):
    for sg in (1,-1):
        gen.append((f"1.2D{'+' if sg>0 else '-'}{e}+1.0L",C(*D(1.2),*L(1.0))+RS(e,1.0*sg)))
        gen.append((f"0.9D{'+' if sg>0 else '-'}{e}",C(*D(0.9))+RS(e,1.0*sg)))
# performance evaluation at the MCE (report Table "Nonlinear Load Combinations"): 1.0D + 1.0 L_exp +/- E_MCE,
# L_exp = 25 % of the live load. Dead factor 1.0 -> not a strength combination for the checker.
for e in ("RSX-MCE","RSY-MCE"):
    for sg in (1,-1): gen.append((f"D+.25L{'+' if sg>0 else '-'}{e}",C(*D(1.0),*L(0.25))+RS(e,1.0*sg)))
assert all(len(n)<=20 for n,_ in gen)
api("DELETE","/db/LCOM-GEN")
s,d=api("PUT","/db/LCOM-GEN",{"Assign":{str(i+1):{"NAME":n,"KIND":"GEN","vCOMB":v} for i,(n,v) in enumerate(gen)}})
g=api("GET","/db/LCOM-GEN")[1]
print("LCOM-GEN  PUT",s,str(d)[:120] if isinstance(d,dict) and "error" in d else "ok","| stored",len(g.get("LCOM-GEN",{})),"of",len(gen))
