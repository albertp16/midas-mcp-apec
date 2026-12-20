"""REV-J3 (as issued) against the model snapshot: one row per column storey and per beam span, old shape > new shape."""
import json, math, collections, os, sys
HERE=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,os.path.join(HERE,"..","rework")); sys.path.insert(0,HERE)
from shapes import DIM
from revj3 import GX, GY
LV={"2F":3.95,"RF":7.95}
def shape(nm): return nm.replace("_col","").replace("X","x")
METRIC={"W12x50":"W310x74","W10x22":"W250x32.7","W12x16":"W310x23.8","W12x19":"W310x28.3","W12x22":"W310x32.7","W12x26":"W310x38.7","W14x22":"W360x32.9","W16x26":"W410x38.8",
"W16x31":"W410x46.1","W16x36":"W410x53","W16x40":"W410x60","W18x35":"W460x52","W18x40":"W460x60","W18x46":"W460x68","W18x50":"W460x74","W18x55":"W460x82",
"W18x60":"W460x89","W18x65":"W460x97","W18x71":"W460x106","W18x76":"W460x113","W18x86":"W460x128","W21x44":"W530x66","W21x50":"W530x74","W21x55":"W530x82",
"W21x57":"W530x85","W21x62":"W530x92","W21x68":"W530x101","W24x55":"W610x82","W24x62":"W610x92","W24x68":"W610x101","W24x76":"W610x113","W24x84":"W610x125",
"W24x94":"W610x140","W24x103":"W610x153","W24x104":"W610x155","W24x117":"W610x174","W24x131":"W610x195","W24x146":"W610x217","W24x162":"W610x241"}
def metric(sh): return METRIC[sh]
def dims(sh):
    d,bf,tw,tf=DIM[sh.upper()]; return round(d*25.4),round(bf*25.4),round(tw*25.4,1),round(tf*25.4,1),round(float(sh.split("x")[1])*1.48816,1)
def gname(v,axis,tol=0.03):
    G=GX if axis=="x" else GY
    for k,g in G.items():
        if abs(g-v)<=tol: return k
    return f"{axis} {v:.2f}"
NEWCOL={2815}                 # ground-floor column at C / 11 (6.10, 4.30), scheme J
UNLISTED={2516,2540,2804}     # in the MIDAS model of 2026-12-10 (W18x35), not among the 159 spans of the REV-J3 reference
def build(model):
    N={int(k):v for k,v in model["nodes"].items()}; E={int(k):v for k,v in model["elems"].items()}
    J3C=json.load(open(os.path.join(HERE,"revj3_columns.json"))); J3B=json.load(open(os.path.join(HERE,"revj3_beams.json")))
    cols=[]; beams=[]; usedc=set(); log=[]
    vert={k:e for k,e in E.items() if abs(N[e["n"][0]][2]-N[e["n"][1]][2])>0.5}
    for c in J3C:
        zt=3.95 if c["storey"]=="GF-2F" else 7.95; best=None
        for k,e in vert.items():
            a,b=N[e["n"][0]],N[e["n"][1]]
            if abs(max(a[2],b[2])-zt)>0.01: continue
            dd=math.hypot(a[0]-c["x"],a[1]-c["y"])
            if dd<0.40 and (best is None or dd<best[0]): best=(dd,k)
        if not best: log.append(("column not in the model",c["mark"],c["storey"])); continue
        k=best[1]; e=vert[k]; usedc.add(k); new=shape(e["sect"]); dep="X" if abs(e["ang"])<1 else "Y"
        if dep!=c["j3_dep"][:1]: log.append(("column depth direction differs",c["mark"],c["storey"],c["j3_dep"],dep))
        cols.append(dict(mark=c["mark"],storey=c["storey"],x=c["x"],y=c["y"],mx=N[e["n"][0]][0],my=N[e["n"][0]][1],old=c["j3"],new=new,dep=dep,foot=c["foot"],elem=k,changed=c["j3"]!=new,isnew=False))
    for k in vert:
        if k in usedc: continue
        e=vert[k]; a=N[e["n"][0]]; zt=max(a[2],N[e["n"][1]][2])
        if int(k) in NEWCOL:      # a column added after REV-J3
            cols.append(dict(mark="new",storey="GF-2F" if abs(zt-3.95)<0.01 else "2F-RF",x=a[0],y=a[1],mx=a[0],my=a[1],old="new column",new=shape(e["sect"]),dep="X" if abs(e["ang"])<1 else "Y",foot=None,elem=k,changed=True,isnew=True))
        else: log.append(("model column not in REV-J3",k,e["sect"],a))
    # beams: each model element onto the REV-J3 span it lies on
    mem={}
    for mk,ks in model["memb"].items():
        for k in ks: mem[k]="M"+mk
    grp=collections.defaultdict(list)
    for k,e in E.items():
        if k in vert: continue
        a,b=N[e["n"][0]],N[e["n"][1]]; lv=next((n for n,z in LV.items() if abs(a[2]-z)<0.01 and abs(b[2]-z)<0.01),None)
        if lv is None: log.append(("beam off the two levels",k,e["sect"],a,b)); continue
        m=((a[0]+b[0])/2,(a[1]+b[1])/2); best=None
        for i,s in enumerate(J3B):
            if s["level"]!=lv: continue
            p,q=s["a"],s["b"]; L=math.dist(p,q); ux,uy=(q[0]-p[0])/L,(q[1]-p[1])/L
            t=(m[0]-p[0])*ux+(m[1]-p[1])*uy; perp=abs(-(m[0]-p[0])*uy+(m[1]-p[1])*ux)
            par=abs((b[0]-a[0])*uy-(b[1]-a[1])*ux)/max(math.dist(a[:2],b[:2]),1e-9)
            if perp<=0.12 and -0.05<=t<=L+0.05 and par<0.05 and (best is None or perp<best[0]): best=(perp,i)
        key=("J",best[1],shape(e["sect"])) if best else ("N",mem.get(k,"E"+str(k)),shape(e["sect"]))
        grp[key].append(k)
    seen=collections.Counter(k[1] for k in grp if k[0]=="J")
    for key,ks in grp.items():
        pts=[N[E[k]["n"][i]][:2] for k in ks for i in (0,1)]
        dx=max(p[0] for p in pts)-min(p[0] for p in pts); dy=max(p[1] for p in pts)-min(p[1] for p in pts)
        if dx>=dy: pts.sort(key=lambda p:(p[0],p[1]))
        else: pts.sort(key=lambda p:(p[1],p[0]))
        a,b=pts[0],pts[-1]; L=sum(math.dist(N[E[k]["n"][0]],N[E[k]["n"][1]]) for k in ks); lv="2F" if abs(N[E[ks[0]]["n"][0]][2]-3.95)<0.01 else "RF"
        diag=dx>0.3 and dy>0.3
        if key[0]=="J":
            s=J3B[key[1]]; whole=seen[key[1]]==1 and abs(L-s["span"])<0.08
            if whole: line,frm,to=s["line"],s["frm"],s["to"]
            elif diag: line,frm,to=s["line"],f"({a[0]:.2f}, {a[1]:.2f})",f"({b[0]:.2f}, {b[1]:.2f})"
            else:
                line=s["line"]; ax="x" if dx>=dy else "y"; i=0 if ax=="x" else 1
                # keep the REV-J3 direction of reading (its From end first)
                rev=(s["a"][i]>s["b"][i]); p,q=(b,a) if rev else (a,b); frm,to=gname(p[i],ax),gname(q[i],ax)
            old=s["j3"]; order=key[1]
        else:
            ax="x" if dx>=dy else "y"; i=0 if ax=="x" else 1
            line=gname(a[1],"y") if ax=="x" else gname(a[0],"x"); frm,to=gname(a[i],ax),gname(b[i],ax); old=None; order=1000+len(beams)
            if diag: line="diagonal"; frm,to=f"({a[0]:.2f}, {a[1]:.2f})",f"({b[0]:.2f}, {b[1]:.2f})"
        beams.append(dict(level=lv,line=line,frm=frm,to=to,span=round(L,2),a=list(a),b=list(b),old=old,new=key[2],changed=(old!=key[2]),isnew=old is None,elems=sorted(ks),order=order,
                          oldtxt=("not listed" if set(int(x) for x in ks)<=UNLISTED else "new member")))
    missing=[(s["level"],s["line"],s["frm"],s["to"],s["j3"]) for i,s in enumerate(J3B) if i not in seen]
    for m in missing: log.append(("REV-J3 span with no model element",)+m)
    beams.sort(key=lambda r:(r["order"],r["a"]))
    return cols,beams,log
if __name__=="__main__":
    cols,beams,log=build(json.load(open(sys.argv[1])))
    print(len(cols),"column storeys, changed",sum(c["changed"] for c in cols),"|",len(beams),"beam rows, changed",sum(b["changed"] and not b["isnew"] for b in beams),"new",sum(b["isnew"] for b in beams))
    for l in log: print("  LOG",l)
    for b in beams:
        if b["isnew"] or len(b["elems"])==0: print("  NEW",b["level"],b["line"],b["frm"],b["to"],b["span"],b["new"],b["elems"])
    c=collections.Counter((b["old"],b["new"]) for b in beams); print(sorted(c.items(),key=lambda x:-x[1])[:40])
    print("column changes:",collections.Counter((c["old"],c["new"]) for c in cols))
