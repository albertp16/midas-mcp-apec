"""Wave 1: core structural model -> UNIT, MATL, SECT, NODE, ELEM, CONS."""
import json
from midas import api, count

M=json.load(open("model_v5.json"))
nodes=M["nodes"]; members=M["members"]; bases=M["bases"]

# ---- section table: name -> (id, SHAPE, vSIZE[m], matl_id) ----
SECT={
 "W21X55":(1,"H",[0.5283,0.2090,0.00953,0.01321,0.2090,0.01321],1),
 "W14X43":(2,"H",[0.3470,0.2032,0.00775,0.01346,0.2032,0.01346],1),
 "W12X30":(3,"H",[0.3134,0.1656,0.00660,0.01120,0.1656,0.01120],1),
 "W6X20" :(4,"H",[0.1575,0.1529,0.00660,0.00927,0.1529,0.00927],1),
 "W8X40" :(5,"H",[0.2096,0.2052,0.00914,0.01422,0.2052,0.01422],1),
 "W18X71":(6,"H",[0.4691,0.1938,0.01260,0.02060,0.1938,0.02060],1),
 "W21X93":(7,"H",[0.5491,0.2139,0.01470,0.02360,0.2139,0.02360],1),
 "BU675x200":(8,"H",[0.675,0.200,0.012,0.028,0.200,0.028],2),
 "BU635X250":(9,"H",[0.635,0.250,0.012,0.032,0.250,0.032],2),
 "SHS100X100X5":(10,"B",[0.100,0.100,0.005,0.005],3),
 "W24X62":(11,"H",[0.6020,0.1790,0.0109,0.0150,0.1790,0.0150],1),
 "W18X40":(12,"H",[0.4547,0.1528,0.0080,0.0133,0.1528,0.0133],1),
 "W8X58":(13,"H",[0.2223,0.2088,0.0130,0.0206,0.2088,0.0206],1),
 "W21X101":(14,"H",[0.5431,0.3124,0.0127,0.0203,0.3124,0.0203],1),
 "W21X122":(15,"H",[0.5540,0.3150,0.0152,0.0240,0.3150,0.0240],1),
 "W24X103":(16,"H",[0.6226,0.2286,0.0140,0.0249,0.2286,0.0249],1),
 "BU650x250":(17,"H",[0.650,0.250,0.012,0.032,0.250,0.032],2),
 "W10X30":(18,"H",[0.2664,0.1476,0.0076,0.0130,0.1476,0.0130],1),
 "HSS175x100x3":(19,"B",[0.175,0.100,0.003,0.003],3),
 "HSS150x100x3":(20,"B",[0.150,0.100,0.003,0.003],3),
 "PIPE100x6":(21,"P",[0.1143,0.006],3),
}
MATL={1:("A992","A992"),2:("A36","A36"),3:("A500-Gr.B","A500-46")}

def put(path,assign,label):
    s,d=api("PUT",path,{"Assign":assign})
    ok = s==200 and not (isinstance(d,dict) and "error" in d)
    print(f"  {('OK ' if ok else 'ERR')} {label:18s} HTTP {s}" + ("" if ok else f"  {str(d)[:160]}"))
    return ok

# optional wipe for idempotent re-runs
for coll in ["ELEM","CONS","NODE","SECT","MATL"]:
    api("DELETE","/db/"+coll)

print("=== UNIT ===")
put("/db/UNIT",{"1":{"FORCE":"KN","DIST":"M","HEAT":"BTU","TEMPER":"C"}},"UNIT kN-m")

print("=== MATL (3) ===")
mat_assign={str(mid):{"TYPE":"STEEL","NAME":nm,
    "PARAM":[{"P_TYPE":2,"ELAST":199948000,"POISN":0.3,"THERMAL":1.2e-5,"DEN":76.98,"MASS":7.849}]}
    for mid,(nm,db) in MATL.items()}
put("/db/MATL",mat_assign,"materials")

print("=== SECT (%d used) ===" % len({e["sect"] for e in members}))
sec_assign={}
used_sect={e["sect"] for e in members}      # only the sections the model uses (none of the canopy's once it is removed)
for name,(sid,shape,vsize,mid) in SECT.items():
    if name not in used_sect: continue
    sec_assign[str(sid)]={"SECTTYPE":"DBUSER","SECT_NAME":name,
        "SECT_BEFORE":{"SHAPE":shape,"DATATYPE":2,"SECT_I":{"vSIZE":vsize},
          "USE_SHEAR_DEFORM":True,"USE_WARPING_EFFECT":False,
          "OFFSET_PT":"CC","OFFSET_CENTER":0}}
put("/db/SECT",sec_assign,"sections")

print("=== NODE (%d) ===" % len(nodes))
node_assign={str(i+1):{"X":round(n[0]/1000,5),"Y":round(n[1]/1000,5),"Z":round(n[2]/1000,5)}
             for i,n in enumerate(nodes)}
put("/db/NODE",node_assign,"nodes")

print("=== ELEM (%d) ===" % len(members))
elem_assign={}
for k,e in enumerate(members,start=1):
    sid,shape,vsize,mid=SECT[e["sect"]]
    ang = (90 if e.get("web")=="Y" else 0) if e["role"]=="COL" else 0
    elem_assign[str(k)]={"TYPE":"BEAM","MATL":mid,"SECT":sid,"NODE":[e["na"],e["nb"]],"ANGLE":ang}
put("/db/ELEM",elem_assign,"elements")

print("=== CONS (%d fixed bases) ===" % len(bases))
cons_assign={str(nid):{"ITEMS":[{"ID":1,"CONSTRAINT":"1111110","GROUP_NAME":""}]} for nid in bases}
put("/db/CONS",cons_assign,"supports")

print("\n=== COUNTS ===")
for c in ["MATL","SECT","NODE","ELEM","CONS"]:
    print(f"  /db/{c:5s} = {count(c)}")
