"""Empirical MIDAS beta-angle check: vertical W21X55 cantilever (3 m), FX = 10 kN at tip.
Strong-axis bending ~1 mm, weak-axis ~22 mm. Reports DX for ANGLE 0 and 90, then cleans up."""
import json
from midas import api
def show(lbl,r): print(f"  {lbl}: {r[0]} {json.dumps(r[1])[:220]}")
# temp entities far from the model
show("STLD",api("PUT","/db/STLD",{"Assign":{"99":{"NAME":"TBETA","TYPE":"USER","DESC":"beta test"}}}))
show("NODE",api("PUT","/db/NODE",{"Assign":{"9901":{"X":60,"Y":60,"Z":0},"9902":{"X":60,"Y":60,"Z":3}}}))
show("CONS",api("PUT","/db/CONS",{"Assign":{"9901":{"ITEMS":[{"ID":1,"CONSTRAINT":"1111110","GROUP_NAME":""}]}}}))
show("CNLD",api("PUT","/db/CNLD",{"Assign":{"9902":{"ITEMS":[{"ID":1,"LCNAME":"TBETA","GROUP_NAME":"","FX":10,"FY":0,"FZ":0,"MX":0,"MY":0,"MZ":0}]}}}))
show("CNLD get",api("GET","/db/CNLD/9902"))
res={}
for ang in (0,90):
    api("PUT","/db/ELEM",{"Assign":{"9901":{"TYPE":"BEAM","MATL":1,"SECT":1,"NODE":[9901,9902],"ANGLE":ang}}})
    print("  ANAL",api("POST","/doc/ANAL",{},timeout=300)[1])
    body={"Argument":{"TABLE_NAME":"Displacement(Global)","TABLE_TYPE":"DISPLACEMENTG","UNIT":{"FORCE":"kN","DIST":"mm"},
          "STYLES":{"FORMAT":"Fixed","PLACE":4},"COMPONENTS":["Node","Load","DX","DY","DZ","RX","RY","RZ"],
          "NODE_ELEMS":{"KEYS":[9902]},"LOAD_CASE_NAMES":["TBETA(ST)"]}}
    s,d=api("POST","/post/TABLE",body); res[ang]=d
    print(f"  ANGLE {ang}: {json.dumps(d)[:400]}")
# cleanup
for path in ["/db/CNLD/9902","/db/ELEM/9901","/db/CONS/9901","/db/NODE/9901","/db/NODE/9902","/db/STLD/99"]:
    api("DELETE",path)
print("cleanup done; STLD 99 ->",api("GET","/db/STLD/99")[1])
json.dump(res,open("beta_test.json","w"))
