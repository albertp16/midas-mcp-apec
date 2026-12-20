"""Give elements their shapes in the model open in MIDAS, make the sections that are missing (DB shapes, with the stiffness factors
of an existing steel section), drop the steel sections no element uses any more, analyse, save.
Usage: py rework/apply_shapes.py <assign.json> [<assign2.json> ...] [--must "<text in the file's section list>"]
assign = {element id: "SHAPE" (beam) or "SHAPE:col"}"""
import sys, json, time
from midas import api
files=[a for a in sys.argv[1:] if a.endswith(".json")]; A={}
for f in files: A.update(json.load(open(f)))
S=api("GET","/db/SECT")[1]["SECT"]; E=api("GET","/db/ELEM")[1]["ELEM"]; SF=api("GET","/db/SECF")[1].get("SECF",{})
assert ("--with-foundation" in sys.argv) or not any(e["TYPE"]=="PLATE" for e in E.values()),"this is a model with a foundation: not the fixed-base copy"
def nm(sh,col): return sh[0]+sh[1:].replace("X","x")+("_col" if col else "")
steel={k:v for k,v in S.items() if v["SECT_NAME"].upper().startswith("W")}
tb=next(k for k,v in steel.items() if not v["SECT_NAME"].endswith("_col") and k in SF); tc=next(k for k,v in steel.items() if v["SECT_NAME"].endswith("_col") and k in SF)
byname={v["SECT_NAME"]:k for k,v in S.items()}; free=[i for i in range(1,200) if str(i) not in S]; new={}; ch={}
for k,spec in A.items():
    if k not in E: continue
    col=spec.endswith(":col"); sh=spec.replace(":col","").upper(); n=nm(sh,col)
    if n not in byname:
        i=str(free.pop(0)); r=json.loads(json.dumps(S[tc if col else tb])); r["SECT_NAME"]=n; r["SECT_BEFORE"]["SECT_I"]={"DB_NAME":"AISC10(US)","SECT_NAME":sh}; new[i]=r; byname[n]=i
    if E[k]["SECT"]!=int(byname[n]): ch[k]=dict(E[k],SECT=int(byname[n]))
def bad(r): return r[0]!=200 or (isinstance(r[1],dict) and "error" in r[1])
if new:
    r=api("PUT","/db/SECT",{"Assign":new}); print("new sections:",{k:v["SECT_NAME"] for k,v in new.items()},"!! "+str(r)[:200] if bad(r) else "ok")
    r=api("PUT","/db/SECF",{"Assign":{k:SF[tc if v["SECT_NAME"].endswith("_col") else tb] for k,v in new.items()}}); print("   stiffness factors on them:","!! "+str(r)[:200] if bad(r) else "ok")
    back=api("GET","/db/SECT")[1]["SECT"]; print("   read back:",{k:back[k]["SECT_BEFORE"]["SECT_I"].get("SECT_NAME") for k in new if k in back},"| missing:",[k for k in new if k not in back])
if ch:
    r=api("PUT","/db/ELEM",{"Assign":ch}); print(f"elements re-sectioned: {len(ch)}","!! "+str(r)[:200] if bad(r) else "ok")
E=api("GET","/db/ELEM")[1]["ELEM"]; used={e["SECT"] for e in E.values()}; S=api("GET","/db/SECT")[1]["SECT"]; gone=[]
for k,v in S.items():
    if "--keep-unused" not in sys.argv and int(k) not in used and v["SECT_NAME"].upper().startswith("W"):
        api("DELETE",f"/db/SECF/{k}"); r=api("DELETE",f"/db/SECT/{k}"); gone.append(v["SECT_NAME"] if not bad(r) else "!!"+v["SECT_NAME"])
S=api("GET","/db/SECT")[1]["SECT"]; SF=api("GET","/db/SECF")[1].get("SECF",{})
print("unused steel sections removed:",gone); print("sections now:",{k:v["SECT_NAME"] for k,v in S.items()},"| without stiffness factors:",[v["SECT_NAME"] for k,v in S.items() if k not in SF])
import subprocess, os
r=subprocess.run([sys.executable,os.path.join(os.path.dirname(os.path.abspath(__file__)),"anal.py"),"save"],capture_output=True,text=True); print(r.stdout.strip()[-400:],r.stderr[-300:]); sys.exit(r.returncode)
