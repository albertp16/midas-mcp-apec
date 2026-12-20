"""What-if: D+A's JB Binmaley member schedule (ST-02, ST-04, ST-05 of 04-01-2026) put on the JB Dumaguete frame,
role for role, in a copy of the scheme open in MIDAS (must be scheme D):
  ground-storey columns W8x40, upper-storey columns W12x50, every carrier girder and frame beam W21x44,
  secondary floor beams W14x26; W12x22 and W12x16 are already D+A's sizes."""
import json, time
from midas import api
S=api("GET","/db/SECT")[1]["SECT"]; assert S["13"]["SECT_NAME"]=="W24x103_col" and S["4"]["SECT_NAME"]=="W24x117","open scheme D first"
dst="C:\\Users\\alber\\Desktop\\JFC PROJECT\\JB Dumagette\\Midas\\rework\\JB Dumaguete - D+A sections (what-if).mgbx"
print("SAVEAS",api("POST","/doc/SAVEAS",{"Argument":dst},timeout=300)[1])
def rec(k,shape,col):
    r=json.loads(json.dumps(S[k])); r["SECT_NAME"]=shape[0]+shape[1:].replace("X","x")+("_col" if col else ""); r["SECT_BEFORE"]["SECT_I"]={"DB_NAME":"AISC10(US)","SECT_NAME":shape}; return r
ch={k:rec(k,"W8X40",True) for k in ("10","11","12","13")}; ch["14"]=rec("10","W12X50",True)
for k in ("4","5","6","8","9"): ch[k]=rec(k,"W21X44",False)
for k in ("3","7"): ch[k]=rec(k,"W14X26",False)
for k,r in sorted(ch.items(),key=lambda x:int(x[0])): print(f"  section {k}: {S[k]['SECT_NAME'] if k in S else '(new)'} -> {r['SECT_NAME']}")
s,d=api("PUT","/db/SECT",{"Assign":ch}); print("PUT SECT",s,str(d)[:200] if isinstance(d,dict) and "error" in d else "ok")
N=api("GET","/db/NODE")[1]["NODE"]; EL=api("GET","/db/ELEM")[1]["ELEM"]
up={k:dict(e,SECT=14) for k,e in EL.items() if e["TYPE"]=="BEAM" and e["SECT"] in (10,11,12,13) and max(N[str(e["NODE"][0])]["Z"],N[str(e["NODE"][1])]["Z"])>7}
s,d=api("PUT","/db/ELEM",{"Assign":up}); print(f"upper-storey column elements -> W12x50: {len(up)}",s,str(d)[:200] if isinstance(d,dict) and "error" in d else "ok")
print("SAVE",api("POST","/doc/SAVE",{})[1])
t=time.time(); print("ANAL",api("POST","/doc/ANAL",{},timeout=1800)[1],round(time.time()-t,1),"s")
