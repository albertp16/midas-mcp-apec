"""Re-section the pedestals and footing (tie) beams of the model open in MIDAS, re-analyse and save.
Usage: py rework/apply_fdn.py <assign.json> [--new "<file name>.mgbx"]
  assign = {"tb": {"<first element of the span>": [b, h] mm, ...}, "ped": {"W24": [across, along], "W18": [across, along]}}
  --new: the open model must be scheme G (no "PED " section yet); it is saved, then saved as the new file first.
New sections get the stiffness factors of the old ones (pedestals 0.70 Ig from section 20, beams 0.35 Ig from section 31).
The beam self-weight in load case FDN follows the new size (b x h x 23.6 kN/m3, as modelled); the pedestal weights
(nodal loads) are left as they are."""
import json, sys, time
from midas import api
A=json.load(open(sys.argv[1])); new=sys.argv[sys.argv.index("--new")+1] if "--new" in sys.argv else None
base="C:\\Users\\alber\\Desktop\\JFC PROJECT\\JB Dumagette\\Midas\\rework\\"
S={int(k):v for k,v in api("GET","/db/SECT")[1]["SECT"].items()}; names={v["SECT_NAME"]:k for k,v in S.items()}
assert any(v["SECT_NAME"]=="W24x68_col" for v in S.values()),"not the scheme G family"
has=any(n.startswith("PED ") for n in names)
if new:
    assert not has,"this model already has reduced pedestals: open scheme G"
    print("SAVE",api("POST","/doc/SAVE",{})[1]); print("SAVEAS",api("POST","/doc/SAVEAS",{"Argument":base+new},timeout=300)[1])
else: assert has,"open the reduced-foundation scheme, or pass --new"
E={int(k):v for k,v in api("GET","/db/ELEM")[1]["ELEM"].items()}; N={int(k):(v["X"],v["Y"],v["Z"]) for k,v in api("GET","/db/NODE")[1]["NODE"].items()}
SF=api("GET","/db/SECF")[1]["SECF"]; F=json.load(open("rework/G_fdn.json"))
def sect(name,H,B,like):
    if name in names: return names[name]
    i=next(i for i in range(50,90) if i not in S); rec=json.loads(json.dumps(S[like])); rec["SECT_NAME"]=name; rec["SECT_BEFORE"]["SECT_I"]["vSIZE"]=[H/1000,B/1000,0,0,0,0,0,0,0,0]
    r=api("PUT","/db/SECT",{"Assign":{str(i):rec}})[1]; assert "error" not in json.dumps(r)[:200].lower(),r
    f=json.loads(json.dumps(SF[str(like)])); r2=api("PUT","/db/SECF",{"Assign":{str(i):f}})[1]; assert "error" not in json.dumps(r2)[:200].lower(),r2
    S[i]=rec; names[name]=i; print(f"   new section {i} {name} (H {H}, B {B}; factors of section {like})"); return i
put={}; bm={}
for k,bh in A["tb"].items():
    if bh is None:                                            # back to the section of scheme G
        nm=F["tb"][k]["sect"][0]; sid=names[nm]; b,h=[int(x) for x in nm.split()[-1].split("x")]
    else:
        b,h=bh; sid=sect(f"TB {b}x{h}",h,b,31)
    for e in F["tb"][k]["elems"]:
        rec=dict(E[e]); rec["SECT"]=sid; put[str(e)]=rec; bm[e]=round(b*h/1e6*23.6,3)
for xy,p in F["ped"].items():
    fam="W24" if p["col"][0].upper().startswith("W24") else "W18"
    if A["ped"] is None: sid=names[p["sect"]]
    elif p["col"][1]==90: sid=sect("PED %dx%d"%tuple(A["ped"][fam]),A["ped"][fam][0],A["ped"][fam][1],20)       # steel web along Y: the long side along Y (B)
    else: sid=sect("PED %dx%d"%(A["ped"][fam][1],A["ped"][fam][0]),A["ped"][fam][1],A["ped"][fam][0],21)                      # steel web along X: the long side along X (H)
    for e in p["elems"]:
        rec=dict(E[e]); rec["SECT"]=sid; put[str(e)]=rec
r=api("PUT","/db/ELEM",{"Assign":put},timeout=300); print("elements re-sectioned:",len(put),r[0],"ok" if "error" not in json.dumps(r[1])[:300].lower() else json.dumps(r[1])[:300])
B=api("GET","/db/BMLD")[1]["BMLD"]; body={}
for e,w in bm.items():
    rec=json.loads(json.dumps(B[str(e)]))
    for it in rec["ITEMS"]:
        if it["LCNAME"]=="FDN": it["P"]=[-w,-w,0,0]
    body[str(e)]=rec
r=api("PUT","/db/BMLD",{"Assign":body},timeout=300); print("footing-beam self-weight (FDN) rewritten:",len(body),r[0],"ok" if "error" not in json.dumps(r[1])[:300].lower() else json.dumps(r[1])[:300])
E2={int(k):v for k,v in api("GET","/db/ELEM")[1]["ELEM"].items()}; bad=[k for k,v in put.items() if E2[int(k)]["SECT"]!=v["SECT"]]; print("   read back, elements not changed:",bad)
t=time.time(); print("ANAL",api("POST","/doc/ANAL",{},timeout=1800)[1],round(time.time()-t,1),"s"); print("SAVE",api("POST","/doc/SAVE",{})[1])
