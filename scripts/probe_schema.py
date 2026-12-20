"""Validate uncertain MAPI schemas (DB material, DB rolled section, built-up I, box)
with reversible probes: create on throwaway ids, read back, delete."""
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

print("#### MATERIALS (DB form) ####")
for mid,(nm,std,db) in {"9991":("A992","ASTM09(S)","A992"),
                        "9992":("A36","ASTM09(S)","A36"),
                        "9993":("A500-Gr.B","ASTM09(S)","A500-46")}.items():
    body={"Assign":{mid:{"TYPE":"STEEL","NAME":nm,"PARAM":[{"P_TYPE":1,"STANDARD":std,"DB":db}]}}}
    s,t=req("PUT","/db/MATL",body)
    s2,t2=req("GET","/db/MATL/"+mid)
    print(f"  {nm:10s} PUT {s} | GET -> {t2[:260]}")

print("\n#### SECTION: DB rolled W21X55 (try DATABASE variants) ####")
for i,dbn in enumerate(["AISC05","AISC10","AISC15","AISC2K","AISC(US)"]):
    sid=str(9910+i)
    body={"Assign":{sid:{"SECTTYPE":"DBUSER","SECT_NAME":"W21X55",
        "SECT_BEFORE":{"SHAPE":"H","DATATYPE":1,"DATABASE":dbn,"SECT_NAME":"W21X55"}}}}
    s,t=req("PUT","/db/SECT",body)
    s2,t2=req("GET","/db/SECT/"+sid)
    print(f"  DATABASE={dbn:9s} PUT {s} | GET -> {t2[:300]}")
    req("DELETE","/db/SECT/"+sid)

print("\n#### SECTION: built-up I (SHAPE H, DATATYPE 2) BU675x200x12x28 ####")
body={"Assign":{"9930":{"SECTTYPE":"DBUSER","SECT_NAME":"BU675x200",
    "SECT_BEFORE":{"SHAPE":"H","DATATYPE":2,
      "SECT_I":{"vSIZE":[0.675,0.200,0.012,0.028,0.200,0.028]},
      "USE_SHEAR_DEFORM":True,"OFFSET_PT":"CC","OFFSET_CENTER":0}}}}
s,t=req("PUT","/db/SECT",body); s2,t2=req("GET","/db/SECT/9930")
print(f"  PUT {s} | GET -> {t2[:400]}")

print("\n#### SECTION: box/SHS (SHAPE B, DATATYPE 2) SHS100x100x5 ####")
for shp in ["B"]:
    body={"Assign":{"9940":{"SECTTYPE":"DBUSER","SECT_NAME":"SHS100x100x5",
        "SECT_BEFORE":{"SHAPE":shp,"DATATYPE":2,
          "SECT_I":{"vSIZE":[0.100,0.100,0.005,0.005]},
          "USE_SHEAR_DEFORM":True,"OFFSET_PT":"CC","OFFSET_CENTER":0}}}}
    s,t=req("PUT","/db/SECT",body); s2,t2=req("GET","/db/SECT/9940")
    print(f"  SHAPE={shp} PUT {s} | GET -> {t2[:400]}")

# cleanup
for mid in ["9991","9992","9993"]: req("DELETE","/db/MATL/"+mid)
for sid in ["9930","9940"]: req("DELETE","/db/SECT/"+sid)
print("\n#### cleanup done; GET /db/MATL ->", req("GET","/db/MATL")[1][:80])
print("#### GET /db/SECT ->", req("GET","/db/SECT")[1][:80])
