"""Soil springs x 0.5 (ASCE 41-17 8.4 lower bound) on the scheme open in MIDAS, in a what-if copy: drift and period.
The scheme is saved first and reopened at the end. Usage: py rework/bound_soft.py "<scheme file name without .mgbx>" <tag>"""
import json, subprocess, sys, time, os
from midas import api
name,tag=sys.argv[1],sys.argv[2]; base="C:\\Users\\alber\\Desktop\\JFC PROJECT\\JB Dumagette\\Midas\\rework\\"; src=base+name+".mgbx"
S0={k:v["SECT_NAME"] for k,v in api("GET","/db/SECT")[1]["SECT"].items()}; env=dict(os.environ,PYTHONPATH=os.getcwd())
print("SAVE",api("POST","/doc/SAVE",{})[1])
try:
    print("SAVEAS",api("POST","/doc/SAVEAS",{"Argument":base+name+" - soil springs x0.5 (what-if).mgbx"},timeout=300)[1])
    SP=api("GET","/db/NSPR")[1]["NSPR"]; body={}
    for k,v in SP.items():
        r=json.loads(json.dumps(v)); r["ITEMS"][0]["SDR"][2]=v["ITEMS"][0]["SDR"][2]*0.5; body[k]=r
    ks=list(body)
    for i in range(0,len(ks),400):
        s,d=api("PUT","/db/NSPR",{"Assign":{k:body[k] for k in ks[i:i+400]}},timeout=300)
        if s!=200 or (isinstance(d,dict) and "error" in d): print("   PUT NSPR",s,str(d)[:200])
    chk=api("GET","/db/NSPR/"+ks[0])[1]["NSPR"][ks[0]]["ITEMS"][0]["SDR"][2]; print(f"   springs x 0.5: first spring {SP[ks[0]]['ITEMS'][0]['SDR'][2]:.1f} -> {chk:.1f} kN/m ({len(ks)} springs)")
    t=time.time(); print("   ANAL",api("POST","/doc/ANAL",{},timeout=1800)[1],round(time.time()-t,1),"s")
    for sc,keep in (("rework/extract.py","drift"),("rework/rayleigh.py","Rayleigh")):
        out=subprocess.run([sys.executable,sc,tag+"KS05"],capture_output=True,text=True,env=env).stdout; print("\n".join(l for l in out.splitlines() if keep in l))
    print("SAVE what-if",api("POST","/doc/SAVE",{})[1])
finally:
    print("OPEN",api("POST","/doc/OPEN",{"Argument":src},timeout=300)[1])
    S1={k:v["SECT_NAME"] for k,v in api("GET","/db/SECT")[1]["SECT"].items()}; sp=api("GET","/db/NSPR")[1]["NSPR"]; k0=next(iter(sp))
    d=api("POST","/post/TABLE",{"Argument":{"TABLE_NAME":"T","TABLE_TYPE":"REACTIONG","UNIT":{"FORCE":"kN","DIST":"m"},"LOAD_CASE_NAMES":["DL(ST)"]}},timeout=300)[1]
    print("   same sections as before:",S0==S1,"| results present:",isinstance(d,dict) and "T" in d and len(d["T"].get("DATA",[]))>0)
