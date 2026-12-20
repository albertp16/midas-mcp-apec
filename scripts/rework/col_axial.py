"""Sum of the axial force at the foot of the ground-storey steel columns, per load case (a load-conservation check)."""
import json, sys
from midas import api
def run():
    N={int(k):(v["X"],v["Y"],v["Z"]) for k,v in api("GET","/db/NODE")[1]["NODE"].items()}
    EL={int(k):v for k,v in api("GET","/db/ELEM")[1]["ELEM"].items()}
    S={int(k):v["SECT_NAME"] for k,v in api("GET","/db/SECT")[1]["SECT"].items()}
    cols=[k for k,e in EL.items() if e["TYPE"]=="BEAM" and S[e["SECT"]].endswith("_col") and abs(max(N[e["NODE"][0]][2],N[e["NODE"][1]][2])-3.95)<0.01]
    out={}
    for lc in ("DL","SDL","LL","LLS","LR","WALL"):
        arg={"TABLE_NAME":"T","TABLE_TYPE":"BEAMFORCE","UNIT":{"FORCE":"kN","DIST":"m"},"STYLES":{"FORMAT":"Fixed","PLACE":2},
             "COMPONENTS":["Elem","Load","Part","Axial"],"NODE_ELEMS":{"KEYS":cols},"LOAD_CASE_NAMES":[lc+"(ST)"],"PARTS":["PartI"]}
        t=api("POST","/post/TABLE",{"Argument":arg},timeout=300)[1]["T"]; out[lc]=round(-sum(float(r[t["HEAD"].index("Axial")]) for r in t["DATA"]),2)
    return out
if __name__=="__main__": r=run(); print(r); json.dump(r,open(f"rework/axial_{sys.argv[1]}.json","w"))
