"""Swap section shapes in the model open in MIDAS, save under a new name, analyze.
Usage: py rework/apply.py <tag> "<file name>" id=SHAPE[:col] ..."""
import sys, json, time
from midas import api
tag,fname=sys.argv[1],sys.argv[2]; S=api("GET","/db/SECT")[1]["SECT"]; ch={}
for a in sys.argv[3:]:
    k,sh=a.split("="); col=sh.endswith(":col"); sh=sh.replace(":col","")
    r=json.loads(json.dumps(S[k])); old=r["SECT_NAME"]; r["SECT_NAME"]=sh[0]+sh[1:].replace("X","x")+("_col" if col else ""); r["SECT_BEFORE"]["SECT_I"]={"DB_NAME":"AISC10(US)","SECT_NAME":sh}
    ch[k]=r; print(f"  section {k}: {old} -> {r['SECT_NAME']}")
if ch:
    s,d=api("PUT","/db/SECT",{"Assign":ch}); print("PUT SECT",s,str(d)[:150] if isinstance(d,dict) and "error" in d else "ok")
dst="C:\\Users\\alber\\Desktop\\JFC PROJECT\\JB Dumagette\\Midas\\rework\\"+fname+".mgbx"
print("SAVEAS",api("POST","/doc/SAVEAS",{"Argument":dst},timeout=300)[1])
t=time.time(); print("ANAL",api("POST","/doc/ANAL",{},timeout=900)[1],round(time.time()-t,1),"s")
