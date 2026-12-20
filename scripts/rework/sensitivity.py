"""Drift sensitivity of scheme D, in a what-if copy (scheme D must be open; it is saved first and reopened at the end):
  KS05 / KS20 : vertical soil springs x 0.5 / x 2 (ASCE 41-17 8.4 default bounds on foundation stiffness)
  EI10        : springs as modelled, steel stiffness factors 1.0 instead of 0.8 (the 0.8 of NSCP 2015 App. A-7.3 is for required strengths)"""
import json, subprocess, sys, time, os
from midas import api
S=api("GET","/db/SECT")[1]["SECT"]; E=api("GET","/db/ELEM")[1]["ELEM"]
assert S["13"]["SECT_NAME"]=="W24x103_col" and S["4"]["SECT_NAME"]=="W24x117" and "2814" in E,"open scheme D first"
base="C:\\Users\\alber\\Desktop\\JFC PROJECT\\JB Dumagette\\Midas\\rework\\"; src=base+"JB Dumaguete rework D.mgbx"; dst=base+"JB Dumaguete rework D - sensitivity (what-if).mgbx"
print("SAVE D",api("POST","/doc/SAVE",{})[1]); print("SAVEAS",api("POST","/doc/SAVEAS",{"Argument":dst},timeout=300)[1])
SP=api("GET","/db/NSPR")[1]["NSPR"]; SF=api("GET","/db/SECF")[1]["SECF"]
def springs(f):
    body={}
    for k,v in SP.items():
        r=json.loads(json.dumps(v)); r["ITEMS"][0]["SDR"][2]=v["ITEMS"][0]["SDR"][2]*f; body[k]=r
    ks=list(body); bad=0
    for i in range(0,len(ks),400):
        s,d=api("PUT","/db/NSPR",{"Assign":{k:body[k] for k in ks[i:i+400]}},timeout=300)
        if s!=200 or (isinstance(d,dict) and "error" in d): bad+=1; print("   PUT NSPR",s,str(d)[:200])
    chk=api("GET","/db/NSPR/"+ks[0])[1]["NSPR"][ks[0]]["ITEMS"][0]["SDR"][2]; print(f"   springs x {f}: first spring {SP[ks[0]]['ITEMS'][0]['SDR'][2]:.1f} -> {chk:.1f} kN/m, failed batches {bad}"); assert abs(chk-SP[ks[0]]['ITEMS'][0]['SDR'][2]*f)<1e-6
def steel(f):
    body={}
    for k,v in SF.items():
        if S[k]["SECT_NAME"].upper().startswith("W"):
            r=json.loads(json.dumps(v))
            for a in ("AREA_SF","IYY_SF","IZZ_SF"): r["ITEMS"][0][a]=f
            body[k]=r
    s,d=api("PUT","/db/SECF",{"Assign":body}); print(f"   steel stiffness factors -> {f} on {len(body)} sections",s,str(d)[:160] if isinstance(d,dict) and "error" in d else "ok")
    print("   check:",{a:b for a,b in api("GET","/db/SECF/4")[1]["SECF"]["4"]["ITEMS"][0].items() if a in ("AREA_SF","IYY_SF","IZZ_SF")})
def run(tag):
    t=time.time(); print("   ANAL",api("POST","/doc/ANAL",{},timeout=1800)[1],round(time.time()-t,1),"s")
    env=dict(os.environ,PYTHONPATH=os.getcwd())
    for sc in ("rework/extract.py","rework/rayleigh.py"):
        out=subprocess.run([sys.executable,sc,tag],capture_output=True,text=True,env=env).stdout
        print("\n".join(l for l in out.splitlines() if "drift" in l or "Rayleigh" in l))
try:
    print("== KS05"); springs(0.5); run("KS05")
    print("== KS20"); springs(2.0); run("KS20")
    print("== EI10"); springs(1.0); steel(1.0); run("EI10")
    print("SAVE what-if",api("POST","/doc/SAVE",{})[1])
finally:
    print("OPEN D",api("POST","/doc/OPEN",{"Argument":src},timeout=300)[1])
    S2=api("GET","/db/SECF/4")[1]["SECF"]["4"]["ITEMS"][0]; k0=next(iter(SP)); print("   back on D: steel factor",S2["IYY_SF"],"| first spring",api("GET","/db/NSPR/"+k0)[1]["NSPR"][k0]["ITEMS"][0]["SDR"][2])
