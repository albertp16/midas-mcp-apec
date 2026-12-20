"""Fixed-base copy, after strip_foundation.py: fixed supports on the 25 steel column bases, the foundation's load cases
out of the combinations / mass / P-Delta and deleted, unused foundation properties deleted, analyse, save.
Usage: py rework/fixed_base.py <level>     level = -0.6 (bases where the steel starts) or 0 (bases moved up to level 0)"""
import sys, json, time, collections
from midas import api
ZB=float(sys.argv[1]); FDN=("FDN","SOIL","WALLG")
def chk(what,r):
    s,d=r; bad=(s!=200) or (isinstance(d,dict) and ("error" in d or (d.get("message") not in (None,"") and "complete" not in str(d.get("message")))))
    print(f"   {what}: {s} {'!! '+json.dumps(d)[:300] if bad else 'ok'}",flush=True); return not bad
E={int(k):v for k,v in api("GET","/db/ELEM")[1]["ELEM"].items()}; N={int(k):v for k,v in api("GET","/db/NODE")[1]["NODE"].items()}
assert not any(e["TYPE"]=="PLATE" or e.get("MATL")==2 for e in E.values()),"foundation elements still there"
base=sorted(n for n,v in N.items() if v["Z"]<0.5); assert len(base)==25,base
print("base nodes:",len(base),"at z",sorted({round(N[n]['Z'],3) for n in base}),"| nodes",len(N),"elements",len(E))
FR=api("GET","/db/FRLS")[1].get("FRLS",{}); rel=[]
for k,e in E.items():
    for end,n in enumerate(e["NODE"][:2]):
        if n in base and str(k) in FR:
            f=FR[str(k)]["ITEMS"][0]["FLAG_I" if end==0 else "FLAG_J"]
            if "1" in f: rel.append((k,n,f))
print("releases at the column bases:",rel or "none")
# 1 nodal loads of the foundation cases left on the base nodes
CN=api("GET","/db/CNLD")[1].get("CNLD",{}); n1=0
for n in base:
    r=CN.get(str(n))
    if not r: continue
    keep=[it for it in r["ITEMS"] if it["LCNAME"] not in FDN]
    if len(keep)==len(r["ITEMS"]): continue
    n1+=1; api("DELETE",f"/db/CNLD/{n}")
    if keep:
        for i,it in enumerate(keep,1): it["ID"]=i
        s,d=api("PUT","/db/CNLD",{"Assign":{str(n):{"ITEMS":keep}}}); assert s==200 and "error" not in str(d)[:60],d
print("base nodes cleared of FDN / SOIL nodal loads:",n1)
# 2 base level and supports
if abs(ZB)<1e-9:
    chk("NODE (bases to z = 0)",api("PUT","/db/NODE",{"Assign":{str(n):{"X":N[n]["X"],"Y":N[n]["Y"],"Z":0.0} for n in base}}))
chk("CONS (fixed, 25)",api("PUT","/db/CONS",{"Assign":{str(n):{"ITEMS":[{"ID":1,"CONSTRAINT":"1111110","GROUP_NAME":""}]} for n in base}}))
C=api("GET","/db/CONS")[1].get("CONS",{}); print("   supports now:",collections.Counter(v["ITEMS"][0]["CONSTRAINT"] for v in C.values()))
st=api("GET","/db/STOR")[1]["STOR"]; low=min(st,key=lambda k:st[k]["STORY_LEVEL"])
if abs(st[low]["STORY_LEVEL"]-ZB)>1e-6:
    st[low]["STORY_LEVEL"]=ZB; chk(f"STOR {st[low]['STORY_NAME']} level -> {ZB}",api("PUT","/db/STOR",{"Assign":{low:st[low]}}))
# 3 combinations, mass, P-Delta without the foundation cases
for c in ("LCOM-GEN","LCOM-STEEL","LCOM-CONC"):
    d=api("GET","/db/"+c)[1].get(c,{}); ch={}
    for k,v in d.items():
        t=[x for x in v["vCOMB"] if x["LCNAME"] not in FDN]
        if len(t)!=len(v["vCOMB"]): v["vCOMB"]=t; ch[k]=v
    ks=list(ch); ok=True
    for i in range(0,len(ks),40):
        s,r=api("PUT","/db/"+c,{"Assign":{k:ch[k] for k in ks[i:i+40]}},timeout=300); ok&=(s==200 and "error" not in json.dumps(r)[:200])
        if not ok: print("   !!",c,s,json.dumps(r)[:300]); break
    left=sum(any(x["LCNAME"] in FDN for x in v["vCOMB"]) for v in api("GET","/db/"+c)[1].get(c,{}).values())
    print(f"   {c}: {len(ch)} combinations rewritten, {left} still with a foundation term",flush=True)
for c in ("LTOM","PDEL"):
    d=api("GET","/db/"+c)[1]; t=json.dumps(d); print(f"   {c}: foundation case named in it: {any(f'\"{x}\"' in t for x in FDN)} | {t[:420]}")
# 4 load cases
sl=api("GET","/db/STLD")[1]["STLD"]
for k in sorted(sl,key=int,reverse=True):
    if sl[k]["NAME"] in FDN: chk(f"DELETE STLD {k} {sl[k]['NAME']}",api("DELETE",f"/db/STLD/{k}"))
print("   load cases now:",[v["NAME"] for v in api("GET","/db/STLD")[1]["STLD"].values()])
B=api("GET","/db/BMLD")[1].get("BMLD",{}); CN=api("GET","/db/CNLD")[1].get("CNLD",{})
print("   loads still naming a foundation case:",sum(it["LCNAME"] in FDN for v in list(B.values())+list(CN.values()) for it in v["ITEMS"]))
# 5 unused foundation properties
E={int(k):v for k,v in api("GET","/db/ELEM")[1]["ELEM"].items()}; S=api("GET","/db/SECT")[1]["SECT"]; used={e["SECT"] for e in E.values()}
for k,v in S.items():
    if int(k) not in used and not v["SECT_NAME"].upper().startswith("W"):
        api("DELETE",f"/db/SECF/{k}"); chk(f"DELETE SECT {k} {v['SECT_NAME']}",api("DELETE",f"/db/SECT/{k}"))
for k,v in api("GET","/db/THIK")[1].get("THIK",{}).items(): chk(f"DELETE THIK {k} {v['NAME']}",api("DELETE",f"/db/THIK/{k}"))
M=api("GET","/db/MATL")[1]["MATL"]; um={e["MATL"] for e in E.values()}
for k,v in M.items():
    if int(k) not in um: chk(f"DELETE MATL {k} {v.get('NAME')}",api("DELETE",f"/db/MATL/{k}"))
G=api("GET","/db/GRUP")[1].get("GRUP",{}); N2={int(k) for k in api("GET","/db/NODE")[1]["NODE"]}
for k,v in G.items():
    ne=[x for x in v.get("E_LIST",[]) if x in E]; nn=[x for x in v.get("N_LIST",[]) if x in N2]
    if not ne and not nn: chk(f"DELETE GRUP {k} {v['NAME']} (empty)",api("DELETE",f"/db/GRUP/{k}"))
print("   sections:",{k:v["SECT_NAME"] for k,v in api("GET","/db/SECT")[1]["SECT"].items()})
if "noanal" in sys.argv: sys.exit(0)
t=time.time(); print("ANAL",api("POST","/doc/ANAL",{},timeout=1800)[1],round(time.time()-t,1),"s"); print("SAVE",api("POST","/doc/SAVE",{})[1])
