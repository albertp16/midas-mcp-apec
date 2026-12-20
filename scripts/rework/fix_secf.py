"""Give every steel section the 0.8 stiffness factors the REV-J3 model has on its steel sections (direct analysis):
a section added by PUT /db/SECT gets none."""
import json
from midas import api
SF=api("GET","/db/SECF")[1]["SECF"]; S=api("GET","/db/SECT")[1]["SECT"]
miss={k:SF["10"] for k,v in S.items() if k not in SF and v["SECT_NAME"].upper().startswith("W")}
print("sections without stiffness factors:",{k:S[k]["SECT_NAME"] for k in miss})
if miss: s,d=api("PUT","/db/SECF",{"Assign":miss}); print("PUT SECF",s,json.dumps(d)[:200])
