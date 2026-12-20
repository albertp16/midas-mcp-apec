"""Clean the extracted DXF model: snap z to level planes, snap x/y to grid clusters,
enforce plumb columns, dedupe nodes, drop zero-length members. Writes clean_model.json.
Usage: py -I cleanup.py
"""
import json, collections, math

m = json.load(open("model.json"))
nodes = m["nodes"]; members = m["members"]

def cluster_1d(vals, gap):
    """Return {value -> cluster_mean} by gap-based 1D clustering."""
    s = sorted(set(vals)); clusters=[]; cur=[s[0]]
    for v in s[1:]:
        if v - cur[-1] <= gap: cur.append(v)
        else: clusters.append(cur); cur=[v]
    clusters.append(cur)
    mapping={}
    for c in clusters:
        mean = sum(c)/len(c)
        for v in c: mapping[v]=mean
    return mapping, [sum(c)/len(c) for c in clusters]

xs=[n[0] for n in nodes]; ys=[n[1] for n in nodes]; zs=[n[2] for n in nodes]
mx,gx = cluster_1d(xs, 400)
my,gy = cluster_1d(ys, 400)
mz,gz = cluster_1d(zs, 450)

print("GRID X (mm):", [round(v) for v in gx])
print("  spacings :", [round(gx[i+1]-gx[i]) for i in range(len(gx)-1)])
print("GRID Y (mm):", [round(v) for v in gy])
print("  spacings :", [round(gy[i+1]-gy[i]) for i in range(len(gy)-1)])
print("LEVELS Z (mm):", [round(v) for v in gz])

# snap each node
snapped = [(round(mx[n[0]],1), round(my[n[1]],1), round(mz[n[2]],1)) for n in nodes]

# enforce plumb columns: for COL members, set top (higher z) x,y = base x,y (post-snap they already match if same grid; enforce anyway)
# first, remap members to snapped coords
for mem in members:
    mem["sa"] = snapped[mem["na"]]
    mem["sb"] = snapped[mem["nb"]]

for mem in members:
    if mem["role"]=="COL":
        a,b = mem["sa"], mem["sb"]
        lo,hi = (a,b) if a[2]<=b[2] else (b,a)
        # force hi x,y to lo x,y
        hi2=(lo[0],lo[1],hi[2])
        if a[2]<=b[2]: mem["sa"],mem["sb"]=lo,hi2
        else: mem["sa"],mem["sb"]=hi2,lo

# rebuild node table from unique snapped coords used by members
coord2id={}
clean_nodes=[]
def getid(p):
    key=(round(p[0],1),round(p[1],1),round(p[2],1))
    if key not in coord2id:
        coord2id[key]=len(clean_nodes)+1  # 1-based for MIDAS
        clean_nodes.append([key[0],key[1],key[2]])
    return coord2id[key]

clean_members=[]
dropped=0
for mem in members:
    ia=getid(mem["sa"]); ib=getid(mem["sb"])
    if ia==ib:
        dropped+=1; continue
    clean_members.append({"sect":mem["sect"],"role":mem["role"],"na":ia,"nb":ib,
                          "a":mem["sa"],"b":mem["sb"]})

# dedupe identical members (same nodes+sect)
seen=set(); dedup=[]; dupes=0
for mem in clean_members:
    key=(min(mem["na"],mem["nb"]),max(mem["na"],mem["nb"]),mem["sect"])
    if key in seen: dupes+=1; continue
    seen.add(key); dedup.append(mem)

print(f"\nclean nodes: {len(clean_nodes)}   clean members: {len(dedup)}  (dropped zero-len {dropped}, dupes {dupes})")

# level assignment per node
levelcount=collections.Counter(round(n[2]) for n in clean_nodes)
print("nodes per level z:", dict(sorted(levelcount.items())))

# base nodes (z==min level)
zmin=min(n[2] for n in clean_nodes)
bases=[i+1 for i,n in enumerate(clean_nodes) if abs(n[2]-zmin)<1]
print("base nodes (z=%d): %d" % (round(zmin), len(bases)))

# section histogram
sr=collections.Counter((mem["sect"],mem["role"]) for mem in dedup)
print("\nsection x role:")
for (s,r),c in sorted(sr.items(), key=lambda kv:-kv[1]):
    print(f"  {c:4d} {r:4s} {s}")

json.dump({"nodes":clean_nodes,"members":dedup,"gx":[round(v) for v in gx],
           "gy":[round(v) for v in gy],"gz":[round(v) for v in gz],"bases":bases},
          open("clean_model.json","w"))
print("\nwrote clean_model.json")
