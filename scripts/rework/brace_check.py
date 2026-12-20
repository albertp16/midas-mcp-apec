"""Chevron braces and what they ask of the beam above, NSCP 2015: AISC-type compression (505), slenderness 4 sqrt(E/Fy) (526.2.1),
width-thickness 0.64 sqrt(E/Fy) (521.2.2, Table 521-1), beam of an inverted V with RyFyAg in the tension leg and 0.3 Pn in the
compression leg (526.4.1), redundancy rho (208-20).  Offline on rework/<tag>_brace.json, braces_<tag>.json.
Usage: py rework/brace_check.py <tag> <Rx> <Ry> [AB m2]"""
import json,sys,math
sys.path.insert(0,"rework"); from shapes import props
tag=sys.argv[1]; R={"X":float(sys.argv[2]),"Y":float(sys.argv[3])}; AB=float(sys.argv[4]) if len(sys.argv)>4 else 16.0*25.8
E,FY,RY=199948.0,317.0,1.4; B=json.load(open(f"rework/braces_{tag}.json")); F=json.load(open(f"rework/{tag}_brace.json"))
SET=float(sys.argv[5]) if len(sys.argv)>5 else 1.05      # gusset set-backs, both ends (m)
V={"EXPE":768.8,"EXNE":768.8,"EYPE":768.8,"EYNE":768.8}; Vr=149.4
def tube(s):
    h,b,t=[float(x) for x in s.replace("HSS","").split("x")]; td=0.93*t; a=h*b-(h-2*td)*(b-2*td)
    i=min((h*b**3-(h-2*td)*(b-2*td)**3)/12,(b*h**3-(b-2*td)*(h-2*td)**3)/12); return a,math.sqrt(i/a),(max(h,b)-3*td)/td
def pn(a,kl):
    fe=math.pi**2*E/kl**2; return a*(0.658**(FY/fe)*FY if kl<=4.71*math.sqrt(E/FY) else 0.877*fe)/1e3
out={}
for k,v in B.items():
    a,r,bt=tube(v["sect"]); L=(v["L"]-SET)*1000; kl=L/r; d="Y" if abs(v["p"][0][0]-v["p"][1][0])<.01 else "X"; f=F[k]; i=1 if d=="Y" else 0
    D=f["DL"]+f["SDL"]+f["WALL"]; LL=f["LL"]+f["LLS"]; cos=abs(v["p"][1][i]-v["p"][0][i])/v["L"]; st="GF" if v["p"][0][2]<1 else "2F"
    ri=max(abs(f[c])*cos/(V[c] if st=="GF" else Vr) for c in(("EYPE","EYNE") if d=="Y" else("EXPE","EXNE")))
    rho=min(1.5,max(1.0,2-6.1/(ri*math.sqrt(AB)))) if st=="GF" else 1.0
    Cu=Tu=0
    for x in("EXPE","EXNE"):
        for y in("EYPE","EYNE"):
            for sx in(1,-1):
                for sy in(1,-1):
                    for fx,fy in((1,.3),(.3,1)):
                        eh=rho*(sx*fx*f[x]*8/R["X"]+sy*fy*f[y]*8/R["Y"])
                        for g in(1.486*D+LL+eh,0.614*D+eh): Cu=max(Cu,-g); Tu=max(Tu,g)
    Pn=pn(a,kl); out[k]=dict(Cu=Cu,Tu=Tu,Pn=Pn,A=a,r=ri,rho=rho,sin=abs(v["p"][1][2]-v["p"][0][2])/v["L"],cos=cos)
    print(f"   {k} {v['name']:12} {v['sect']:13} L {v['L']:.2f} clear {L/1000:.2f} KL/r {kl:5.0f} (lim {4*math.sqrt(E/FY):.0f}) b/t {bt:4.1f} (lim {0.64*math.sqrt(E/FY):.1f}) | r {ri:.2f} rho {rho:.2f} | C {Cu:5.0f} / {0.9*Pn:5.0f} = {Cu/(0.9*Pn):.2f}  T {Tu:5.0f} / {0.9*a*FY/1e3:5.0f} = {Tu/(0.9*a*FY/1e3):.2f}")
ap={}
for k,v in B.items(): ap.setdefault(tuple(v["p"][1]),[]).append(k)
for p,ks in ap.items():
    if len(ks)!=2: continue
    q=[B[k] for k in ks]; i=1 if abs(q[0]["p"][0][0]-q[0]["p"][1][0])<.01 else 0
    a_=abs(p[i]-q[0]["p"][0][i]); b_=abs(p[i]-q[1]["p"][0][i]); o=[out[k] for k in ks]
    Vub=max((RY*FY*o[0]["A"]/1e3)*o[0]["sin"]-0.3*o[1]["Pn"]*o[1]["sin"],(RY*FY*o[1]["A"]/1e3)*o[1]["sin"]-0.3*o[0]["Pn"]*o[0]["sin"]); M=Vub*a_*b_/(a_+b_)
    ax=(RY*FY*o[0]["A"]/1e3*o[0]["cos"]+0.3*o[1]["Pn"]*o[1]["cos"])/2; z=M*1e6/(0.9*248)/1e3
    print(f"   beam over {B[ks[0]]['name'][:5]} at {p}: span {a_+b_:.2f} m, unbalanced {Vub:.0f} kN down, M {M:.0f} kN.m, axial +-{ax:.0f} kN -> Zx >= {z:.0f} cm3 ({z/16.387:.0f} in3) without gravity")
    json.dump(dict(apex=p,V=Vub,M=M,P=ax,span=a_+b_),open(f"rework/{tag}_beam_{B[ks[0]]['name'].split()[0]}{B[ks[0]]['name'].split()[1]}.json","w"))
