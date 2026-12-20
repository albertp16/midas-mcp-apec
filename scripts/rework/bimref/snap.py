"""Snapshot of the steel of the model open in MIDAS for the BIM reference: nodes, steel elements with their shapes, design members.
Usage: py bimref/snap.py <out.json>"""
import sys, json
from midas import api
N=api("GET","/db/NODE")[1]["NODE"]; E=api("GET","/db/ELEM")[1]["ELEM"]; S=api("GET","/db/SECT")[1]["SECT"]
el={}; br={}
for k,e in E.items():
    nm=S[str(e["SECT"])]["SECT_NAME"]
    if e["TYPE"]=="BEAM" and nm.upper().startswith("W"):
        el[k]=dict(n=e["NODE"][:2],sect=nm,ang=e.get("ANGLE",0))
for k,e in E.items():
    if e["TYPE"]=="TRUSS": br[k]=dict(sect=S[str(e["SECT"])]["SECT_NAME"],p=[[N[str(n)][q] for q in "XYZ"] for n in e["NODE"][:2]])
used={n for e in el.values() for n in e["n"]}
mem={k:v["AELEM"] for k,v in api("GET","/db/MEMB")[1].get("MEMB",{}).items()}
json.dump(dict(nodes={k:[v["X"],v["Y"],v["Z"]] for k,v in N.items() if int(k) in used},elems=el,braces=br,memb=mem,frls=api("GET","/db/FRLS")[1].get("FRLS",{})),open(sys.argv[1],"w"))
print("snapshot:",len(el),"steel elements,",len(used),"nodes ->",sys.argv[1])
