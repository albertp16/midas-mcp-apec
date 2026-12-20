"""Recover member centerlines from the DXF solid blocks.
For each INSERT: transform block vertices to world, take the long-axis end-centroids.
Writes model.json {nodes, members} and prints an inventory.
Usage: py -I centerlines.py <dxf_path>
"""
import sys, json, math, collections, re

path = sys.argv[1]
with open(path, "r", encoding="utf-8", errors="replace") as f:
    raw = f.read().split("\n")
pairs = []
i = 0
while i + 1 < len(raw):
    pairs.append((raw[i].strip(), raw[i+1].rstrip("\r"))); i += 2

# sections
sections = {}; cur=None; buf=[]; j=0
while j < len(pairs):
    code,val = pairs[j]
    if code=="0" and val=="SECTION":
        cur=pairs[j+1][1]; buf=[]; j+=2; continue
    if code=="0" and val=="ENDSEC":
        sections[cur]=buf; cur=None; j+=1; continue
    if cur: buf.append((code,val))
    j+=1

def entities(buf):
    ents=[]; c=None
    for code,val in buf:
        if code=="0":
            if c is not None: ents.append(c)
            c={"type":val,"codes":collections.defaultdict(list)}
        elif c is not None: c["codes"][code].append(val)
    if c is not None: ents.append(c)
    return ents

# BLOCKS -> name: list of local vertices (from its POLYLINE/VERTEX)
blocks={}; curblk=None
for e in entities(sections.get("BLOCKS",[])):
    t=e["type"]; c=e["codes"]
    if t=="BLOCK":
        curblk=c["2"][0] if c["2"] else "?"; blocks[curblk]=[]
    elif t=="ENDBLK": curblk=None
    elif t=="VERTEX" and curblk is not None:
        blocks[curblk].append((float(c["10"][0]) if c["10"] else 0,
                               float(c["20"][0]) if c["20"] else 0,
                               float(c["30"][0]) if c["30"] else 0))

# INSERTS
inserts=[]
for e in entities(sections.get("ENTITIES",[])):
    if e["type"]!="INSERT": continue
    c=e["codes"]
    inserts.append({
        "name": c["2"][0] if c["2"] else "?",
        "layer": c["8"][0] if c["8"] else "?",
        "pos": (float(c["10"][0]) if c["10"] else 0, float(c["20"][0]) if c["20"] else 0, float(c["30"][0]) if c["30"] else 0),
        "rot": math.radians(float(c["50"][0])) if c["50"] else 0.0,
        "xs": float(c["41"][0]) if c["41"] else 1.0,
        "ys": float(c["42"][0]) if c["42"] else 1.0,
        "zs": float(c["43"][0]) if c["43"] else 1.0,
    })

def sect_of(name):
    # strip "...- <SECT>-<id>-3D"
    m = re.search(r'-\s*([A-Za-z0-9x]+)-\d+-3D$', name)
    return m.group(1) if m else name

def member_axis(verts):
    xs=[v[0] for v in verts]; ys=[v[1] for v in verts]; zs=[v[2] for v in verts]
    sx=max(xs)-min(xs); sy=max(ys)-min(ys); sz=max(zs)-min(zs)
    ax = 0 if sx>=sy and sx>=sz else (1 if sy>=sz else 2)
    span=[sx,sy,sz][ax]
    tol=max(span*0.08, 30.0)
    lo=min(v[ax] for v in verts); hi=max(v[ax] for v in verts)
    e1=[v for v in verts if v[ax]<=lo+tol]; e2=[v for v in verts if v[ax]>=hi-tol]
    def cen(pts):
        n=len(pts); return (sum(p[0] for p in pts)/n, sum(p[1] for p in pts)/n, sum(p[2] for p in pts)/n)
    return cen(e1), cen(e2), span

members=[]
for ins in inserts:
    loc=blocks.get(ins["name"])
    if not loc: continue
    ca=math.cos(ins["rot"]); sa=math.sin(ins["rot"])
    world=[]
    for (x,y,z) in loc:
        x*=ins["xs"]; y*=ins["ys"]; z*=ins["zs"]
        wx=x*ca-y*sa+ins["pos"][0]; wy=x*sa+y*ca+ins["pos"][1]; wz=z+ins["pos"][2]
        world.append((wx,wy,wz))
    a,b,span=member_axis(world)
    role = "COL" if ("Column" in ins["name"] or ins["layer"]=="S-COLS") else "BEAM"
    members.append({"sect":sect_of(ins["name"]),"role":role,"a":a,"b":b,"len":span})

# build nodes by snapping
TOL=25.0
nodes=[]
def nid(p):
    for i,q in enumerate(nodes):
        if abs(p[0]-q[0])<=TOL and abs(p[1]-q[1])<=TOL and abs(p[2]-q[2])<=TOL:
            return i
    nodes.append(list(p)); return len(nodes)-1
for m in members:
    m["na"]=nid(m["a"]); m["nb"]=nid(m["b"])

print(f"MEMBERS: {len(members)}   NODES: {len(nodes)}")
print("\n=== SECTION x ROLE ===")
sr=collections.Counter((m["sect"],m["role"]) for m in members)
for (s,r),c in sorted(sr.items(), key=lambda kv:(-kv[1])):
    print(f"  {c:4d}  {r:4s} {s}")

print("\n=== member length histogram by role (m) ===")
for role in ("COL","BEAM"):
    ls=sorted(round(m["len"]/1000,2) for m in members if m["role"]==role)
    print(f"  {role}: n={len(ls)} min={ls[0] if ls else 0} max={ls[-1] if ls else 0}")

# node z-levels
zl=collections.Counter(round(n[2]/10)*10 for n in nodes)
print("\n=== NODE Z-levels (mm, rounded 10) ===")
for z,c in sorted(zl.items()):
    print(f"  z={z:8d}  nodes={c}")

# grid inference from column-base nodes (z near 0)
basex=sorted(set(round(n[0]) for n in nodes if n[2]<100))
basey=sorted(set(round(n[1]) for n in nodes if n[2]<100))
def cluster(vals,t=60):
    out=[]; cur=[vals[0]]
    for v in vals[1:]:
        if v-cur[-1]<=t: cur.append(v)
        else: out.append(round(sum(cur)/len(cur))); cur=[v]
    out.append(round(sum(cur)/len(cur))); return out
gx=cluster(basex) if basex else []
gy=cluster(basey) if basey else []
print("\n=== inferred grid X (mm):", gx)
print("    spacings X:", [gx[i+1]-gx[i] for i in range(len(gx)-1)])
print("=== inferred grid Y (mm):", gy)
print("    spacings Y:", [gy[i+1]-gy[i] for i in range(len(gy)-1)])

json.dump({"nodes":nodes,"members":members,"gx":gx,"gy":gy}, open("model.json","w"))
print("\nwrote model.json")
