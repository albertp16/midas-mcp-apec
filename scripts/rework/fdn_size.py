"""Outside screen of the footing (tie) beams and pedestals from rework/<tag>_fdn.json (fdn_forces.py). NSCP 2015 Ch.4
strength design, f'c 20.7, fy 414; d = h - 75. Usage: py rework/fdn_size.py <tag> [assign.json]
 - with no assignment: the lightest section of the grid for each beam (rho <= RHO, shear, smallest side >= clear span / 20)
 - with an assignment {first element: [b, h]}: the check of those sizes."""
import json, sys, math
tag=sys.argv[1]; A=json.load(open(sys.argv[2])) if len(sys.argv)>2 else None
if A and "tb" in A: A=A["tb"]
FC,FY,RHO=20.7,414.0,0.010; SQ=math.sqrt(FC); d_=json.load(open(f"rework/{tag}_fdn.json"))
def rho(Mu,b,d):                                    # required tension steel ratio, phi 0.9; None = section too small
    Rn=abs(Mu)*1e6/(0.9*b*d*d); x=1-2*Rn/(0.85*FC)
    return None if x<0 else 0.85*FC/FY*(1-math.sqrt(x))
RMIN=max(0.25*SQ/FY,1.4/FY)
def pedside(t,i):                                   # half the pedestal side along the beam at end i (0 if it lands on a beam)
    pt=t["a"] if i==0 else t["b"]; alongx=abs(t["a"][0]-t["b"][0])>abs(t["a"][1]-t["b"][1])
    for xy,p in d_["ped"].items():
        x,y=[float(v) for v in xy.split(",")]
        if abs(x-pt[0])<0.02 and abs(y-pt[1])<0.02:
            n=[int(v) for v in p["sect"].split()[-1].split("x")]          # name = side along X x side along Y
            return (n[0] if alongx else n[1])/2000
    return 0.0
def check(t,b,h):
    e=t["env"]; d=h-75; L=t["L"]; ln=max(L-sum(pedside(t,i) for i in (0,1)),0.3)
    rn=rho(e["Mneg"],b,d); rp=rho(e["Mpos"],b,d); v=abs(e["V"])*1e3/(0.75*b*d)
    Mpr=1.25/0.9*(abs(e["Mneg"])+max(e["Mpos"],0.5*abs(e["Mneg"]))); ve=Mpr/ln*1e3/(0.75*b*d) if L>=2.5 else None
    need=min(450,ln*1000/20); ok=(rn is not None and rp is not None and max(rn,rp)<=RHO and v<=0.5*SQ and (ve is None or ve<=0.66*SQ) and min(b,h)>=need-1 and b>=min(0.3*h,250))
    return dict(ok=ok,rn=rn,rp=rp,v=v,ve=ve,need=need,ln=ln,ln_d=ln*1000/d)
GRID=[(b,h) for b in (250,300,350,400,450) for h in (400,450,500,550,600,650,700) if h>=b]
tot0=tot1=0; rows=[]
for k,t in d_["tb"].items():
    b0,h0=[int(x) for x in t["sect"][0].split()[-1].split("x")]
    if A: b,h=A[k] if A[k] else (b0,h0)
    else:
        ok=[(b*h,b,h) for b,h in GRID if check(t,b,h)["ok"]]; _,b,h=min(ok) if ok else (0,b0,h0)
    c=check(t,b,h); tot0+=b0*h0*t["L"]/1e6; tot1+=b*h*t["L"]/1e6; rows.append((k,t,b0,h0,b,h,c))
print(f"[{tag}] footing beams: first elem | span | now -> {'assigned' if A else 'smallest that passes'} | rho top / bottom (max {RHO}, min {RMIN:.4f}) | shear stress / 2.27 | capacity shear / 3.00 | smallest side needed | ln/d")
for k,t,b0,h0,b,h,c in sorted(rows,key=lambda r:(r[4],r[5],-r[1]["L"])):
    f=lambda x: "  -  " if x is None else f"{x:.4f}"
    print(f"   {k:5s} ({t['a'][0]:5.2f},{t['a'][1]:5.2f})-({t['b'][0]:5.2f},{t['b'][1]:5.2f}) L {t['L']:5.2f} | {b0}x{h0} -> {b}x{h} {'ok ' if c['ok'] else 'NO '}| rho {f(c['rn'])} {f(c['rp'])} | v {c['v']:.2f} | ve {'  - ' if c['ve'] is None else format(c['ve'],'.2f')} | side >= {c['need']:.0f} | ln/d {c['ln_d']:.1f} | M {t['env']['Mneg']:.0f}/{t['env']['Mpos']:.0f} V {abs(t['env']['V']):.0f} T {t['env']['T']:.0f}")
print(f"[{tag}] footing-beam concrete {tot0:.1f} m3 -> {tot1:.1f} m3 ({(tot1/tot0-1)*100:+.0f} %)")
