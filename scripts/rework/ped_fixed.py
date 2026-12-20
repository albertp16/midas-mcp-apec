"""Bounding what-if for 'the tie beams take the base moments': the pedestals FIXED to the footings instead of pinned at the footing top
(the My / Mz releases of the 25 pedestal elements removed), in a copy of scheme D (must be open; saved first, reopened at the end)."""
import json, subprocess, sys, time, os
from midas import api
S=api("GET","/db/SECT")[1]["SECT"]; E=api("GET","/db/ELEM")[1]["ELEM"]
assert S["13"]["SECT_NAME"]=="W24x103_col" and S["4"]["SECT_NAME"]=="W24x117" and "2814" in E,"open scheme D first"
base="C:\\Users\\alber\\Desktop\\JFC PROJECT\\JB Dumagette\\Midas\\rework\\"; src=base+"JB Dumaguete rework D.mgbx"; dst=base+"JB Dumaguete rework D - pedestals fixed to footings (what-if).mgbx"
print("SAVE D",api("POST","/doc/SAVE",{})[1]); print("SAVEAS",api("POST","/doc/SAVEAS",{"Argument":dst},timeout=300)[1])
try:
    F=api("GET","/db/FRLS")[1]["FRLS"]; ped=[k for k in F if E.get(k,{}).get("SECT") in (20,21)]; bad=0
    for k in ped:
        s,d=api("DELETE","/db/FRLS/"+k)
        if s!=200 or (isinstance(d,dict) and "error" in d): bad+=1; print("   DELETE",k,s,str(d)[:120])
    F2=api("GET","/db/FRLS")[1]["FRLS"]; print(f"pedestal releases removed: {len(ped)} (failed {bad}); releases left on pedestals: {sum(1 for k in F2 if E.get(k,{}).get('SECT') in (20,21))}; all releases {len(F)} -> {len(F2)}")
    t=time.time(); print("ANAL",api("POST","/doc/ANAL",{},timeout=1800)[1],round(time.time()-t,1),"s"); print("SAVE what-if",api("POST","/doc/SAVE",{})[1])
    env=dict(os.environ,PYTHONPATH=os.getcwd())
    out=subprocess.run([sys.executable,"rework/extract.py","PF"],capture_output=True,text=True,env=env).stdout; print("\n".join(l for l in out.splitlines() if "drift" in l and ("EXPE" in l or "EYPE" in l)))
    out=subprocess.run([sys.executable,"rework/soil_pressure.py","PF"],capture_output=True,text=True,env=env); print(out.stdout[-5200:]); print(out.stderr[-600:])
    out=subprocess.run([sys.executable,"rework/soil_uplift.py","PF"],capture_output=True,text=True,env=env); print("\n".join(l for l in out.stdout.splitlines() if l.startswith("[")))
finally:
    print("OPEN D",api("POST","/doc/OPEN",{"Argument":src},timeout=300)[1])
    F3=api("GET","/db/FRLS")[1]["FRLS"]; print("   back on D: pedestal releases",sum(1 for k in F3 if api and E.get(k,{}).get("SECT") in (20,21)))
