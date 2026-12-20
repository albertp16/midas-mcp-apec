"""Plan of the second-floor framing of the model open in MIDAS, with the columns below and above, end releases and sections,
and the load each carrier girder takes (shear jumps under 1.2D + 1.6L). Usage: py rework/carrier_map.py <tag> [combo]"""
import json, sys, math, collections
from midas import api
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
tag=sys.argv[1]; combo=sys.argv[2] if len(sys.argv)>2 else "sU002"
N={int(k):(v["X"],v["Y"],v["Z"]) for k,v in api("GET","/db/NODE")[1]["NODE"].items()}
E={int(k):v for k,v in api("GET","/db/ELEM")[1]["ELEM"].items()}; S={int(k):v["SECT_NAME"] for k,v in api("GET","/db/SECT")[1]["SECT"].items()}
FR=api("GET","/db/FRLS")[1]["FRLS"]
def rel(k,end):
    r=FR.get(str(k)); return bool(r) and r["ITEMS"][0]["FLAG_I" if end==0 else "FLAG_J"][4]=="1"
steel={k:e for k,e in E.items() if e["TYPE"]=="BEAM" and S[e["SECT"]].upper().startswith("W")}
Z2=3.95; fl=[]; below=[]; above=[]
for k,e in steel.items():
    a,b=N[e["NODE"][0]],N[e["NODE"][1]]
    if abs(a[2]-Z2)<0.01 and abs(b[2]-Z2)<0.01: fl.append(k)
    elif abs(a[2]-b[2])>0.5:
        if abs(max(a[2],b[2])-Z2)<0.01: below.append(k)
        elif abs(min(a[2],b[2])-Z2)<0.01: above.append(k)
fig,ax=plt.subplots(figsize=(13,19)); col={"W24":"#c0392b","W21":"#d68910","W18":"#2471a3","W16":"#1e8449","W12":"#7f8c8d","W10":"#7f8c8d"}
for k in fl:
    e=steel[k]; a,b=N[e["NODE"][0]],N[e["NODE"][1]]; nm=S[e["SECT"]]; c=col.get(nm[:3].upper(),"k"); lw=3.2 if nm.upper().startswith("W24") else 2.0 if nm[:3].upper() in ("W21","W18") else 0.9
    ax.plot([a[0],b[0]],[a[1],b[1]],color=c,lw=lw,zorder=2)
    for end,(p,q) in enumerate(((a,b),(b,a))):
        if rel(k,end):
            d=math.dist(p[:2],q[:2]); ax.plot(p[0]+(q[0]-p[0])*0.12/d,p[1]+(q[1]-p[1])*0.12/d,"o",ms=3.5,mfc="w",mec=c,zorder=4)
    if lw>1.5: ax.text((a[0]+b[0])/2,(a[1]+b[1])/2,f"{nm}\n{k}",fontsize=5.5,ha="center",va="center",color=c,zorder=5,bbox=dict(fc="w",ec="none",pad=0.3,alpha=0.8))
bx={(round(N[steel[k]["NODE"][0]][0],2),round(N[steel[k]["NODE"][0]][1],2)) for k in below}
for k in below:
    x,y=N[steel[k]["NODE"][0]][:2]; ax.plot(x,y,"s",ms=11,mfc="#34495e",mec="k",zorder=6); ax.text(x+0.15,y+0.18,S[steel[k]["SECT"]].replace("_col",""),fontsize=5.5,zorder=7)
for k in above:
    x,y=N[steel[k]["NODE"][0]][:2]; planted=(round(x,2),round(y,2)) not in bx
    ax.plot(x,y,"o",ms=15 if planted else 7,mfc="none",mec="#8e44ad" if planted else "#27ae60",mew=2.2 if planted else 1.2,zorder=7)
    if planted: ax.text(x-0.15,y-0.3,f"planted {S[steel[k]['SECT']].replace('_col','')} ({x:.2f},{y:.2f})",fontsize=6,color="#8e44ad",ha="right",zorder=8)
ax.set_aspect("equal"); ax.grid(alpha=0.25); ax.set_title(f"{tag}: second floor (z = 3.95). Squares = columns below, green rings = columns continuing up, purple rings = planted columns; open dots = moment releases")
fig.savefig(f"rework/{tag}_plan2F.png",dpi=140,bbox_inches="tight")
# planted columns: axial under the combination
pl=[k for k in above if (round(N[steel[k]["NODE"][0]][0],2),round(N[steel[k]["NODE"][0]][1],2)) not in bx]
arg={"TABLE_NAME":"T","TABLE_TYPE":"BEAMFORCE","UNIT":{"FORCE":"kN","DIST":"m"},"STYLES":{"FORMAT":"Fixed","PLACE":1},"COMPONENTS":["Elem","Load","Part","Axial","Shear-z","Moment-y"],
     "NODE_ELEMS":{"KEYS":pl+[k for k in fl if S[steel[k]["SECT"]].upper().startswith("W24")]},"LOAD_CASE_NAMES":[combo+"(CBS)"],"PARTS":["PartI","PartJ"]}
t=api("POST","/post/TABLE",{"Argument":arg},timeout=300)[1]["T"]; H=t["HEAD"]; rows=collections.defaultdict(dict)
for r in t["DATA"]: rows[int(r[H.index("Elem")])][r[H.index("Part")][0]]=(float(r[H.index("Axial")]),float(r[H.index("Shear-z")]),float(r[H.index("Moment-y")]))
print(f"[{tag}] planted columns, axial under {combo} (kN):")
for k in pl: print(f"   elem {k} at ({N[steel[k]['NODE'][0]][0]:.2f},{N[steel[k]['NODE'][0]][1]:.2f}) {S[steel[k]['SECT']]}: {rows[k]['I'][0]:.0f}")
print(f"[{tag}] W24 floor elements under {combo}: ends, shear and moment at I / J")
for k in sorted((k for k in fl if S[steel[k]['SECT']].upper().startswith('W24')),key=lambda k:(S[steel[k]['SECT']],N[steel[k]['NODE'][0]][1],N[steel[k]['NODE'][0]][0])):
    a,b=N[steel[k]["NODE"][0]],N[steel[k]["NODE"][1]]; r=rows[k]
    print(f"   {k} {S[steel[k]['SECT']]:8s} ({a[0]:5.2f},{a[1]:5.2f})-({b[0]:5.2f},{b[1]:5.2f}) {'P' if rel(k,0) else 'F'}{'P' if rel(k,1) else 'F'}  V {r['I'][1]:7.0f} / {r['J'][1]:7.0f}   M {r['I'][2]:7.0f} / {r['J'][2]:7.0f}")
