"""The sizes of a fixed-base scheme tried on the foundation model: opens scheme H, saves a what-if copy, gives every steel
element the shape it has in the snapshot (bimref/snap.py of the fixed-base scheme), analyses, saves. The caller then runs the
checks and reopens the fixed-base scheme. Usage: py rework/whatif_on_foundation.py <snapshot.json> "<what-if file name>" """
import sys, json, subprocess, os
from midas import api
base="C:\\Users\\alber\\Desktop\\JFC PROJECT\\JB Dumagette\\Midas\\rework\\"
snap=json.load(open(sys.argv[1])); name=sys.argv[2]
print("SAVE",api("POST","/doc/SAVE",{})[1])
print("OPEN H",api("POST","/doc/OPEN",{"Argument":base+"JB Dumaguete rework H.mgbx"},timeout=600)[1])
S=api("GET","/db/SECT")[1]["SECT"]; assert any(v["SECT_NAME"]=="PED 500x800" for v in S.values()),"scheme H did not open"
print("SAVEAS",api("POST","/doc/SAVEAS",{"Argument":base+name+".mgbx"},timeout=600)[1])
A={k:(e["sect"].replace("_col","").upper()+(":col" if e["sect"].endswith("_col") else "")) for k,e in snap["elems"].items()}
json.dump(A,open("rework/_whatif_assign.json","w"))
r=subprocess.run([sys.executable,os.path.join(os.path.dirname(__file__),"apply_shapes.py"),"rework/_whatif_assign.json","--with-foundation","--keep-unused"],capture_output=True,text=True); print(r.stdout[-1500:],r.stderr[-800:])
