"""What-if on scheme F: a ground-floor column under the 13.85 m girder on y = 4.3, at grid x = 6.1 (0.58 m south of the
planted column at (6.1, 4.88)). Modelled as a vertical prop at the second-floor node, so an upper bound on the relief:
the column's shortening and its footing are not in it. Scheme F must be open; it is saved first and reopened at the end."""
import json, subprocess, sys, time, os
from midas import api
S=api("GET","/db/SECT")[1]["SECT"]; N=api("GET","/db/NODE")[1]["NODE"]
assert S.get("19",{}).get("SECT_NAME")=="W24x162" and S.get("41",{}).get("SECT_NAME")=="W24x104","open scheme F first"
n=N["2525"]; assert abs(n["X"]-6.1)<0.01 and abs(n["Y"]-4.3)<0.01 and abs(n["Z"]-3.95)<0.01
base="C:\\Users\\alber\\Desktop\\JFC PROJECT\\JB Dumagette\\Midas\\rework\\"; src=base+"JB Dumaguete rework F.mgbx"
print("SAVE F",api("POST","/doc/SAVE",{})[1])
try:
    print("SAVEAS",api("POST","/doc/SAVEAS",{"Argument":base+"JB Dumaguete rework F - column under (6.1, 4.3) (what-if).mgbx"},timeout=300)[1])
    s,d=api("PUT","/db/CONS",{"Assign":{"2525":{"ITEMS":[{"ID":1,"GROUP_NAME":"","CONSTRAINT":"0010000"}]}}}); print("prop at node 2525:",s,str(d)[:160] if isinstance(d,dict) and "error" in d else "ok",api("GET","/db/CONS/2525")[1])
    t=time.time(); print("ANAL",api("POST","/doc/ANAL",{},timeout=1800)[1],round(time.time()-t,1),"s")
    env=dict(os.environ,PYTHONPATH=os.getcwd()); subprocess.run([sys.executable,"rework/screen.py","FC","fetch"],capture_output=True,text=True,env=env)
    for lc in ("sU002(CBS)","sS002(CBS)"):
        arg={"TABLE_NAME":"T","TABLE_TYPE":"REACTIONG","UNIT":{"FORCE":"kN","DIST":"m"},"NODE_ELEMS":{"KEYS":[2525]},"LOAD_CASE_NAMES":[lc]}
        t=api("POST","/post/TABLE",{"Argument":arg},timeout=300)[1].get("T",{}); print("   reaction at the prop,",lc,":",[r for r in t.get("DATA",[])][:1],t.get("HEAD"))
    print("SAVE what-if",api("POST","/doc/SAVE",{})[1])
finally:
    print("OPEN F",api("POST","/doc/OPEN",{"Argument":src},timeout=300)[1])
    S3=api("GET","/db/SECT")[1]["SECT"]; C=api("GET","/db/CONS/2525")[1]; print("   scheme F open:",S3.get("19",{}).get("SECT_NAME")=="W24x162","| prop absent in F:","error" in str(C) or "2525" not in str(C.get("CONS",{})))
    d=api("POST","/post/TABLE",{"Argument":{"TABLE_NAME":"T","TABLE_TYPE":"REACTIONG","UNIT":{"FORCE":"kN","DIST":"m"},"LOAD_CASE_NAMES":["DL(ST)"]}},timeout=300)[1]; print("   results present:",isinstance(d,dict) and "T" in d and len(d["T"].get("DATA",[]))>0)
