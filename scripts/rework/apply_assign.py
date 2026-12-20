"""Give elements their own shapes in the model open in MIDAS: new DB sections where a shape is not there yet (with the 0.8 stiffness
factors of the steel sections), then PUT ELEM, analyse, save. With --new "<name>" the open model must be scheme D: it is saved, then
saved as <name>.mgbx first (scheme D itself is not edited).
Usage: py rework/apply_assign.py <assign.json> [--new "<file name>"]      assign = {element id: "SHAPE" or "SHAPE:col"}"""
import sys, json, time
from midas import api
A=json.load(open(sys.argv[1])); S=api("GET","/db/SECT")[1]["SECT"]; E=api("GET","/db/ELEM")[1]["ELEM"]
base="C:\\Users\\alber\\Desktop\\JFC PROJECT\\JB Dumagette\\Midas\\rework\\"
if "--new" in sys.argv:
    assert S["13"]["SECT_NAME"]=="W24x103_col" and S["4"]["SECT_NAME"]=="W24x117" and "14" not in S and "2814" in E,"open scheme D first"
    print("SAVE D",api("POST","/doc/SAVE",{})[1]); print("SAVEAS",api("POST","/doc/SAVEAS",{"Argument":base+sys.argv[sys.argv.index("--new")+1]+".mgbx"},timeout=300)[1])
else:
    assert "14" in S,"this is not the scheme E copy"
def nm(sh,col): return sh[0]+sh[1:].replace("X","x")+("_col" if col else "")
byname={v["SECT_NAME"]:k for k,v in S.items()}; free=[i for i in list(range(14,20))+list(range(40,90)) if str(i) not in S]; new={}; ch={}
for k,spec in A.items():
    col=spec.endswith(":col"); sh=spec.replace(":col",""); n=nm(sh,col)
    if n not in byname:
        i=str(free.pop(0)); r=json.loads(json.dumps(S["12" if col else "8"])); r["SECT_NAME"]=n; r["SECT_BEFORE"]["SECT_I"]={"DB_NAME":"AISC10(US)","SECT_NAME":sh}; new[i]=r; byname[n]=i
    if E[k]["SECT"]!=int(byname[n]): ch[k]=dict(E[k],SECT=int(byname[n]))
if new:
    s,d=api("PUT","/db/SECT",{"Assign":new}); print("new sections:",{k:v["SECT_NAME"] for k,v in new.items()},s,str(d)[:200] if isinstance(d,dict) and "error" in d else "ok")
    SF=api("GET","/db/SECF")[1]["SECF"]; s,d=api("PUT","/db/SECF",{"Assign":{k:SF["8"] for k in new}}); print("   stiffness factors 0.8 on them:",s,str(d)[:160] if isinstance(d,dict) and "error" in d else "ok")
    back=api("GET","/db/SECT")[1]["SECT"]; print("   read back:",{k:back[k]["SECT_BEFORE"]["SECT_I"] for k in new if k in back},"| missing:",[k for k in new if k not in back])
if ch:
    s,d=api("PUT","/db/ELEM",{"Assign":ch}); print(f"elements re-sectioned: {len(ch)}",s,str(d)[:200] if isinstance(d,dict) and "error" in d else "ok")
t=time.time(); print("ANAL",api("POST","/doc/ANAL",{},timeout=1800)[1],round(time.time()-t,1),"s"); print("SAVE",api("POST","/doc/SAVE",{})[1])
