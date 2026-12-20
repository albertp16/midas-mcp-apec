"""MIDAS floor loads (/db/FBLD types + /db/FBLA panels) on the SLAB level only: the second floor, by the
zones of the calculation report (APEC-JB-Dumagette, Tables "Superimposed Dead Load Mapping Summary" and
"Live Load Mapping Summary"). Deck slabs of the JFC Steel Deck Standard are in case DL:
    zone    slab (DL)        SDL    live
    DINE    S-2 125 mm 2.77  2.52   LL  4.80   dining, JKP, toilets, mascot room
    BALC    S-2 125 mm 2.77  2.52   LL  4.80   balcony, claim-booth roof, east ledge
    STOR    S-2 125 mm 2.77  2.52   LLS 6.00   dry storage (own case: 25% in the seismic weight)
    UDECK   S-1 200 mm 4.54  1.75   LL  6.00   utility deck, no generator set
    OPEN    stair opening: no floor load
Roofs and canopy have no slab -> member line loads in build_loads.py (floor loads are for slabs only).
ONE-WAY (metal deck along X): FLOOR_DIST_TYPE 1, first panel edge along X, LOAD_ANGLE 0.
Usage: py floor_loads.py [--dry]     (run after build_loads.py, which creates the load cases)"""
import json, sys, collections
from midas import api
from panels import orient
from report_zones import zones
Z2F=3450
TYPES={"DINE":("S2-DINE","Dining/JKP: slab S-2 2.77 (DL), SDL 2.52, LL 4.80",[("DL",2.77),("SDL",2.52),("LL",4.80)]),
       "BALC":("S2-BALC","Balcony/ledge: slab S-2 2.77 (DL), SDL 2.52, LL 4.80",[("DL",2.77),("SDL",2.52),("LL",4.80)]),
       "STOR":("S2-STOR","Dry storage: slab S-2 2.77 (DL), SDL 2.52, LLS 6.00",[("DL",2.77),("SDL",2.52),("LLS",6.00)]),
       "UDECK":("S1-UDECK","Utility deck: slab S-1 4.54 (DL), SDL 1.75, LL 6.00",[("DL",4.54),("SDL",1.75),("LL",6.00)])}
recs={}; k=0; area=collections.defaultdict(float); cnt=collections.Counter()
for zone,a,f,how in zones(Z2F):
    area[zone]+=a; cnt[zone]+=1
    if zone=="OPEN": continue
    k+=1; f,a1=orient(f,"X")
    recs[str(k)]={"FLOOR_LOAD_TYPE_NAME":TYPES[zone][0],"FLOOR_DIST_TYPE":1,"LOAD_ANGLE":a1,"SUB_BEAM_NUM":0,"SUB_BEAM_ANGLE":0,
                  "UNIT_SELF_WEIGHT":0,"DIR":"GZ","OPT_PROJECTION":False,"DESC":f"{zone} one-way X {a:.2f} m2",
                  "OPT_EXCLUDE_INNER_ELEM_AREA":False,"OPT_ALLOW_POLYGON_TYPE_UNIT_AREA":False,"GROUP_NAME":"","NODES":f}
for z in area: print(f"  {z:6s} {cnt[z]:3d} panels {area[z]:7.2f} m2"+("  (no floor load)" if z=="OPEN" else ""))
if "--dry" in sys.argv: sys.exit()
api("DELETE","/db/FBLA"); api("DELETE","/db/FBLD")
s,d=api("PUT","/db/FBLD",{"Assign":{str(i+1):{"NAME":nm,"DESC":desc,"ITEM":[{"LCNAME":lc,"FLOOR_LOAD":-p,"OPT_SUB_BEAM_WEIGHT":False} for lc,p in items]}
                                    for i,(nm,desc,items) in enumerate(TYPES.values())}})
print("FBLD",s,str(d)[:100] if isinstance(d,dict) and "error" in d else "ok",[v["NAME"] for v in api("GET","/db/FBLD")[1]["FBLD"].values()])
# one record per PUT: a single panel MIDAS cannot build ("Unknown Error") rejects a whole batch
bad=lambda s,d: s!=200 or (isinstance(d,dict) and "error" in d); fail=[]
for key,r in recs.items():
    s,d=api("PUT","/db/FBLA",{"Assign":{key:r}})
    if bad(s,d): fail.append((key,r["DESC"],r["NODES"],str(d)[:80]))
g=api("GET","/db/FBLA")[1]
print("FBLA stored:",len(g.get("FBLA",{})) if isinstance(g,dict) else g,"of",len(recs),"| failed:",len(fail))
for f in fail: print("  FAIL",f)
json.dump({z:[cnt[z],area[z]] for z in area},open("floor_load_summary.json","w"))
