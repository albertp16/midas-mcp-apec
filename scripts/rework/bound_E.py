"""Two side runs for scheme E (scheme E must be open; it is saved first and reopened at the end):
  1. vertical soil springs x 0.5 in a what-if copy (ASCE 41-17 8.4 lower bound): drift and period
  2. MIDAS's steel code check on the copy with D+A's exact sizes, for comparison"""
import json, subprocess, sys, time, os
from midas import api
S=api("GET","/db/SECT")[1]["SECT"]
assert S.get("17",{}).get("SECT_NAME")=="W24x55" and S.get("18",{}).get("SECT_NAME")=="W10x22" and "19" not in S,"open scheme E first"
base="C:\\Users\\alber\\Desktop\\JFC PROJECT\\JB Dumagette\\Midas\\rework\\"; src=base+"JB Dumaguete rework E.mgbx"
env=dict(os.environ,PYTHONPATH=os.getcwd())
def sub(sc,tag,keep):
    out=subprocess.run([sys.executable,sc,tag],capture_output=True,text=True,env=env); print("\n".join(l for l in out.stdout.splitlines() if any(w in l for w in keep)) or out.stderr[-400:])
print("SAVE E",api("POST","/doc/SAVE",{})[1])
try:
    print("SAVEAS",api("POST","/doc/SAVEAS",{"Argument":base+"JB Dumaguete rework E - soil springs x0.5 (what-if).mgbx"},timeout=300)[1])
    SP=api("GET","/db/NSPR")[1]["NSPR"]; body={}
    for k,v in SP.items():
        r=json.loads(json.dumps(v)); r["ITEMS"][0]["SDR"][2]=v["ITEMS"][0]["SDR"][2]*0.5; body[k]=r
    ks=list(body)
    for i in range(0,len(ks),400):
        s,d=api("PUT","/db/NSPR",{"Assign":{k:body[k] for k in ks[i:i+400]}},timeout=300)
        if s!=200 or (isinstance(d,dict) and "error" in d): print("   PUT NSPR",s,str(d)[:200])
    chk=api("GET","/db/NSPR/"+ks[0])[1]["NSPR"][ks[0]]["ITEMS"][0]["SDR"][2]; print(f"   springs x 0.5: first spring {SP[ks[0]]['ITEMS'][0]['SDR'][2]:.1f} -> {chk:.1f} kN/m ({len(ks)} springs)")
    t=time.time(); print("   ANAL",api("POST","/doc/ANAL",{},timeout=1800)[1],round(time.time()-t,1),"s")
    sub("rework/extract.py","EKS05",("drift",)); sub("rework/rayleigh.py","EKS05",("Rayleigh",)); print("SAVE what-if",api("POST","/doc/SAVE",{})[1])
    print("OPEN D+A copy",api("POST","/doc/OPEN",{"Argument":base+"JB Dumaguete - D+A sections (what-if).mgbx"},timeout=300)[1])
    S2=api("GET","/db/SECT")[1]["SECT"]; print("   sections:",sorted({v["SECT_NAME"] for k,v in S2.items() if int(k)<20}))
    s,d=api("POST","/post/STEELCODECHECK",{"Argument":{}},timeout=1800)
    if not (isinstance(d,dict) and "vELEM" in d):
        print("   no results after open:",str(d)[:120],"-> analysing"); print("   ANAL",api("POST","/doc/ANAL",{},timeout=1800)[1])
    sub("rework/midas_scc.py","DA",("MIDAS","ratio","over","slenderness","deflection","elem"))
finally:
    print("OPEN E",api("POST","/doc/OPEN",{"Argument":src},timeout=300)[1])
    S3=api("GET","/db/SECT")[1]["SECT"]; print("   open model has W24x55 as section 17:",S3.get("17",{}).get("SECT_NAME")=="W24x55")
    arg={"TABLE_NAME":"T","TABLE_TYPE":"REACTIONG","UNIT":{"FORCE":"kN","DIST":"m"},"LOAD_CASE_NAMES":["DL(ST)"]}
    d=api("POST","/post/TABLE",{"Argument":arg},timeout=300)[1]; print("   results present after open:",isinstance(d,dict) and "T" in d and len(d["T"].get("DATA",[]))>0)
