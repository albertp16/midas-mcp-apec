"""Outside screen of the pedestals from rework/<tag>_fdn.json: axial, uniaxial moment by strain compatibility at the lowest
and highest factored axial load, shear. f'c 20.7, fy 414, 1 % steel as 8 bars (3 on each extreme face at 75 mm, 2 at mid
depth). Envelopes are not concurrent, so adding the two moment ratios is on the safe side. Usage: py rework/ped_screen.py <tag>"""
import json, sys, math
tag=sys.argv[1]; d_=json.load(open(f"rework/{tag}_fdn.json")); FC,FY,ES=20.7,414.0,200000.0
def phiMn(b,h,P,rho=0.01):                       # P in kN, compression positive; returns phi*Mn in kN.m
    Ast=rho*b*h; layers=[(75.0,0.375*Ast),(h/2,0.25*Ast),(h-75.0,0.375*Ast)]
    def forces(c):
        a=min(0.85*c,h); Cc=0.85*FC*a*b; N=Cc; M=Cc*(h/2-a/2); et=0
        for y,As in layers:
            e=0.003*(c-y)/c; fs=max(-FY,min(FY,e*ES)); f=fs-(0.85*FC if (y<a and fs>0) else 0); N+=f*As; M+=f*As*(h/2-y); et=min(et,e)
        return N/1e3,M/1e6,-et
    lo,hi=1.0,5*h
    for _ in range(80):
        c=(lo+hi)/2; N,M,et=forces(c)
        if N<P: lo=c
        else: hi=c
    N,M,et=forces((lo+hi)/2); phi=0.65+0.25*min(max((et-FY/ES)/(0.005-FY/ES),0),1)
    return phi*M
rows=[]; worst=dict(ax=0,m=0,v=0)
for xy,p in d_["ped"].items():
    sx,sy=[int(v) for v in p["sect"].split()[-1].split("x")]; e=p["env"]; Pc=-e["Pmax"]; Pl=-e["Pmin"]     # compression positive
    Po=0.85*FC*(sx*sy*0.99)+FY*0.01*sx*sy; ax=Pc/(0.65*0.8*Po/1e3)
    my=min(phiMn(sy,sx,Pl),phiMn(sy,sx,Pc)); mz=min(phiMn(sx,sy,Pl),phiMn(sx,sy,Pc))                   # My bends along X (depth sx)
    rm=abs(e["M2"])/my+abs(e["M3"])/mz
    vx=abs(e["V3"])*1e3/(0.75*sy*(sx-75)); vy=abs(e["V2"])*1e3/(0.75*sx*(sy-75)); v=max(vx,vy)
    rows.append((xy,p["sect"],p["col"][0],Pc,Pl,ax,abs(e["M2"]),my,abs(e["M3"]),mz,rm,v)); worst["ax"]=max(worst["ax"],ax); worst["m"]=max(worst["m"],rm); worst["v"]=max(worst["v"],v)
print(f"[{tag}] pedestals: position | section (X x Y) | column | Pu max / min compression | axial ratio | My / phiMn | Mz / phiMn | moment ratio (sum) | shear stress (limit with ties 2.27, concrete alone {0.17*math.sqrt(FC):.2f})")
for r in sorted(rows,key=lambda r:-r[10]): print(f"   ({r[0]:13s}) {r[1]:12s} {r[2]:12s} | {r[3]:7.1f} / {r[4]:6.1f} | {r[5]:.2f} | {r[6]:6.1f} / {r[7]:6.1f} | {r[8]:6.1f} / {r[9]:6.1f} | {r[10]:.2f} | {r[11]:.2f}")
print(f"[{tag}] worst: axial {worst['ax']:.2f}, moment {worst['m']:.2f}, shear stress {worst['v']:.2f} MPa")
