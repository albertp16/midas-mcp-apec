"""Extract a clean member model from the DXF (blocks, inserts, polylines).
Usage: py -I extract_dxf.py <dxf_path> <out_json>
"""
import sys, json, collections, math

path = sys.argv[1]
out = sys.argv[2] if len(sys.argv) > 2 else None
with open(path, "r", encoding="utf-8", errors="replace") as f:
    raw = f.read().split("\n")

pairs = []
i = 0
while i + 1 < len(raw):
    pairs.append((raw[i].strip(), raw[i+1].rstrip("\r")))
    i += 2

# Split into sections
header = {}
sections = {}
cur_sec = None
sec_buf = []
j = 0
while j < len(pairs):
    code, val = pairs[j]
    if code == "0" and val == "SECTION":
        # next pair is (2, name)
        name = pairs[j+1][1]
        cur_sec = name
        sec_buf = []
        j += 2
        continue
    if code == "0" and val == "ENDSEC":
        sections[cur_sec] = sec_buf
        cur_sec = None
        j += 1
        continue
    if cur_sec:
        sec_buf.append((code, val))
    j += 1

# HEADER insunits
hp = sections.get("HEADER", [])
for k in range(len(hp)-1):
    if hp[k] == ("9", "$INSUNITS"):
        print("$INSUNITS =", hp[k+1][1])

def group_entities(buf):
    """Yield dicts: each entity is codes until next code-0. Keeps repeated codes as list."""
    ents = []
    cur = None
    for code, val in buf:
        if code == "0":
            if cur is not None:
                ents.append(cur)
            cur = {"type": val, "codes": collections.defaultdict(list)}
        else:
            if cur is not None:
                cur["codes"][code].append(val)
    if cur is not None:
        ents.append(cur)
    return ents

# ---- BLOCKS ----
blocks = {}
bbuf = sections.get("BLOCKS", [])
# Walk blocks: BLOCK ... ENDBLK
cur_name = None
cur_ents = []
cur_base = None
k = 0
bents = group_entities(bbuf)
curblk = None
for e in bents:
    if e["type"] == "BLOCK":
        curblk = e["codes"]["2"][0] if e["codes"]["2"] else "?"
        bx = float(e["codes"]["10"][0]) if e["codes"]["10"] else 0
        by = float(e["codes"]["20"][0]) if e["codes"]["20"] else 0
        bz = float(e["codes"]["30"][0]) if e["codes"]["30"] else 0
        blocks[curblk] = {"base": (bx,by,bz), "ents": []}
    elif e["type"] == "ENDBLK":
        curblk = None
    elif curblk is not None:
        blocks[curblk]["ents"].append(e)

print("\n=== BLOCK DEFINITIONS: %d ===" % len(blocks))
for name, b in list(blocks.items())[:60]:
    tc = collections.Counter(x["type"] for x in b["ents"])
    # try to recover a representative line from first LINE/POLYLINE
    geom = ""
    for x in b["ents"]:
        if x["type"] == "LINE":
            c=x["codes"]
            geom = "LINE (%s,%s,%s)->(%s,%s,%s)"%(c["10"][0],c["20"][0],c.get("30",["0"])[0],c["11"][0],c["21"][0],c.get("31",["0"])[0])
            break
    print(f"  {name:28s} base={b['base']} ents={dict(tc)} {geom}")

# ---- ENTITIES ----
ebuf = sections.get("ENTITIES", [])
eents = group_entities(ebuf)

inserts = []
polylines = []
cur_poly = None
for e in eents:
    t = e["type"]
    c = e["codes"]
    layer = c["8"][0] if c["8"] else "?"
    if t == "INSERT":
        inserts.append({
            "name": c["2"][0] if c["2"] else "?",
            "layer": layer,
            "pos": (float(c["10"][0]) if c["10"] else 0,
                    float(c["20"][0]) if c["20"] else 0,
                    float(c["30"][0]) if c["30"] else 0),
            "rot": float(c["50"][0]) if c["50"] else 0.0,
            "xs": float(c["41"][0]) if c["41"] else 1.0,
            "ys": float(c["42"][0]) if c["42"] else 1.0,
            "zs": float(c["43"][0]) if c["43"] else 1.0,
        })
    elif t == "POLYLINE":
        cur_poly = {"layer": layer, "verts": []}
        polylines.append(cur_poly)
    elif t == "VERTEX":
        if cur_poly is not None:
            cur_poly["verts"].append((float(c["10"][0]) if c["10"] else 0,
                                      float(c["20"][0]) if c["20"] else 0,
                                      float(c["30"][0]) if c["30"] else 0))
    elif t == "SEQEND":
        cur_poly = None

print("\n=== INSERTS: %d ===" % len(inserts))
byname = collections.Counter(x["name"] for x in inserts)
bylayer = collections.Counter(x["name"]+"@"+x["layer"] for x in inserts)
for name,c in byname.most_common(40):
    print(f"  {c:5d}  {name}")
print("  --- insert layer split ---")
for nl,c in bylayer.most_common(40):
    print(f"  {c:5d}  {nl}")

# Convert polylines to segments
segs = []  # (layer, (x1,y1,z1),(x2,y2,z2))
for p in polylines:
    v = p["verts"]
    for a in range(len(v)-1):
        segs.append((p["layer"], v[a], v[a+1]))

print("\n=== POLYLINES: %d  -> segments: %d ===" % (len(polylines), len(segs)))
vcount = collections.Counter(len(p["verts"]) for p in polylines)
print("  vertex-count-per-polyline histogram:", dict(sorted(vcount.items())))

# geometry stats over polyline vertices AND insert points
allpts = []
for p in polylines:
    allpts += p["verts"]
for ins in inserts:
    allpts.append(ins["pos"])
if allpts:
    xs=[p[0] for p in allpts]; ys=[p[1] for p in allpts]; zs=[p[2] for p in allpts]
    print("\n=== GEOMETRY EXTENT (DXF units) ===")
    print(f"  X: {min(xs):.1f} .. {max(xs):.1f}  (span {max(xs)-min(xs):.1f})")
    print(f"  Y: {min(ys):.1f} .. {max(ys):.1f}  (span {max(ys)-min(ys):.1f})")
    print(f"  Z: {min(zs):.1f} .. {max(zs):.1f}  (span {max(zs)-min(zs):.1f})")
    zl = collections.Counter(round(z,0) for z in zs)
    print("  Z-levels (endpoint/insert z):")
    for z,cc in sorted(zl.items()):
        print(f"    z={z:12.1f}  n={cc}")

# classify polyline segments vertical/horizontal
vert=horiz=diag=0
for lay,a,b in segs:
    dz=abs(b[2]-a[2]); dxy=math.hypot(b[0]-a[0],b[1]-a[1])
    if dxy<1 and dz>1: vert+=1
    elif dz<1 and dxy>1: horiz+=1
    else: diag+=1
print(f"\n  polyline segments: vertical={vert} horizontal={horiz} diagonal={diag}")

if out:
    json.dump({"inserts":inserts,"segments":[[l,list(a),list(b)] for l,a,b in segs],
               "blocks":{k:{"base":list(v["base"]),"types":list(collections.Counter(x['type'] for x in v['ents']).items())} for k,v in blocks.items()}},
              open(out,"w"))
    print("\nwrote", out)
