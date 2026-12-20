"""Scheme J = scheme I plus a ground-floor column under the 13.85 m girder on grid 11, at grid C: (6.1, 4.3), from level 0 to the
second-floor node 2525 where the two girder pieces M4 and M5 meet. Gravity column: the girder runs over it (column top released in
bending), base fixed like the other 25, shape W18x50 (already in the list), web along the girder (ANGLE 0).
The scheme I fixed-base model must be open; it is saved, then saved under the scheme J name, and the column goes into that copy.
Usage: py rework/add_column.py [noanal]"""
import sys, json, subprocess, os
from midas import api
BASE="C:\\Users\\alber\\Desktop\\JFC PROJECT\\JB Dumagette\\Midas\\rework\\"; NEW=BASE+"JB Dumaguete rework J - fixed supports at level 0.mgbx"
S=api("GET","/db/SECT")[1]["SECT"]; N=api("GET","/db/NODE")[1]["NODE"]; E=api("GET","/db/ELEM")[1]["ELEM"]
names=sorted(v["SECT_NAME"] for v in S.values())
assert names==sorted(['W12x16','W24x84_col','W16x26','W18x46','W24x62','W24x76_col','W24x162','W18x50_col']),("not scheme I",names)
assert len(N)==226 and len(E)==359 and not any(e["TYPE"]=="PLATE" for e in E.values()),"not the scheme I fixed-base model"
top=N["2525"]; assert abs(top["X"]-6.1)<1e-3 and abs(top["Y"]-4.3)<1e-3 and abs(top["Z"]-3.95)<1e-3
assert not any(abs(n["X"]-6.1)<0.01 and abs(n["Y"]-4.3)<0.01 and abs(n["Z"])<0.01 for n in N.values()),"a node is already at the base"
sect=[k for k,v in S.items() if v["SECT_NAME"]=="W18x50_col"][0]; nid=max(map(int,N))+1; eid=max(map(int,E))+1
print("SAVE I",api("POST","/doc/SAVE",{})[1]); print("SAVEAS J",api("POST","/doc/SAVEAS",{"Argument":NEW},timeout=300)[1])
def put(coll,key,rec):
    s,d=api("PUT","/db/"+coll,{"Assign":{str(key):rec}}); err=isinstance(d,dict) and "error" in d
    back=api("GET",f"/db/{coll}/{key}")[1]; ok=isinstance(back,dict) and coll in back and str(key) in back[coll]
    print(f"   PUT {coll}/{key}: HTTP {s}",("ERROR "+str(d)[:200]) if err else "", "| read back:",json.dumps(back[coll][str(key)])[:230] if ok else str(back)[:120]); assert ok and not err
put("NODE",nid,{"X":6.1,"Y":4.3,"Z":0})
put("ELEM",eid,{"TYPE":"BEAM","MATL":1,"SECT":int(sect),"NODE":[nid,2525,0,0,0,0,0,0],"ANGLE":0,"STYPE":0})
put("CONS",nid,{"ITEMS":[{"ID":1,"GROUP_NAME":"","CONSTRAINT":"1111110"}]})
put("FRLS",eid,{"ITEMS":[{"ID":1,"GROUP_NAME":"","bVALUE":False,"FLAG_I":"0000000","VALUE_I":[0]*7,"FLAG_J":"0000110","VALUE_J":[0]*7}]})
G=api("GET","/db/GRUP")[1]["GRUP"]; gk=[k for k,v in G.items() if v["NAME"]=="COL GF-2F"][0]; g=dict(G[gk]); g["E_LIST"]=sorted(set(g["E_LIST"])|{eid})
put("GRUP",gk,g)
N2=api("GET","/db/NODE")[1]["NODE"]; E2=api("GET","/db/ELEM")[1]["ELEM"]; C=api("GET","/db/CONS")[1]["CONS"]
print(f"nodes {len(N2)} (was 226), elements {len(E2)} (was 359), fixed supports {len(C)} (was 25); column element {eid}, base node {nid}")
json.dump({"elem":eid,"node":nid,"top":2525,"sect":"W18x50_col"},open("rework/J_column.json","w"))
if "noanal" in sys.argv: sys.exit(0)
r=subprocess.run([sys.executable,"rework/anal.py","save"],env=dict(os.environ,PYTHONPATH=os.getcwd())); sys.exit(r.returncode)
