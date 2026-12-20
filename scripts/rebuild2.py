"""Rescale Z to true levels (GF 0, canopy 2.70, 2F 3.45, roof 5.45) and clean columns:
merge/split stacked columns per (x,y,section) into consecutive segments. -> clean_model2.json"""
import json, collections, math
M=json.load(open("clean_model.json"))
N={i+1:n for i,n in enumerate(M["nodes"])}
mem=M["members"]

# level remap (dxf z -> true z, mm)
ZMAP={0:0, 4638:2700, 5917:3450, 9949:5450}
def remap_z(z):
    return ZMAP[min(ZMAP, key=lambda k:abs(k-z))]

def rxy(nid): n=N[nid]; return (round(N[nid][0]), round(N[nid][1]))

# --- columns: group by (x,y,sect), build consecutive segments over touched levels ---
colgroups=collections.defaultdict(set)   # (x,y,sect) -> set of true-z
colxy={}
for m in mem:
    if m["role"]!="COL": continue
    a=N[m["na"]]; b=N[m["nb"]]
    p=(round(a[0]),round(a[1]))           # column is vertical: a,b share x,y
    key=(p[0],p[1],m["sect"])
    colgroups[key].add(remap_z(a[2])); colgroups[key].add(remap_z(b[2]))

col_segments=[]  # (x,y,sect,z0,z1)
for (x,y,sect),zs in colgroups.items():
    zs=sorted(zs)
    for i in range(len(zs)-1):
        col_segments.append((x,y,sect,zs[i],zs[i+1]))

# --- beams: remap z of both ends ---
beam_segments=[]  # (x1,y1,z1, x2,y2,z2, sect)
for m in mem:
    if m["role"]=="BEAM":
        a=N[m["na"]]; b=N[m["nb"]]
        beam_segments.append((a[0],a[1],remap_z(a[2]), b[0],b[1],remap_z(b[2]), m["sect"]))

# --- build node table ---
nodes=[]; idx={}
def nid(x,y,z):
    key=(round(x),round(y),round(z))   # integer mm: merges co-located joints (<0.5mm)
    if key not in idx:
        idx[key]=len(nodes)+1; nodes.append([float(key[0]),float(key[1]),float(key[2])])
    return idx[key]

members=[]
for x,y,sect,z0,z1 in col_segments:
    ia=nid(x,y,z0); ib=nid(x,y,z1)
    if ia!=ib: members.append({"sect":sect,"role":"COL","na":ia,"nb":ib})
for x1,y1,z1,x2,y2,z2,sect in beam_segments:
    ia=nid(x1,y1,z1); ib=nid(x2,y2,z2)
    if ia!=ib: members.append({"sect":sect,"role":"BEAM","na":ia,"nb":ib})

# dedup identical members
seen=set(); dd=[]
for m in members:
    k=(min(m["na"],m["nb"]),max(m["na"],m["nb"]),m["sect"],m["role"])
    if k in seen: continue
    seen.add(k); dd.append(m)
members=dd

bases=[i+1 for i,n in enumerate(nodes) if abs(n[2])<1]

print(f"nodes {len(nodes)}  members {len(members)}  (cols {sum(1 for m in members if m['role']=='COL')}, beams {sum(1 for m in members if m['role']=='BEAM')})  bases {len(bases)}")
lvl=collections.Counter(round(n[2]) for n in nodes)
print("nodes per level:", dict(sorted(lvl.items())))
sr=collections.Counter((m["sect"],m["role"]) for m in members)
print("section x role:")
for (s,r),c in sorted(sr.items(),key=lambda kv:-kv[1]): print(f"  {c:4d} {r:4s} {s}")

json.dump({"nodes":nodes,"members":members,"bases":bases,
           "levels":[0,2700,3450,5450]}, open("clean_model2.json","w"))
print("wrote clean_model2.json")
