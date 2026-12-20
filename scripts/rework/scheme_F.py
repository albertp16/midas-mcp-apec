"""Scheme F = scheme E with the grid-line girder on y = 8.4 run through to the column at (16, 8.4).
In REV-J3 to scheme E the girder (6.1 -> 14.5) stops on the north-south carrier at x = 14.5 and the 1.5 m piece from there
to the column is pinned at both ends (it carries nothing), so the carrier spans 11.8 m from y = 4.3 to y = 16.1.
Here: girder continuous through the joint (14.5, 8.4), pinned at the two columns, 9.9 m; the carrier becomes two simple
spans (4.1 m and 7.7 m) framing into it. Scheme E must be open: it is saved, then saved as scheme F. Sizes come after
(apply_assign.py). Usage: py rework/scheme_F.py"""
import json, time
from midas import api
S=api("GET","/db/SECT")[1]["SECT"]; E=api("GET","/db/ELEM")[1]["ELEM"]; N=api("GET","/db/NODE")[1]["NODE"]
assert S.get("17",{}).get("SECT_NAME")=="W24x55" and S.get("18",{}).get("SECT_NAME")=="W10x22" and "19" not in S,"open scheme E first"
n=N["2563"]; assert abs(n["X"]-14.5)<0.01 and abs(n["Y"]-8.4)<0.01 and E["2562"]["NODE"][1]==2563 and E["2563"]["NODE"][0]==2563 and E["2535"]["NODE"][1]==2563 and E["2574"]["NODE"][0]==2563
base="C:\\Users\\alber\\Desktop\\JFC PROJECT\\JB Dumagette\\Midas\\rework\\"
print("SAVE E",api("POST","/doc/SAVE",{})[1]); print("SAVEAS",api("POST","/doc/SAVEAS",{"Argument":base+"JB Dumaguete rework F.mgbx"},timeout=300)[1])
FR=api("GET","/db/FRLS")[1]["FRLS"]; PIN="0000110"; FIX="0000000"
def rec(i,j): return {"ITEMS":[{"ID":1,"GROUP_NAME":"","bVALUE":False,"FLAG_I":i,"VALUE_I":[0]*7,"FLAG_J":j,"VALUE_J":[0]*7}]}
print("girder 2562, J end fixed: DELETE FRLS",api("DELETE","/db/FRLS/2562")[0])
for k,(i,j) in {"2563":(FIX,PIN),"2535":(PIN,PIN),"2574":(PIN,FIX)}.items():
    if k in FR: api("DELETE","/db/FRLS/"+k)
    s,d=api("PUT","/db/FRLS",{"Assign":{k:rec(i,j)}}); print(f"   FRLS {k} I {i} J {j}:",s,str(d)[:120] if isinstance(d,dict) and "error" in d else "ok")
FR2=api("GET","/db/FRLS")[1]["FRLS"]; print("   read back:",{k:(FR2[k]["ITEMS"][0]["FLAG_I"],FR2[k]["ITEMS"][0]["FLAG_J"]) if k in FR2 else None for k in ("2562","2563","2535","2574","2809")})
print("stub 2563 -> girder section:",api("PUT","/db/ELEM",{"Assign":{"2563":dict(E["2563"],SECT=E["2562"]["SECT"])}})[0])
MB=api("GET","/db/MEMB")[1]["MEMB"]; new=str(max(int(k) for k in MB)+1)
for k in ("12","47"): print("   DELETE MEMB",k,api("DELETE","/db/MEMB/"+k)[0])
s,d=api("PUT","/db/MEMB",{"Assign":{"12":{"AELEM":[2558,2559,2560,2561,2562,2563],"bREVERSE":False},"47":{"AELEM":[2535],"bREVERSE":False},new:{"AELEM":[2574,2809],"bREVERSE":False}}})
print(f"design members 12 (girder, 6 elements), 47 (south piece), {new} (north piece):",s,str(d)[:160] if isinstance(d,dict) and "error" in d else "ok")
MB=api("GET","/db/MEMB")[1]["MEMB"]; print("   read back:",{k:MB[k]["AELEM"] for k in ("12","47",new)})
t=time.time(); print("ANAL",api("POST","/doc/ANAL",{},timeout=1800)[1],round(time.time()-t,1),"s"); print("SAVE",api("POST","/doc/SAVE",{})[1])
