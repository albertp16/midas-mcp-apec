"""Add the stiffener beam Abi asked for (ST-04, bay between grids 6 and 8) as the user drew it: along X on the
grid-7 line (y = 12.431 m), from the beam on x = 7.70 to the edge beam on x = 16.00, second floor.
Four pinned W12x16 segments between the five north-south beams it meets; each of those is split at the new
joint, keeping its end releases, unbraced length, design member and line loads."""
import json, time
from midas import api
Y=12.431; Z=3.95
def ok(s,d,what): print(f"  {what}: {s}",str(d)[:160] if isinstance(d,dict) and "error" in d else "ok")
N=api("GET","/db/NODE")[1]["NODE"]; EL=api("GET","/db/ELEM")[1]["ELEM"]; FR=api("GET","/db/FRLS")[1]["FRLS"]
LG=api("GET","/db/LENG")[1]["LENG"]; MB=api("GET","/db/MEMB")[1]["MEMB"]; BM=api("GET","/db/BMLD")[1]["BMLD"]
if any(abs(v["Z"]-Z)<1e-6 and abs(v["Y"]-Y)<1e-6 and v["X"]>7.6 for v in N.values()): raise SystemExit("already added")
split=["2571","2572","2573","2574","2575"]; nn=max(map(int,N)); ne=max(map(int,EL))
nodes={}; elems={}; frls={}; leng={}; bmld={}; newnode=[]; pair={}
for k in split:
    e=EL[k]; a,b=e["NODE"][0],e["NODE"][1]; assert abs(N[str(a)]["X"]-N[str(b)]["X"])<1e-6 and N[str(a)]["Y"]<Y<N[str(b)]["Y"]
    nn+=1; ne+=1; nodes[str(nn)]={"X":N[str(a)]["X"],"Y":Y,"Z":Z}; newnode.append(nn); pair[k]=str(ne)
    elems[k]=dict(e,NODE=[a,nn]+e["NODE"][2:]); elems[str(ne)]=dict(e,NODE=[nn,b]+e["NODE"][2:])
    if k in FR:
        it=FR[k]["ITEMS"][0]; fi,fj=it["FLAG_I"],it["FLAG_J"]
        if fj!="0000000": frls[str(ne)]={"ITEMS":[dict(it,FLAG_I="0000000",FLAG_J=fj)]}
        frls[k]={"ITEMS":[dict(it,FLAG_J="0000000")]} if fi!="0000000" else None
    if k in LG: leng[str(ne)]=LG[k]
    if k in BM:
        assert all(i["D"][:2]==[0,1] and i["P"][0]==i["P"][1] for i in BM[k]["ITEMS"]),"non-uniform line load: split by hand"
        bmld[str(ne)]=BM[k]
new=[]
for a,b in zip(newnode,newnode[1:]):
    ne+=1; elems[str(ne)]={"TYPE":"BEAM","MATL":1,"SECT":1,"NODE":[a,b,0,0,0,0,0,0],"ANGLE":0,"STYPE":0}; new.append(ne)
    frls[str(ne)]={"ITEMS":[{"ID":1,"GROUP_NAME":"","bVALUE":False,"FLAG_I":"0000110","VALUE_I":[0]*7,"FLAG_J":"0000110","VALUE_J":[0]*7}]}
ok(*api("PUT","/db/NODE",{"Assign":nodes}),f"nodes {list(nodes)}")
ok(*api("PUT","/db/ELEM",{"Assign":elems}),f"elements: 5 split (new {list(pair.values())}), stiffener beam {new}")
for k,v in frls.items():
    if v is None: ok(*api("DELETE","/db/FRLS/"+k),f"release record {k} removed (both ends now continuous)")
ok(*api("PUT","/db/FRLS",{"Assign":{k:v for k,v in frls.items() if v}}),"end releases")
if leng: ok(*api("PUT","/db/LENG",{"Assign":leng}),"unbraced lengths")
if bmld: ok(*api("PUT","/db/BMLD",{"Assign":bmld}),f"line loads copied to {list(bmld)}")
memb={}; inm={str(e):m for m,v in MB.items() for e in v["AELEM"]}; nm=max(map(int,MB))
for k in split:
    if k in inm:
        m=inm[k]; a=list(memb.get(m,MB[m])["AELEM"]); a.insert(a.index(int(k))+1,int(pair[k])); memb[m]=dict(MB[m],AELEM=a)
    else: nm+=1; memb[str(nm)]={"AELEM":[int(k),int(pair[k])],"bREVERSE":False}
ok(*api("PUT","/db/MEMB",{"Assign":memb}),f"design members {list(memb)}")
json.dump({"nodes":nodes,"split":pair,"beam":new},open("rework/stiffener_beam.json","w"))
