"""Beams over the chevrons, NSCP 526.4.1, on the what-if copy without braces: 1.486D + L + unbalanced force, axial from the legs, H1-1.
py rework/ub_check.py <tag>"""
import sys,json,math
sys.path.insert(0,"rework"); from midas import api
from screen import caps,h1
from shapes import props
tag=sys.argv[1]; E=api("GET","/db/ELEM")[1]["ELEM"]; M=api("GET","/db/MEMB")[1]["MEMB"]; S=api("GET","/db/SECT")[1]["SECT"]; N=api("GET","/db/NODE")[1]["NODE"]
import glob,os
for f in sorted(glob.glob(f"rework/{tag}_beam_*.json")):
    nm=os.path.basename(f)[len(tag)+6:-5]; d=json.load(open(f)); ap=d["apex"]
    el=[k for k,e in E.items() if any(math.dist([N[str(n)][q] for q in "XYZ"],ap)<.01 for n in e["NODE"][:2]) and abs(N[str(e["NODE"][0])]["Z"]-N[str(e["NODE"][1])]["Z"])<.01]
    i=1 if nm!="1GF" else 0; ax="XY"[i]; el=[k for k in el if abs(N[str(E[k]["NODE"][0])][ax]-N[str(E[k]["NODE"][1])][ax])>.1]
    ks=next((m["AELEM"] for m in M.values() if int(el[0]) in m["AELEM"]),[int(x) for x in el])
    a={"TABLE_NAME":"T","TABLE_TYPE":"BEAMFORCE","UNIT":{"FORCE":"kN","DIST":"m"},"STYLES":{"FORMAT":"Fixed","PLACE":3},"COMPONENTS":["Elem","Load","Part","Shear-z","Moment-y"],"NODE_ELEMS":{"KEYS":ks},"LOAD_CASE_NAMES":[c+"(ST)" for c in("DL","SDL","WALL","LL","LLS","UB"+nm)]}
    t=api("POST","/post/TABLE",{"Argument":a},timeout=300)[1]["T"]; H=t["HEAD"]; X=[H.index(c) for c in("Elem","Load","Part","Shear-z","Moment-y")]; P={}
    for r in t["DATA"]: P.setdefault((r[X[0]],r[X[2]]),{})[r[X[1]].split("(")[0]]=(float(r[X[3]]),float(r[X[4]]))
    g=lambda v,j:1.486*(v["DL"][j]+v["SDL"][j]+v["WALL"][j])+v["LL"][j]+v["LLS"][j]
    w=max(P.items(),key=lambda q:abs(g(q[1],1)+q[1]["UB"+nm][1])); vz=max(abs(g(v,0)+v["UB"+nm][0]) for v in P.values()); m=g(w[1],1)+w[1]["UB"+nm][1]
    me=min(g(v,1)+v["UB"+nm][1] for v in P.values()); sh=S[str(E[str(ks[0])]["SECT"])]["SECT_NAME"]
    c=caps(sh.upper(),d["span"]*500,d["span"]*1000); pr=d["P"]/c[0]; u=pr+8/9*m/c[2] if pr>=.2 else pr/2+m/c[2]
    print(f"{nm:5} {sh} members {ks} | gravity {g(w[1],1):.0f} + unbalanced {w[1]['UB'+nm][1]:.0f} = M {m:.0f} kN.m (end {me:.0f}) / phi Mn {c[2]:.0f}; axial {d['P']:.0f} / {c[0]:.0f} -> {u:.2f} | shear {vz:.0f} / {c[4]:.0f} = {vz/c[4]:.2f}")
