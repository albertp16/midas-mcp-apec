"""Strip the foundation from the model open in MIDAS (the fixed-base copy: it must already have no rigid links): footing
plates, pedestals, footing beams, then every node left without an element below level 0. A node takes its springs,
supports and nodal loads with it; an element its beam loads. One DELETE per item (a DELETE with a body wipes the whole
collection), 4 at a time. Usage: py rework/strip_foundation.py"""
import json, time, collections
from concurrent.futures import ThreadPoolExecutor
from midas import api
assert api("GET","/db/RIGD")[1]=={"message":""},"this is not the fixed-base copy (it still has rigid links)"
def run(coll,ids):
    def one(k):
        for _ in range(3):
            s,d=api("DELETE",f"/db/{coll}/{k}",timeout=120)
            if isinstance(d,dict) and coll in d: return True
            time.sleep(1)
        return False
    t=time.time(); bad=[]
    for i in range(0,len(ids),200):
        part=ids[i:i+200]
        with ThreadPoolExecutor(4) as ex: ok=list(ex.map(one,part))
        bad+=[k for k,o in zip(part,ok) if not o]; print(f"   {coll}: {min(i+200,len(ids))}/{len(ids)} deleted, {len(bad)} failed, {time.time()-t:.0f} s",flush=True)
    return bad
E={int(k):v for k,v in api("GET","/db/ELEM")[1]["ELEM"].items()}
fe=sorted(k for k,e in E.items() if e["TYPE"]=="PLATE" or e.get("MATL")==2); print("foundation elements to delete:",len(fe),flush=True)
bad=run("ELEM",fe); print("elements not deleted:",bad,flush=True)
E={int(k):v for k,v in api("GET","/db/ELEM")[1]["ELEM"].items()}; N={int(k):(v["X"],v["Y"],v["Z"]) for k,v in api("GET","/db/NODE")[1]["NODE"].items()}
used={n for e in E.values() for n in e["NODE"] if n}
fn=sorted(n for n,p in N.items() if p[2]<-0.01 and n not in used); print("free nodes below level 0 to delete:",len(fn),"| kept base nodes:",sorted(n for n,p in N.items() if p[2]<-0.01 and n in used),flush=True)
bad=run("NODE",fn); print("nodes not deleted:",bad,flush=True)
N={int(k):(v["X"],v["Y"],v["Z"]) for k,v in api("GET","/db/NODE")[1]["NODE"].items()}; E={int(k):v for k,v in api("GET","/db/ELEM")[1]["ELEM"].items()}
print("nodes by z:",sorted(collections.Counter(round(p[2],2) for p in N.values()).items()),"| elements:",dict(collections.Counter((e["TYPE"],e.get("MATL")) for e in E.values())))
for c in ("NSPR","CONS","RIGD"): print(c,len(api("GET","/db/"+c)[1].get(c,{})))
CN=api("GET","/db/CNLD")[1].get("CNLD",{}); print("CNLD by case:",dict(collections.Counter(it["LCNAME"] for v in CN.values() for it in v["ITEMS"])))
B=api("GET","/db/BMLD")[1].get("BMLD",{}); print("BMLD by case:",dict(collections.Counter(it["LCNAME"] for v in B.values() for it in v["ITEMS"])))
print("DONE",flush=True)
