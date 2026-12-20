"""Braces in the fixed-base model open in MIDAS: makes the apex nodes (splits the beam, its loads, releases, design member, groups and
lengths follow), the HSS section (stiffness factors of the steel) and A500-46, then one truss element per brace leg.
Usage: py rework/add_brace.py <config.json> <tag> [base tag of the groups / releases]
config = {"open": file to copy, "saveas": new file, "legs": [[name, section, [x,y,z] foot, [x,y,z] top], ...]}
writes rework/groups_<tag>.json, frls_<tag>.json, braces_<tag>.json"""
import sys, json, math, copy
from midas import api
cfg=json.load(open(sys.argv[1])); tag=sys.argv[2]; base=sys.argv[3] if len(sys.argv)>3 else "J"
def bad(r): return r[0]!=200 or (isinstance(r[1],dict) and "error" in r[1])
def get(c): return api("GET","/db/"+c)[1].get(c,{})
def put(c,recs):
    r=api("PUT","/db/"+c,{"Assign":recs},timeout=300); b=get(c); miss=[k for k,v in recs.items() if str(k) not in b and not (c=="FRLS" and all(set(i["FLAG_I"]+i["FLAG_J"])=={"0"} for i in v["ITEMS"]))]      # an all-zero release is not stored: no release
    assert not bad(r) and not miss,(c,str(r)[:300],miss); return b
if cfg.get("open"): print("OPEN",api("POST","/doc/OPEN",{"Argument":cfg["open"]},timeout=600)[1])
if cfg.get("saveas"): print("SAVEAS",api("POST","/doc/SAVEAS",{"Argument":cfg["saveas"]},timeout=300)[1])
N,E,S,SF,FR,BM,MB,LG,GR,M,CN=[get(c) for c in ("NODE","ELEM","SECT","SECF","FRLS","BMLD","MEMB","LENG","GRUP","MATL","CNLD")]
assert not any(e["TYPE"] in("PLATE","TRUSS") for e in E.values()),"foundation or braces already in this model"
G=json.load(open(f"rework/groups_{base}.json")); nid=max(map(int,N)); eid=max(map(int,E)); P=lambda n:(N[str(n)]["X"],N[str(n)]["Y"],N[str(n)]["Z"])
def find(p):
    for k in N:
        if math.dist(P(k),p)<0.002: return int(k)
def split(p):
    """node at p on a beam: split the beam there"""
    global nid,eid
    for k,e in list(E.items()):
        a,b=P(e["NODE"][0]),P(e["NODE"][1]); L=math.dist(a,b)
        if abs(a[2]-b[2])>0.01 or math.dist(a,p)+math.dist(p,b)-L>1e-4: continue
        f=math.dist(a,p)/L; nid+=1; eid+=1; N[str(nid)]=dict(X=round(p[0],4),Y=round(p[1],4),Z=round(p[2],4)); j=e["NODE"][1]
        e2=copy.deepcopy(e); e2["NODE"][0]=nid; e["NODE"][1]=nid; E[str(eid)]=e2; nw=str(eid)
        new["NODE"][nid]=N[str(nid)]; new["ELEM"][k]=e; new["ELEM"][eid]=e2
        if k in FR:
            it=FR[k]["ITEMS"][0]; a1=copy.deepcopy(it); b1=copy.deepcopy(it); a1["FLAG_J"]="0000000"; b1["FLAG_I"]="0000000"
            FR[k]={"ITEMS":[a1]}; FR[nw]={"ITEMS":[b1]}; new["FRLS"][k]=FR[k]; new["FRLS"][eid]=FR[nw]
        if k in BM:
            A,B=[],[]
            for it in BM[k]["ITEMS"]:
                assert it["TYPE"]=="UNILOAD" and it["P"][2:]==[0,0] and it["P"][0]==it["P"][1],("load type",k,it)
                d0,d1=it["D"][:2]
                for lo,hi,out in((0,f,A),(f,1,B)):
                    u,v=max(d0,lo),min(d1,hi)
                    if v-u>1e-6: x=copy.deepcopy(it); x["D"]=[round((u-lo)/(hi-lo),5),round((v-lo)/(hi-lo),5),0,0]; out.append(x)
            for q,kk in((A,k),(B,nw)):
                for i,x in enumerate(q): x["ID"]=i+1
                BM[kk]={"ITEMS":q}
                if q: new["BMLD"][kk]=BM[kk]
            tot=lambda kk,l:sum(x["P"][0]*(x["D"][1]-x["D"][0])*l for x in BM[kk]["ITEMS"]); print(f"   split {k} at {f:.4f}: load {tot(k,L*f)+tot(nw,L*(1-f)):.3f} kN on the two pieces")
        for mk,m in MB.items():
            if int(k) in m["AELEM"]: i=m["AELEM"].index(int(k)); m["AELEM"].insert(i+1,eid); new["MEMB"][mk]=m; break
        else:
            mk=str(max([int(x) for x in list(MB)+list(new["MEMB"])])+1); MB[mk]={"AELEM":[int(k),eid],"bREVERSE":False}; new["MEMB"][mk]=MB[mk]
        if k in LG: LG[nw]=copy.deepcopy(LG[k]); new["LENG"][eid]=LG[nw]
        for gk,g in GR.items():
            if int(k) in g["E_LIST"]: g["E_LIST"]=sorted(g["E_LIST"]+[eid]); new["GRUP"][gk]=g
        for g,ks in G.items():
            if k in ks: ks.insert(ks.index(k)+1,nw)
        print(f"   node {nid} at {p}: {S[str(e['SECT'])]['SECT_NAME']} {k} -> {k} + {eid}"); return nid
    raise SystemExit(f"no beam at {p}")
new={c:{} for c in("NODE","ELEM","FRLS","BMLD","MEMB","LENG","GRUP")}; legs=[]
for nm,sec,a,b in cfg["legs"]: legs.append((nm,sec,find(a) or split(a),find(b) or split(b)))
mat=next((k for k,v in M.items() if v["NAME"]=="A500-46"),None)
if not mat:
    mat=str(max(map(int,M))+1); r=copy.deepcopy(M["1"]); r["NAME"]="A500-46"; r["PARAM"][0]["DB"]="A500-46"; put("MATL",{mat:r}); print("   material",mat,json.dumps(get("MATL")[mat])[:260])
tb=next(k for k,v in S.items() if v["SECT_NAME"].startswith("W") and k in SF); sid={}
for sec in sorted({l[1] for l in legs}):
    h,b,t=[float(x)/1000 for x in sec.replace("HSS","").split("x")]; i=str(max(map(int,S))+1)
    r={"SECTTYPE":"DBUSER","SECT_NAME":sec,"SECT_BEFORE":{"USE_SHEAR_DEFORM":True,"SHAPE":"B","DATATYPE":2,"OFFSET_PT":"CC","SECT_I":{"vSIZE":[h,b,t,t]}}}
    S[i]=r; put("SECT",{i:r}); put("SECF",{i:SF[tb]}); sid[sec]=i; print("   section",i,sec,json.dumps(get("SECT")[i]["SECT_BEFORE"].get("SECT_I"))[:120])
for c in("NODE","ELEM","FRLS","BMLD","MEMB","LENG","GRUP"):
    if c=="MEMB":                                            # a PUT on an existing design member answers "Duplicated Data": delete it first
        old=get("MEMB"); [api("DELETE",f"/db/MEMB/{k}") for k in new[c] if str(k) in old]
    if c=="BMLD":                                            # a PUT merges by item ID: items beyond the new list would stay on the beam
        old=get("BMLD"); [api("DELETE",f"/db/BMLD/{k}") for k in new[c] if str(k) in old]
    if new[c]: put(c,{str(k):v for k,v in new[c].items()})
print("   design members:",len(get("MEMB")),{k:get("MEMB")[str(k)]["AELEM"] for k in new["MEMB"]})
if cfg.get("release"):
    rl={k:{"ITEMS":[{"ID":1,"GROUP_NAME":"","bVALUE":False,"FLAG_I":a,"VALUE_I":[0]*7,"FLAG_J":b,"VALUE_J":[0]*7}]} for k,(a,b) in cfg["release"].items()}
    for k in rl: api("DELETE",f"/db/FRLS/{k}")
    put("FRLS",rl); now=get("FRLS"); z="0000000"
    for k,(a,b) in cfg["release"].items():
        i=now.get(k,{"ITEMS":[{"FLAG_I":z,"FLAG_J":z}]})["ITEMS"][0]; assert (i["FLAG_I"],i["FLAG_J"])==(a,b),(k,i)
    print("   releases rewritten:",len(rl))
if cfg.get("member"):
    for g,ks in cfg["member"].items():                       # design member g now has these elements
        old=[q for q,es in G.items() if set(es)&set(ks)]
        for q in old: G.pop(q)
        G[g]=list(ks); cur=get("MEMB")
        for mk,m in cur.items():
            if set(map(str,m["AELEM"]))&set(ks): api("DELETE",f"/db/MEMB/{mk}")
        cur=get("ELEM"); sc={k:dict(cur[k],SECT=cur[ks[-1]]["SECT"]) for k in ks if cur[k]["SECT"]!=cur[ks[-1]]["SECT"]}
        if sc: put("ELEM",sc); print("   same shape along the member:",list(sc))       # MIDAS: one design member = one property
        mk=str(max(map(int,get("MEMB")))+1); put("MEMB",{mk:{"AELEM":[int(k) for k in ks],"bREVERSE":False}}); print("   design member",g,"->",ks,"(MEMB",mk+")")
br={}; rec={}
for nm,sec,a,b in legs:
    eid+=1; rec[str(eid)]={"TYPE":"TRUSS","MATL":int(mat),"SECT":int(sid[sec]),"NODE":[a,b,0,0,0,0,0,0],"ANGLE":cfg.get("angle",0),"STYPE":0}; br[str(eid)]=dict(name=nm,sect=sec,nodes=[a,b],p=[P(a),P(b)],L=math.dist(P(a),P(b)))
put("ELEM",rec); gk=str(max(map(int,GR))+1); put("GRUP",{gk:{"NAME":"BRACE","P_TYPE":0,"E_LIST":[int(k) for k in rec]}})
FRn=get("FRLS"); json.dump(G,open(f"rework/groups_{tag}.json","w")); json.dump(FRn,open(f"rework/frls_{tag}.json","w")); json.dump(br,open(f"rework/braces_{tag}.json","w"),indent=1)
E2=get("ELEM"); print(f"nodes {len(get('NODE'))}, elements {len(E2)}, braces {len(br)}"); [print("   ",k,v["name"],v["sect"],[[round(c,2) for c in p] for p in v["p"]],f"L {v['L']:.2f}",E2[k]["TYPE"]) for k,v in br.items()]
