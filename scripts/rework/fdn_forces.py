"""Pedestals and footing (tie) beams of the model open in MIDAS: geometry, the steel column on each pedestal, and the force
envelope under the concrete strength combinations (LCOM-CONC, ACTIVE STRENGTH). Usage: py rework/fdn_forces.py <tag>
-> rework/<tag>_fdn.json"""
import json, sys, collections
from midas import api
tag=sys.argv[1]
S={int(k):v for k,v in api("GET","/db/SECT")[1]["SECT"].items()}; E={int(k):v for k,v in api("GET","/db/ELEM")[1]["ELEM"].items()}
N={int(k):(v["X"],v["Y"],v["Z"]) for k,v in api("GET","/db/NODE")[1]["NODE"].items()}; FR=api("GET","/db/FRLS")[1].get("FRLS",{})
LC=api("GET","/db/LCOM-CONC")[1]["LCOM-CONC"]; combos=[v["NAME"] for v in LC.values() if v.get("ACTIVE")=="STRENGTH"]
desc={v["NAME"]:v.get("DESC","") for v in LC.values()}
print(f"[{tag}] concrete combinations: {len(LC)} ({len(combos)} strength); active kinds",dict(collections.Counter(v.get('ACTIVE') for v in LC.values())))
conc=[k for k,e in E.items() if e["TYPE"]=="BEAM" and e["MATL"]==2]
ped=[k for k in conc if abs(N[E[k]["NODE"][0]][2]-N[E[k]["NODE"][1]][2])>0.05]; tb=[k for k in conc if k not in ped]
print(f"[{tag}] concrete line elements {len(conc)}: pedestal pieces {len(ped)}, footing-beam elements {len(tb)}; sections",dict(collections.Counter(S[E[k]['SECT']]['SECT_NAME'] for k in conc)))
rows={}
for i in range(0,len(combos),12):
    arg={"TABLE_NAME":"T","TABLE_TYPE":"BEAMFORCE","UNIT":{"FORCE":"kN","DIST":"m"},"STYLES":{"FORMAT":"Fixed","PLACE":2},
         "COMPONENTS":["Elem","Load","Part","Axial","Shear-y","Shear-z","Torsion","Moment-y","Moment-z"],"NODE_ELEMS":{"KEYS":conc},
         "LOAD_CASE_NAMES":[c+"(CBC)" for c in combos[i:i+12]],"PARTS":["PartI","Part1/4","Part2/4","Part3/4","PartJ"]}
    t=api("POST","/post/TABLE",{"Argument":arg},timeout=600)[1]
    if "T" not in t: print("   table error",json.dumps(t)[:200]); break
    H=t["T"]["HEAD"]; ix=[H.index(c) for c in ("Elem","Load","Part","Axial","Shear-y","Shear-z","Torsion","Moment-y","Moment-z")]
    for r in t["T"]["DATA"]:
        rows.setdefault(int(r[ix[0]]),[]).append((r[ix[1]].split("(")[0],r[ix[2]])+tuple(float(r[j]) for j in ix[3:]))
print(f"[{tag}] force rows for {len(rows)} elements, {sum(len(v) for v in rows.values())} rows")
steel_at={}
for k,e in E.items():
    if e["TYPE"]=="BEAM" and e["MATL"]==1 and S[e["SECT"]]["SECT_NAME"].endswith("_col"):
        for n in e["NODE"][:2]: steel_at.setdefault(n,[]).append(k)
RG=api("GET","/db/RIGD")[1].get("RIGD",{}); slave={}
for m,v in RG.items():
    for it in v["ITEMS"]:
        for s in it["S_NODE"]: slave[s]=int(m)
out=dict(ped={},tb={},desc=desc)
# pedestals: group the pieces by plan position
byxy=collections.defaultdict(list)
for k in ped:
    a,b=E[k]["NODE"][:2]; byxy[(round(N[a][0],3),round(N[a][1],3))].append(k)
for xy,ks in sorted(byxy.items()):
    ks=sorted(ks,key=lambda k:min(N[E[k]["NODE"][0]][2],N[E[k]["NODE"][1]][2])); top=max((n for k in ks for n in E[k]["NODE"][:2]),key=lambda n:N[n][2]); ztop=N[top][2]
    col=None
    for n,cs in steel_at.items():
        if abs(N[n][0]-xy[0])<0.02 and abs(N[n][1]-xy[1])<0.02 and N[n][2]<0.5:
            c=min(cs,key=lambda c:min(N[E[c]["NODE"][0]][2],N[E[c]["NODE"][1]][2])); col=(S[E[c]["SECT"]]["SECT_NAME"],E[c].get("ANGLE",0),round(min(N[E[c]["NODE"][0]][2],N[E[c]["NODE"][1]][2]),2),n==top or slave.get(n)==top or slave.get(top)==n)
    env=dict(Pmax=0,Pmin=0,V2=0,V3=0,M2=0,M3=0,T=0)
    for k in ks:
        for lc,part,P,Vy,Vz,Tq,My,Mz in rows.get(k,[]):
            env["Pmax"]=min(env["Pmax"],P); env["Pmin"]=max(env["Pmin"],P)
            for key,val in (("V2",Vy),("V3",Vz),("M2",My),("M3",Mz),("T",Tq)):
                if abs(val)>abs(env[key]): env[key]=val; env[key+"_lc"]=lc
    rel={k:(FR[str(k)]["ITEMS"][0]["FLAG_I"],FR[str(k)]["ITEMS"][0]["FLAG_J"]) for k in ks if str(k) in FR}
    out["ped"][f"{xy[0]},{xy[1]}"]=dict(elems=ks,sect=S[E[ks[-1]]["SECT"]]["SECT_NAME"],ang=E[ks[-1]].get("ANGLE",0),z=[round(min(N[n][2] for k in ks for n in E[k]["NODE"][:2]),2),round(ztop,2)],col=col,env=env,rel=rel)
# footing beams: chain collinear elements between pedestal tops
pedtop={}
for xy,ks in byxy.items():
    top=max((n for k in ks for n in E[k]["NODE"][:2]),key=lambda n:N[n][2]); pedtop[top]=xy
adj=collections.defaultdict(list)
for k in tb:
    a,b=E[k]["NODE"][:2]; adj[a].append(k); adj[b].append(k)
seen=set(); spans=[]
for k in sorted(tb):
    if k in seen: continue
    chain=[k]; seen.add(k); ends=list(E[k]["NODE"][:2])
    for side in (0,1):
        n=ends[side]; cur=k
        while n not in pedtop and len(adj[n])==2:
            nxt=[x for x in adj[n] if x!=cur][0]
            if nxt in seen: break
            seen.add(nxt); chain.append(nxt); cur=nxt; a,b=E[nxt]["NODE"][:2]; n=b if a==n else a
        ends[side]=n
    spans.append((chain,ends))
for chain,ends in spans:
    a,b=N[ends[0]],N[ends[1]]; L=sum((a[i]-b[i])**2 for i in range(3))**0.5; sec=sorted({S[E[k]["SECT"]]["SECT_NAME"] for k in chain})
    env=dict(Mneg=0,Mpos=0,V=0,P_t=0,P_c=0,T=0,Mz=0)
    for k in chain:
        for lc,part,P,Vy,Vz,Tq,My,Mz in rows.get(k,[]):
            if My<env["Mneg"]: env["Mneg"]=My; env["Mneg_lc"]=lc
            if My>env["Mpos"]: env["Mpos"]=My; env["Mpos_lc"]=lc
            if abs(Vz)>abs(env["V"]): env["V"]=Vz; env["V_lc"]=lc
            env["P_t"]=max(env["P_t"],P); env["P_c"]=min(env["P_c"],P); env["T"]=max(env["T"],abs(Tq)); env["Mz"]=max(env["Mz"],abs(Mz))
    rel={k:(FR[str(k)]["ITEMS"][0]["FLAG_I"],FR[str(k)]["ITEMS"][0]["FLAG_J"]) for k in chain if str(k) in FR}
    out["tb"][str(chain[0])]=dict(elems=chain,sect=sec,a=[round(x,3) for x in a],b=[round(x,3) for x in b],L=round(L,3),ends_on_pedestal=[ends[0] in pedtop,ends[1] in pedtop],env=env,rel=rel,ang=E[chain[0]].get("ANGLE",0))
json.dump(out,open(f"rework/{tag}_fdn.json","w"))
print(f"[{tag}] PEDESTALS ({len(out['ped'])}): position | section angle | steel column on it | Pu compression / tension | V2 V3 | M2 M3 (kN, kN.m) | releases")
for xy,p in out["ped"].items():
    e=p["env"]; print(f"   ({xy:13s}) {p['sect']:13s} {p['ang']:3.0f} z{p['z']} col {p['col']} | P {e['Pmax']:8.1f} / {e['Pmin']:7.1f} | V {e['V2']:7.1f} {e['V3']:7.1f} | M {e['M2']:7.1f} {e['M3']:7.1f} | {list(p['rel'].values())}")
print(f"[{tag}] FOOTING BEAMS ({len(out['tb'])} spans): first elem | section | from - to | L | M- M+ | V | axial T / C | torsion | weak-axis M | releases")
for k,t in sorted(out["tb"].items(),key=lambda kv:(kv[1]["sect"],-kv[1]["L"])):
    e=t["env"]; print(f"   {k:5s} n{len(t['elems'])} {'/'.join(t['sect']):13s} ({t['a'][0]:5.2f},{t['a'][1]:5.2f})-({t['b'][0]:5.2f},{t['b'][1]:5.2f}) L {t['L']:5.2f} {t['ends_on_pedestal']} | M {e['Mneg']:7.1f} {e['Mpos']:7.1f} | V {e['V']:7.1f} | P {e['P_t']:6.1f} {e['P_c']:7.1f} | T {e['T']:5.1f} | Mz {e['Mz']:5.1f} | {sorted(set(t['rel'].values()))}")
