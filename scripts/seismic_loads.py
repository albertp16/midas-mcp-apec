"""Seismic loads on the basis of the calculation report (APEC-JB-Dumagette, Section "Seismic Load"):
Zone 4, S_D, Type B source at 1.5 km: Na 1.3, Nv 1.6, Ca 0.572, Cv 1.024, I 1.0, R 8.0 (steel SMRF).
  1. Static (NSCP 2015 Sec. 208.5.2), cases EXPE / EXNE / EYPE / EYNE. /db/SEIS rejects every write in
     this build ("Wrong Field", like /db/STOR), so the story forces are computed here and applied as
     nodal loads on the rigid diaphragms: F at the story centre of mass shifted +/- 5 % of the plan
     dimension (Sec. 208.5.6), as F + Mz at the diaphragm node nearest the centre of mass.
  2. Response spectrum functions (/db/SPFC): NSCP2015-DBE (Fig. 208-3) and NSCP2015-MCE = 1.5 x DBE
     (report Section "MCE Response Spectrum").
  3. Response spectrum cases (/db/SPLC): RSX, RSY (DBE, scale I/R, rescaled to the static base shear by
     rs_scale.py after an analysis, Sec. 208.5.3.5.4) and RSX-MCE, RSY-MCE (elastic, scale 1.0).
Run after build_loads.py and floor_loads.py.   Usage: py seismic_loads.py"""
import json, math, collections
from midas import api
from panels import N, E
CA,CV,I,R=0.572,1.024,1.0,8.0
CT=0.0853                       # steel moment-resisting frame, Sec. 208.5.2.2 Method A
G=9.806
STORIES={"2F":3450,"Roof":5450}

def put(path,assign,label):
    s,d=api("PUT",path,{"Assign":assign})
    ok=s==200 and not (isinstance(d,dict) and "error" in d)
    print(f"  {('OK ' if ok else 'ERR')} {label:26s} {s}"+("" if ok else f" {str(d)[:160]}")); return ok

# ---------- seismic weight by story: self-weight + DL slabs + SDL + 0.25 LLS + 0.5 WALL + WALLM ----------
def sect_area(s):
    v=s["SECT_BEFORE"]["SECT_I"]["vSIZE"]; sh=s["SECT_BEFORE"]["SHAPE"]
    if sh=="H": return 2*v[1]*v[3]+(v[0]-2*v[3])*v[2]
    if sh=="B": return 2*v[1]*v[3]+2*(v[0]-2*v[3])*v[2]
    if sh=="P": return math.pi*(v[0]-v[1])*v[1]
    raise ValueError(sh)
SECT={v["SECT_NAME"]:sect_area(v) for v in api("GET","/db/SECT")[1]["SECT"].values()}
pts=[]                          # (x, y, z, weight kN)
for k,m in E.items():
    a,b=N[m["na"]],N[m["nb"]]; w=SECT[m["sect"]]*math.dist(a,b)/1000*76.98
    pts.append((a[0],a[1],a[2],w/2)); pts.append((b[0],b[1],b[2],w/2))
FACT={"DL":1.0,"SDL":1.0,"LLS":0.25,"WALL":0.5,"WALLM":1.0}   # as LTOM in build_loads.py
FBLD={v["NAME"]:sum(-i["FLOOR_LOAD"]*FACT.get(i["LCNAME"],0) for i in v["ITEM"]) for v in api("GET","/db/FBLD")[1]["FBLD"].values()}
for r in api("GET","/db/FBLA")[1]["FBLA"].values():
    P=[N[n] for n in r["NODES"]]; A=0;cx=0;cy=0
    for i in range(len(P)):
        x0,y0=P[i][0],P[i][1]; x1,y1=P[(i+1)%len(P)][0],P[(i+1)%len(P)][1]; c=x0*y1-x1*y0; A+=c; cx+=(x0+x1)*c; cy+=(y0+y1)*c
    A/=2; pts.append((cx/(6*A),cy/(6*A),P[0][2],abs(A)/1e6*FBLD[r["FLOOR_LOAD_TYPE_NAME"]]))
for k,v in api("GET","/db/BMLD")[1].get("BMLD",{}).items():
    a,b=N[E[int(k)]["na"]],N[E[int(k)]["nb"]]; L=math.dist(a,b)/1000
    for it in v["ITEMS"]:
        f=FACT.get(it["LCNAME"],0)
        if not f: continue
        t=(it["D"][0]+it["D"][1])/2
        pts.append((a[0]+t*(b[0]-a[0]),a[1]+t*(b[1]-a[1]),a[2]+t*(b[2]-a[2]),-it["P"][0]*L*(it["D"][1]-it["D"][0])*f))
CN=api("GET","/db/CNLD")[1].get("CNLD",{})
for k,v in CN.items():
    for it in v["ITEMS"]:
        f=FACT.get(it["LCNAME"],0)
        if f: pts.append((N[int(k)][0],N[int(k)][1],N[int(k)][2],-it["FZ"]*f))
def story_of(z): return None if z<1 else ("Roof" if z>(STORIES["2F"]+STORIES["Roof"])/2 else "2F")
W=collections.defaultdict(float); MX=collections.defaultdict(float); MY=collections.defaultdict(float)
for x,y,z,w in pts:
    s=story_of(z)
    if s: W[s]+=w; MX[s]+=w*x; MY[s]+=w*y
Wtot=sum(W.values()); Wbase=sum(w for x,y,z,w in pts if z<1)
CM={s:(MX[s]/W[s],MY[s]/W[s]) for s in W}
print(f"seismic weight W = {Wtot:.1f} kN (2F {W['2F']:.1f}, roof {W['Roof']:.1f}); at the bases, not in W: {Wbase:.1f} kN")

# ---------- static force procedure, NSCP 2015 Sec. 208.5.2 ----------
hn=STORIES["Roof"]/1000; T=CT*hn**0.75
Cs=min(CV*I/(R*T),2.5*CA*I/R); Cs=max(Cs,0.11*CA*I,0.8*0.4*1.6*I/R)
V=Cs*Wtot; Ft=0.07*T*V if T>0.7 else 0.0
swh=sum(W[s]*STORIES[s]/1000 for s in W)
F={s:(V-Ft)*W[s]*STORIES[s]/1000/swh+(Ft if s=="Roof" else 0) for s in W}
print(f"T = {T:.3f} s, Cs = {Cs:.4f} (upper limit 2.5CaI/R = {2.5*CA*I/R:.4f}), V = {V:.1f} kN; F 2F {F['2F']:.1f}, roof {F['Roof']:.1f} kN")

# plan dimensions and 5 % accidental eccentricity per story (diaphragm nodes)
st={v["STORY_NAME"]:v for v in api("GET","/db/STOR")[1]["STOR"].values()}
seis={}
for s,z in STORIES.items():
    dn=[i for i,n in N.items() if abs(n[2]-z)<1]
    Lx=max(N[i][0] for i in dn)-min(N[i][0] for i in dn); Ly=max(N[i][1] for i in dn)-min(N[i][1] for i in dn)
    ex,ey=0.05*Lx,0.05*Ly
    n0=min(dn,key=lambda i:math.hypot(N[i][0]-CM[s][0],N[i][1]-CM[s][1]))
    seis[s]=dict(node=n0,cm=CM[s],ex=ex,ey=ey,F=F[s])
    print(f"  {s:4s} CM ({CM[s][0]:.0f},{CM[s][1]:.0f}) mm, plan {Lx/1000:.2f} x {Ly/1000:.2f} m, e = {ex:.0f} / {ey:.0f} mm, node {n0} {[round(v) for v in N[n0][:2]]}"
          f"  (MIDAS story ecc {st[s]['SEIS_ACC_ECCENT_X']:.3f} / {st[s]['SEIS_ACC_ECCENT_Y']:.3f} m)")
# drop earlier seismic items, keep the others (stair point load)
EQ=("EXPE","EXNE","EYPE","EYNE"); cn={}
for k,v in CN.items():
    keep=[it for it in v["ITEMS"] if it["LCNAME"] not in EQ]
    if keep: cn[k]={"ITEMS":keep}
api("DELETE","/db/CNLD")
for s,d in seis.items():
    xn,yn=N[d["node"]][0],N[d["node"]][1]; its=cn.setdefault(str(d["node"]),{"ITEMS":[]})["ITEMS"]
    for lc,(fx,fy,sgn) in {"EXPE":(1,0,1),"EXNE":(1,0,-1),"EYPE":(0,1,1),"EYNE":(0,1,-1)}.items():
        if fx: yp=d["cm"][1]+sgn*d["ey"]; mz=-d["F"]*(yp-yn)/1000      # Fx acting at y = y_cm +/- e_y
        else:  xp=d["cm"][0]+sgn*d["ex"]; mz= d["F"]*(xp-xn)/1000      # Fy acting at x = x_cm +/- e_x
        its.append({"ID":0,"LCNAME":lc,"GROUP_NAME":"","FX":round(fx*d["F"],3),"FY":round(fy*d["F"],3),"FZ":0,"MX":0,"MY":0,"MZ":round(mz,3)})
for v in cn.values():
    for i,it in enumerate(v["ITEMS"],1): it["ID"]=i
put("/db/CNLD",cn,"static seismic story loads")

# ---------- response spectra ----------
Ts=CV/(2.5*CA); T0=0.2*Ts
def Sa(t): return CA+1.5*CA*t/T0 if t<T0 else (2.5*CA if t<=Ts else CV/t)
per=sorted({0.0,round(T0,4),round(Ts,4)}|{round(0.02*i,2) for i in range(1,8)}|{round(0.05*i,2) for i in range(15,41)}|{round(0.1*i,1) for i in range(21,61)})
def func(name,k,desc): return {"NAME":name,"iTYPE":1,"iMETHOD":0,"SCALE":1,"GRAV":G,"DRATIO":0.05,"DESC":desc,"STR":{"SPEC_CODE":"USER"},
                               "aFUNC":[{"PERIOD":t,"VALUE":round(k*Sa(t),5)} for t in per]}
api("DELETE","/db/SPLC"); api("DELETE","/db/SPFC")
put("/db/SPFC",{"1":func("NSCP2015-DBE",1.0,f"NSCP 2015 Fig.208-3: Ca={CA}, Cv={CV}, T0={T0:.3f}s, Ts={Ts:.3f}s, 5% damping"),
                "2":func("NSCP2015-MCE",1.5,f"MCE = 1.5 x DBE: Ca={1.5*CA:.3f}, Cv={1.5*CV:.3f}, plateau {3.75*CA:.3f}g")},"spectra DBE + MCE")
def rs(name,ang,fn,scale,desc): return {"NAME":name,"DIR":"XY","ANGLE":ang,"SCALE":scale,"PMFT":1,"bDAMP":False,"INTERP":"LINEAR","DESC":desc,
                                        "COMTYPE":"CQC","bADDSIGN":True,"iSIGNTYPE":0,"bMODE":False,"aFUNCNAME":[fn]}
put("/db/SPLC",{"1":rs("RSX",0,"NSCP2015-DBE",I/R,"DBE along X, I/R; rescale to static V (208.5.3.5.4)"),
                "2":rs("RSY",90,"NSCP2015-DBE",I/R,"DBE along Y, I/R; rescale to static V (208.5.3.5.4)"),
                "3":rs("RSX-MCE",0,"NSCP2015-MCE",1.0,"MCE along X, elastic (performance evaluation)"),
                "4":rs("RSY-MCE",90,"NSCP2015-MCE",1.0,"MCE along Y, elastic (performance evaluation)")},"RS cases (4)")
json.dump({"W":Wtot,"W2F":W["2F"],"Wroof":W["Roof"],"Wbase":Wbase,"T":T,"Cs":Cs,"V":V,"F":F,"CM":CM,
           "seis":{s:{k:(list(v) if isinstance(v,tuple) else v) for k,v in d.items()} for s,d in seis.items()},"T0":T0,"Ts":Ts},open("seismic_summary.json","w"),indent=1)
print("spectrum: T0",round(T0,3),"Ts",round(Ts,3),"plateau DBE",round(2.5*CA,3),"g, MCE",round(3.75*CA,3),"g;",len(per),"points")
print("RS functions:",[v["NAME"] for v in api("GET","/db/SPFC")[1]["SPFC"].values()],"| RS cases:",[(v["NAME"],v["SCALE"]) for v in api("GET","/db/SPLC")[1].get("SPLC",{}).values()])
