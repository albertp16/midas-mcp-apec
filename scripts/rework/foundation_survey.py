"""Read how the foundation is modelled in the model open in MIDAS: footings (plate groups), springs, restraints,
pedestals, tie beams, rigid links. Writes rework/footings.json. Usage: py rework/foundation_survey.py"""
import json, math, collections
from midas import api
N={int(k):(v["X"],v["Y"],v["Z"]) for k,v in api("GET","/db/NODE")[1]["NODE"].items()}
EL={int(k):v for k,v in api("GET","/db/ELEM")[1]["ELEM"].items()}
S={int(k):v for k,v in api("GET","/db/SECT")[1]["SECT"].items()}; nm={k:v["SECT_NAME"] for k,v in S.items()}
TH={int(k):v["T_IN"] for k,v in api("GET","/db/THIK")[1]["THIK"].items()}
sp={int(k):v["ITEMS"][0] for k,v in api("GET","/db/NSPR")[1]["NSPR"].items()}
CO={int(k):v["ITEMS"][0]["CONSTRAINT"] for k,v in api("GET","/db/CONS")[1]["CONS"].items()}
RG={int(k):v["ITEMS"][0] for k,v in api("GET","/db/RIGD")[1]["RIGD"].items()}
pl={k:e for k,e in EL.items() if e["TYPE"]=="PLATE"}
print("plates:",len(pl),"| springs:",len(sp),collections.Counter(v["TYPE"] for v in sp.values()),"| restraints:",collections.Counter(CO.values()),"| rigid links:",len(RG))
print("spring components used:",collections.Counter(tuple(i for i,x in enumerate(v["SDR"]) if x) for v in sp.values()),"| fixed-spring flags:",collections.Counter(tuple(v["F_S"]) for v in sp.values()))
par={}
def find(a):
    par.setdefault(a,a)
    while par[a]!=a: par[a]=par[par[a]]; a=par[a]
    return a
for e in pl.values():
    ns=[n for n in e["NODE"] if n]
    for n in ns[1:]: par[find(n)]=find(ns[0])
grp=collections.defaultdict(set); gth=collections.defaultdict(set); gel=collections.defaultdict(list)
for k,e in pl.items():
    r=find(e["NODE"][0]); gth[r].add(TH[e["SECT"]]); gel[r].append(k)
    for n in e["NODE"]:
        if n: grp[r].add(n)
def parea(e):
    p=[N[n] for n in e["NODE"] if n]; return 0.5*abs(sum(p[i][0]*p[(i+1)%len(p)][1]-p[(i+1)%len(p)][0]*p[i][1] for i in range(len(p))))
masters={m:set(v["S_NODE"]) for m,v in RG.items()}
foot=[]
for r,ns in grp.items():
    xs=[N[n][0] for n in ns]; ys=[N[n][1] for n in ns]; A=sum(parea(pl[k]) for k in gel[r])
    ks=sum(sp[n]["SDR"][2] for n in ns if n in sp); m=[mm for mm,sl in masters.items() if mm in ns or sl&ns]
    foot.append(dict(id=len(foot)+1,x0=min(xs),x1=max(xs),y0=min(ys),y1=max(ys),z=sorted({round(N[n][2],3) for n in ns}),thk=sorted(gth[r]),area=A,ksum=ks,nodes=sorted(ns),elems=gel[r],
                     nspring=sum(1 for n in ns if n in sp),masters=m,mesh=math.sqrt(A/len(gel[r]))))
foot.sort(key=lambda f:(round(f["y0"],1),f["x0"]))
for i,f in enumerate(foot): f["id"]=i+1
json.dump(foot,open("rework/footings.json","w"))
print(f"footings (connected plate groups): {len(foot)}; total plan area {sum(f['area'] for f in foot):.1f} m2")
for f in foot:
    print(f"  F{f['id']:02d} x {f['x0']:6.2f}..{f['x1']:6.2f} y {f['y0']:6.2f}..{f['y1']:6.2f}  {f['x1']-f['x0']:.2f} x {f['y1']-f['y0']:.2f} m  A {f['area']:5.2f} m2  t {f['thk']}  z {f['z']}  mesh {f['mesh']:.2f} m  springs {f['nspring']}/{len(f['nodes'])}  ks = sum k / A = {f['ksum']/f['area']:.0f} kN/m3  pedestals {len(f['masters'])}")
# vertical members below the ground storey
low=[(k,e) for k,e in EL.items() if e["TYPE"]=="BEAM" and min(N[e["NODE"][0]][2],N[e["NODE"][1]][2])<-0.61]
print("beam elements reaching below -0.6:",collections.Counter((nm[e["SECT"]],e["MATL"],round(min(N[e["NODE"][0]][2],N[e["NODE"][1]][2]),2),round(max(N[e["NODE"][0]][2],N[e["NODE"][1]][2]),2),e.get("ANGLE",0)) for k,e in low))
lvl=[(k,e) for k,e in EL.items() if e["TYPE"]=="BEAM" and abs(N[e["NODE"][0]][2]+0.6)<0.01 and abs(N[e["NODE"][1]][2]+0.6)<0.01]
print("horizontal elements at -0.6:",collections.Counter((nm[e["SECT"]],e["MATL"]) for k,e in lvl))
for k,e in lvl:
    if not nm[e["SECT"]].startswith("TB"): print("   NOT a tie-beam section:",k,nm[e["SECT"]],N[e["NODE"][0]],N[e["NODE"][1]])
for k in sorted(S):
    if k>=20: b=S[k]["SECT_BEFORE"]; print("  sect",k,nm[k],b.get("SHAPE"),b.get("SECT_I",{}).get("vSIZE"),"offset",b.get("OFFSET_PT"))
# what the pedestal tops and bottoms connect to
for m,v in list(RG.items())[:2]: print("rigid link master",m,N[m],"DOF",v["DOF"],"slaves",len(v["S_NODE"]),"extent",[round(max(N[n][i] for n in v["S_NODE"])-min(N[n][i] for n in v["S_NODE"]),2) for i in (0,1)])
print("master restraint:",collections.Counter(CO.get(m) for m in RG),"| slave restraint:",collections.Counter(CO.get(n) for v in RG.values() for n in v["S_NODE"]))
fr=api("GET","/db/FRLS")[1]["FRLS"]; print("releases on pedestals/tie beams:",collections.Counter((nm[EL[int(k)]["SECT"]],v["ITEMS"][0]["FLAG_I"],v["ITEMS"][0]["FLAG_J"]) for k,v in fr.items() if EL[int(k)]["SECT"]>=20))
for c in ("LCOM-GEN","LCOM-CONC","LCOM-STEEL","LCOM-FDN","LCOM-SRC"):
    s,d=api("GET","/db/"+c); v=d.get(c,{}) if isinstance(d,dict) else {}
    print(c,len(v),collections.Counter(x.get("ACTIVE") for x in v.values()),[x["NAME"] for x in list(v.values())[:4]],"...",[x["NAME"] for x in list(v.values())[-3:]])
st=api("GET","/db/STLD")[1]["STLD"]; print("load cases:",[(v["NAME"],v["TYPE"]) for v in st.values()])
cn=api("GET","/db/CNLD")[1].get("CNLD",{}); c=collections.Counter(); tot=collections.Counter()
for k,v in cn.items():
    for it in v["ITEMS"]: c[it["LCNAME"]]+=1; tot[it["LCNAME"]]+=it.get("FZ",0)
print("nodal loads by case (count, sum FZ kN):",{k:(c[k],round(tot[k],1)) for k in c})
