"""Strength screen of every steel member of the model open in MIDAS, on its LCOM-STEEL strength
combinations: AISC 360 LRFD E3, F2 (Cb = 1), F6, G2, H1-1, A36 (as the general notes). A screen to rank
schemes, not the code check: section properties are without fillets, slender webs are not reduced.
Usage: py rework/screen.py <tag> [fetch]     (fetch = read the forces from MIDAS; else reuse the cache)"""
import json, sys, math, collections, os
sys.path.insert(0,os.path.dirname(__file__))
from shapes import props, DIM
FY=248.0; E=199948.0
def shape_of(nm): return nm.upper().replace("_COL","").strip()
def caps(sh,Lb,KL):
    p=props(sh); r=min(p["rx"],p["ry"]); kl=KL/r; Fe=math.pi**2*E/kl**2
    Fcr=0.658**(FY/Fe)*FY if kl<=4.71*math.sqrt(E/FY) else 0.877*Fe
    Pc=0.9*Fcr*p["A"]/1e3; Pt=0.9*FY*p["A"]/1e3
    Mp=FY*p["Zx"]; Lp=1.76*p["ry"]*math.sqrt(E/FY); c=p["J"]/(p["Sx"]*p["ho"])
    Lr=1.95*p["rts"]*E/(0.7*FY)*math.sqrt(c+math.sqrt(c*c+6.76*(0.7*FY/E)**2))
    if Lb<=Lp: Mn=Mp
    elif Lb<=Lr: Mn=min(Mp,Mp-(Mp-0.7*FY*p["Sx"])*(Lb-Lp)/(Lr-Lp))
    else: Mn=min(Mp,math.pi**2*E/(Lb/p["rts"])**2*math.sqrt(1+0.078*c*(Lb/p["rts"])**2)*p["Sx"])
    lpf=0.38*math.sqrt(E/FY)
    if p["lam_f"]>lpf: Mn=min(Mn,Mp-(Mp-0.7*FY*p["Sx"])*(p["lam_f"]-lpf)/(math.sqrt(E/FY)-lpf))
    Mx=0.9*Mn/1e6; My=0.9*min(FY*p["Zy"],1.6*FY*p["Sy"])/1e6
    Vz=(1.0 if p["lam_w"]<=2.24*math.sqrt(E/FY) else 0.9)*0.6*FY*p["d"]*p["tw"]/1e3
    return Pc,Pt,Mx,My,Vz
def h1(P,My,Mz,cap):
    Pc,Pt,Mx,Myc,_=cap; pr=abs(P)/(Pc if P<0 else Pt); m=abs(My)/Mx+abs(Mz)/Myc
    return pr+8/9*m if pr>=0.2 else pr/2+m
def load(tag,fetch):
    path=f"rework/{tag}_forces.json"
    if not fetch and os.path.exists(path): return json.load(open(path))
    from midas import api
    N={int(k):(v["X"],v["Y"],v["Z"]) for k,v in api("GET","/db/NODE")[1]["NODE"].items()}
    EL={int(k):v for k,v in api("GET","/db/ELEM")[1]["ELEM"].items()}
    S={int(k):v["SECT_NAME"] for k,v in api("GET","/db/SECT")[1]["SECT"].items()}
    st={k:e for k,e in EL.items() if e["TYPE"]=="BEAM" and shape_of(S[e["SECT"]]) in DIM}
    Lel={k:math.dist(N[e["NODE"][0]],N[e["NODE"][1]]) for k,e in st.items()}; Lm=dict(Lel)
    for v in api("GET","/db/MEMB")[1].get("MEMB",{}).values():
        tot=sum(Lel.get(e,0) for e in v["AELEM"])
        for e in v["AELEM"]:
            if e in Lm: Lm[e]=tot
    LG={int(k):v for k,v in api("GET","/db/LENG")[1].get("LENG",{}).items()}
    info={}
    for k,e in st.items():
        a,b=N[e["NODE"][0]],N[e["NODE"][1]]; col=abs(a[2]-b[2])>0.5*Lel[k]
        lb=LG[k]["LB"] if k in LG and LG[k]["LB"]>0 else Lm[k]
        info[k]=dict(sect=e["SECT"],name=S[e["SECT"]],col=col,L=Lel[k],Lm=Lm[k],Lb=lb,ang=e.get("ANGLE",0),xy=[round(min(a[0],b[0]),2),round(min(a[1],b[1]),2),round(max(a[0],b[0]),2),round(max(a[1],b[1]),2)],z=round(max(a[2],b[2]),2),nodes=e["NODE"][:2])
    combos=[v["NAME"] for v in api("GET","/db/LCOM-STEEL")[1]["LCOM-STEEL"].values() if v["ACTIVE"]=="STRENGTH"]
    F=collections.defaultdict(list); keys=sorted(st)
    for i in range(0,len(combos),12):
        arg={"TABLE_NAME":"T","TABLE_TYPE":"BEAMFORCE","UNIT":{"FORCE":"kN","DIST":"m"},"STYLES":{"FORMAT":"Fixed","PLACE":2},
             "COMPONENTS":["Elem","Load","Part","Axial","Shear-z","Moment-y","Moment-z"],"NODE_ELEMS":{"KEYS":keys},
             "LOAD_CASE_NAMES":[c+"(CBS)" for c in combos[i:i+12]],"PARTS":["PartI","Part1/4","Part2/4","Part3/4","PartJ"]}
        t=api("POST","/post/TABLE",{"Argument":arg},timeout=600)[1]["T"]; H=t["HEAD"]; ix=[H.index(c) for c in ("Elem","Load","Axial","Shear-z","Moment-y","Moment-z")]
        for r in t["DATA"]: F[r[ix[0]]].append([r[ix[1]]]+[float(r[j]) for j in ix[2:]])
    d={"info":{str(k):v for k,v in info.items()},"forces":F,"ncombo":len(combos)}; json.dump(d,open(path,"w")); return d
def screen(d,swap=None,quiet=False):
    """swap: {section name -> shape} to try other shapes on the same forces. Returns per-section worst utilisation."""
    swap=swap or {}; worst=collections.defaultdict(lambda:[0,None,None]); wv=collections.defaultdict(float); per={}
    for k,inf in d["info"].items():
        sh=swap.get(inf["name"],shape_of(inf["name"])); cap=caps(sh,inf["Lb"]*1000,inf["Lm"]*1000); u=0; g=None
        for lc,P,Vz,My,Mz in d["forces"].get(k,[]):
            x=h1(P,My,Mz,cap)
            if x>u: u=x; g=(lc,round(P),round(My),round(Mz))
            wv[inf["name"]]=max(wv[inf["name"]],abs(Vz)/cap[4])
        per[k]=(u,sh,g)
        if u>worst[inf["name"]][0]: worst[inf["name"]]=[u,k,g]
    if not quiet:
        for nm in sorted(worst):
            u,k,g=worst[nm]; inf=d["info"][k]
            print(f"   {nm:13s} -> {swap.get(nm,shape_of(nm)):9s} H1 {u:5.2f} elem {k} {'COL' if inf['col'] else 'BEAM'} Lb {inf['Lb']:.2f} m at {inf['xy']} z{inf['z']} {g}  | shear {wv[nm]:.2f}")
    return worst,per
if __name__=="__main__":
    tag=sys.argv[1]; d=load(tag,len(sys.argv)>2); print(f"[{tag}] {len(d['info'])} steel elements, {d['ncombo']} strength combinations; worst H1 by section:")
    screen(d)
