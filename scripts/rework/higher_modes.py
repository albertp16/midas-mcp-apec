"""ASCE 41-17 Sec. 7.3.2.1 higher-mode test from the eigenvalue results of the model open in MIDAS (it must have an
eigenvalue analysis: on a model with P-Delta use TYPE "LANCZOS", the subspace solver aborts). Storey shears per mode from
the mode shape at each diaphragm's centre of mass (rigid-body fit of the column-top nodes), the storey masses and the
NSCP design spectrum; CQC (5 %) over all extracted modes against the major mode of each direction alone.
Usage: py rework/higher_modes.py <tag>"""
import json, sys, math
import numpy as np
from midas import api
tag=sys.argv[1]; CA,CV=0.572,1.024; TS=CV/(2.5*CA); T0=0.2*TS; G=9.806
def Sa(T): return CA+(2.5*CA-CA)*T/T0 if T<T0 else (2.5*CA if T<=TS else CV/T)
N={int(k):(v["X"],v["Y"],v["Z"]) for k,v in api("GET","/db/NODE")[1]["NODE"].items()}
E=api("GET","/db/ELEM")[1]["ELEM"]; S={int(k):v["SECT_NAME"] for k,v in api("GET","/db/SECT")[1]["SECT"].items()}
sm=api("POST","/post/TABLE",{"Argument":{"TABLE_NAME":"M","TABLE_TYPE":"STORY_MASS"}},timeout=300)[1]["M"]["DATA"]
st={round(float(r[2]),2):dict(name=r[1],m=float(r[3]),J=float(r[5]),cx=float(r[6]),cy=float(r[7])) for r in sm if r[1] and float(r[3])>0}
tops={z:set() for z in st}
for e in E.values():
    if e["TYPE"]=="BEAM" and S[e["SECT"]].endswith("_col"):
        for n in e["NODE"][:2]:
            for z in tops:
                if abs(N[n][2]-z)<0.01: tops[z].add(n)
keys=sorted(set().union(*tops.values()))
d=api("POST","/post/TABLE",{"Argument":{"TABLE_NAME":"E","TABLE_TYPE":"EIGENVALUEMODE","STYLES":{"FORMAT":"Fixed","PLACE":8},"NODE_ELEMS":{"KEYS":keys}}},timeout=300)[1]["E"]
H=d["HEAD"]; sub={k:v for s in d["SUB_TABLES"] for k,v in s.items()}
per=[float(r[3]) for r in sub["EIGENVALUE ANALYSIS"]["DATA"]]; nm=len(per)
pm=[[float(x) for x in r[1:]] for r in sub["MODAL PARTICIPATION MASSES PRINTOUT (1)"]["DATA"]]
pf=[[float(x) for x in r[1:]] for r in sub["MODAL PARTICIPATION FACTOR PRINTOUT (kN,m)"]["DATA"]]
shape={}
for r in d["DATA"]:
    shape[(int(r[H.index("Node")]),int(float(r[H.index("Mode")])))]=(float(r[H.index("UX")]),float(r[H.index("UY")]))
print(f"[{tag}] storeys:",{z:(v['name'],round(v['m'],1)) for z,v in st.items()},"| nodes used",{z:len(v) for z,v in tops.items()},"| rows",len(d["DATA"]))
print(f"[{tag}] mode  T(s)   Sa(g)  X mass %  Y mass %  RZ mass %")
for i in range(nm): print(f"        {i+1}   {per[i]:.3f}  {Sa(per[i]):.3f}   {pm[i][0]:6.2f}    {pm[i][2]:6.2f}    {pm[i][10]:6.2f}")
zs=sorted(st)                                   # lower storey first
phi=np.zeros((nm,len(zs),3)); res=0
for i in range(nm):
    for j,z in enumerate(zs):
        A=[];b=[]
        for n in tops[z]:
            ux,uy=shape[(n,i+1)]; x,y,_=N[n]
            A.append([1,0,-(y-st[z]["cy"])]); b.append(ux); A.append([0,1,(x-st[z]["cx"])]); b.append(uy)
        sol,r,_,_=np.linalg.lstsq(np.array(A),np.array(b),rcond=None); phi[i,j]=sol
        res=max(res,float(np.max(np.abs(np.array(A)@sol-np.array(b)))))
print(f"[{tag}] rigid-body fit: largest residual {res:.2e} (mode shape amplitude ~{np.max(np.abs(phi[:,:,:2])):.3f})")
def cqc(v,z=0.05):
    tot=0
    for i in range(nm):
        for k in range(nm):
            r=per[k]/per[i] if per[k]<per[i] else per[i]/per[k]
            rho=8*z*z*(1+r)*r**1.5/((1-r*r)**2+4*z*z*r*(1+r)**2); tot+=rho*v[i]*v[k]
    return math.sqrt(max(tot,0))
out={}
for dname,c in (("X",0),("Y",1)):
    gam=np.array([pf[i][c] for i in range(nm)]); chk=[sum(st[z]["m"]*phi[i,j,c] for j,z in enumerate(zs)) for i in range(nm)]
    major=int(np.argmax([pm[i][0 if c==0 else 2] for i in range(nm)]))
    print(f"[{tag}] {dname}: major mode {major+1} (T {per[major]:.3f} s, {pm[major][0 if c==0 else 2]:.1f} % of the mass); participation factor of MIDAS {gam[major]:.3f}, from the fit {chk[major]:.3f}")
    rows=[]
    for j,z in enumerate(zs):                    # storey shear below level z = sum of the forces at and above it
        v=[gam[i]*Sa(per[i])*G*sum(st[zz]["m"]*phi[i,jj,c] for jj,zz in enumerate(zs) if jj>=j) for i in range(nm)]
        allm=cqc(v); srss=math.sqrt(sum(x*x for x in v)); one=abs(v[major]); rows.append((st[z]["name"],one,allm,srss,allm/one))
        print(f"        storey below {st[z]['name']:5s}: major mode alone {one:8.1f} kN | all {nm} modes CQC {allm:8.1f} kN (SRSS {srss:8.1f}) | ratio {allm/one:.3f}  (limit 1.30)")
    out[dname]=dict(major=major+1,T=per[major],mass=pm[major][0 if c==0 else 2],rows=rows,sum=[pm[-1][1],pm[-1][3]][c])
json.dump(dict(periods=per,pm=pm,out=out),open(f"rework/{tag}_higher_modes.json","w"))
