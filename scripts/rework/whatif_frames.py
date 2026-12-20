"""What-if on a COPY of the braced scheme: braces deleted, EX terms of the combinations x 0.25 (EY terms 0), and one load case per chevron
with the unbalanced force of 526.4.1 at the apex. py rework/whatif_frames.py <tag> <copy.mgbx>"""
import sys,json,glob,os
from midas import api
tag,cp=sys.argv[1:3]; assert "try_" in cp or "whatif" in cp
print("SAVEAS",api("POST","/doc/SAVEAS",{"Argument":os.path.abspath(cp)},timeout=300)[1])
B=json.load(open(f"rework/braces_{tag}.json"))
for k in B: assert api("DELETE",f"/db/ELEM/{k}")[0]==200
E=api("GET","/db/ELEM")[1]["ELEM"]; print("elements",len(E),"trusses left",sum(e["TYPE"]=="TRUSS" for e in E.values()))
U={}
for f in sorted(glob.glob(f"rework/{tag}_beam_*.json")):
    d=json.load(open(f)); U[os.path.basename(f)[len(tag)+6:-5]]=d
ap={nm:[v["nodes"][1] for v in B.values() if v["name"].replace(" ","")[:-1]==nm][0] for nm in U}; print(ap)
L=api("GET","/db/STLD")[1]["STLD"]; n=max(map(int,L))
api("PUT","/db/STLD",{"Assign":{str(n+i+1):{"NO":n+i+1,"NAME":"UB"+nm,"TYPE":"USER","DESC":"unbalanced brace force 526.4.1"} for i,nm in enumerate(U)}})
print([v["NAME"] for v in api("GET","/db/STLD")[1]["STLD"].values()][-7:])
C=api("GET","/db/CNLD")[1]["CNLD"]; new={}
for nm,d in U.items():
    r=C.get(str(ap[nm]),{"ITEMS":[]}); r["ITEMS"].append(dict(ID=len(r["ITEMS"])+1,LCNAME="UB"+nm,GROUP_NAME="",FX=0,FY=0,FZ=-round(d["V"],2),MX=0,MY=0,MZ=0)); new[str(ap[nm])]=r
r=api("PUT","/db/CNLD",{"Assign":new}); print("CNLD",r[0],str(r[1])[:120])
for c in("LCOM-GEN","LCOM-STEEL","LCOM-CONC"):
    Q=api("GET","/db/"+c)[1][c]; w={}
    for k,v in Q.items():
        h=False
        for t in v["vCOMB"]:
            if t["LCNAME"][:2]=="EX": t["FACTOR"]=round(t["FACTOR"]*.25,6); h=True
            if t["LCNAME"][:2]=="EY": t["FACTOR"]=0.000001; h=True
        if h: w[k]=v
    r=api("PUT","/db/"+c,{"Assign":w},timeout=300); print(c,r[0],len(w))
