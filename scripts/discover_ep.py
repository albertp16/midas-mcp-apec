"""Discover which /db endpoints exist (GET 200 vs 404), and probe STOR/eigen/mass schemas."""
import json, urllib.request, urllib.error
from pathlib import Path
cfg=json.loads(Path(r"C:\Users\alber\Desktop\midas-mcp-apec\.mcp.json").read_text())
env=cfg["mcpServers"]["apec-mcp-verify"]["env"]
base=env["MIDAS_BASE_URL"].rstrip("/"); key=env["MIDAS_MAPI_KEY"]
def req(method,path,body=None):
    data=json.dumps(body).encode() if body is not None else None
    r=urllib.request.Request(base+path,data=data,method=method,
        headers={"MAPI-Key":key,"Content-Type":"application/json"})
    try:
        with urllib.request.urlopen(r,timeout=40) as resp: return resp.status,resp.read().decode("utf-8","replace")
    except urllib.error.HTTPError as e: return e.code,e.read().decode("utf-8","replace")
    except Exception as e: return None,f"{type(e).__name__}: {e}"

cands=["STOR","EIGV","EIGN","EIGEN","EIGENVALUE","MASS","SMAS","NMAS","CNMS","MLTB","LTOM",
       "L2M","STYP","STRTYPE","DIAP","FDIA","RIGID","RLNK","GRUP","BNGR","STGR","MODE",
       "ANAL","ANALCTRL","EIGENCTRL","SRCG","SMDL","MVLD","FLDR","FBLD","BMLD","CNLD",
       "LCOM-GEN","LCOM","CONS","SPRT","BNDR","FLORMASS","MASSDOF"]
print("=== endpoint existence (GET) ===")
exist=[]
for c in cands:
    s,t=req("GET","/db/"+c)
    tag = "OK " if s==200 else ("404" if s==404 else str(s))
    body = t[:60].replace("\n"," ")
    if s==200: exist.append(c)
    print(f"  {tag}  /db/{c:12s} {body}")
print("\nEXIST:", exist)

# Probe STOR put schema
print("\n=== STOR put probe ===")
body={"Assign":{"1":{"NAME":"2F","LEVEL":5.917,"HEIGHT":5.917,"bFLOOR_DIAPHRAGM":True,"bALLOW":True}}}
print("PUT /db/STOR ->", req("PUT","/db/STOR",body)[0], "| GET ->", req("GET","/db/STOR/1")[1][:200])
req("DELETE","/db/STOR/1")
