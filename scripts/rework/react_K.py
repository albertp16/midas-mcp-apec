"""Base reactions, tension at the bases and the column axial force with the overstrength factor (NSCP 521.3).
py rework/react_K.py <tag> <Rx> <Ry> <Om x> <Om y>   reads the static cases from the open model"""
import sys,json,math,itertools
sys.path.insert(0,"rework"); from midas import api
from screen import caps
tag=sys.argv[1]; RX,RY,OX,OY=map(float,sys.argv[2:6])
C=["DL","SDL","WALL","LL","LLS","LR","EXPE","EXNE","EYPE","EYNE"]
def tab(tp,comp,keys):
    a={"TABLE_NAME":"T","TABLE_TYPE":tp,"UNIT":{"FORCE":"kN","DIST":"m"},"STYLES":{"FORMAT":"Fixed","PLACE":3},"COMPONENTS":comp,"NODE_ELEMS":{"KEYS":keys},"LOAD_CASE_NAMES":[c+"(ST)" for c in C]}
    if tp=="BEAMFORCE": a["PARTS"]=["PartI"]
    t=api("POST","/post/TABLE",{"Argument":a},timeout=300)[1]["T"]; return t["HEAD"],t["DATA"]
CN=[int(k) for k in api("GET","/db/CONS")[1]["CONS"]]; N=api("GET","/db/NODE")[1]["NODE"]
H,D=tab("REACTIONG",["Node","Load","FX","FY","FZ","MX","MY","MZ"],CN); i=[H.index(x) for x in("Node","Load","FX","FY","FZ")]; R={}
for r in D:
    if r[i[0]] in N: R.setdefault(r[i[0]],{})[r[i[1]].split("(")[0]]=[float(r[j]) for j in i[2:]]
print("sum of reactions:",{c:[round(sum(v[c][q] for v in R.values()),1) for q in range(3)] for c in C})
def combos(F,ox=1,oy=1):
    D=F["DL"]+F["SDL"]+F["WALL"]; L=F["LL"]+F["LLS"]; hi=-1e9; lo=1e9
    for x,y,sx,sy,(fx,fy) in itertools.product(("EXPE","EXNE"),("EYPE","EYNE"),(1,-1),(1,-1),((1,.3),(.3,1))):
        e=sx*fx*F[x]*8/RX*ox+sy*fy*F[y]*8/RY*oy; a,b=(1.486,.614) if ox==1 else(1.2,.9)
        hi=max(hi,a*D+L+e); lo=min(lo,b*D+e)
    return max(hi,1.2*D+1.6*L+.5*F["LR"]),lo
rows=[]
for n,v in R.items():
    F={c:v[c][2] for c in C}; a=combos(F); o=combos(F,OX,OY); rows.append((n,N[n]["X"],N[n]["Y"],a[0],a[1],o[0],o[1]))
for r in sorted(rows,key=lambda q:q[4])[:12]: print("   base %s (%.2f, %.2f) strength max %.0f min %.0f | with overstrength max %.0f min %.0f kN (minus = uplift)"%r)
I=json.load(open(f"rework/{tag}_forces.json"))["info"]; K=[int(k) for k,v in I.items() if v["col"]]
H,D=tab("BEAMFORCE",["Elem","Load","Part","Axial"],K); i=[H.index(x) for x in("Elem","Load","Axial")]; A={}
for r in D: A.setdefault(r[i[0]],{})[r[i[1]].split("(")[0]]=-float(r[i[2]])
out=[]
for k,F in A.items():
    v=I[k]; sh=v["name"].upper().replace("_COL",""); Pc=caps(sh,v["Lb"]*1000,v["Lm"]*1000)[0]; Pt=caps(sh,v["Lb"]*1000,v["Lm"]*1000)[1]; a=combos(F); o=combos(F,OX,OY); out.append((max(o[0]/Pc,-o[1]/Pt),k,v["name"],v["xy"][:2],round(v["z"],2),round(a[0]/Pc,2),round(o[0]),round(Pc),round(o[1])))
print("columns: overstrength axial / capacity, element, shape, place, top level, ordinary axial ratio, N max, phi Pn, N min")
for r in sorted(out,reverse=True)[:8]: print("  ",round(r[0],2),*r[1:])
