"""Build a beam line-graph from extracted bands, add hidden perimeter lines, snap, split,
and attach vector size labels from the PDF page.
Usage: py graph_build.py <bands.json> <pdf> <page> <cal.json> <out.json> <plan_x0,y0,x1,y1 pts> [perim: 'top,bot' mm or '-']"""
import sys, json, re, math, collections
import numpy as np, fitz
bf,pdf,page,calf,out,box=sys.argv[1:7]
perim=sys.argv[7] if len(sys.argv)>7 else "-"
extras=json.load(open(sys.argv[8])) if len(sys.argv)>8 else []
bx0,by0,bx1,by1=[float(v) for v in box.split(",")]
B=json.load(open(bf)); cal=json.load(open(calf))
def fit(pairs):
    a=np.array(pairs,float); A=np.vstack([a[:,0],np.ones(len(a))]).T
    return np.linalg.lstsq(A,a[:,1],rcond=None)[0]
mx,cx=fit(cal["x"]); my,cy=fit(cal["y"])
CT=130; GAP=750; SNAP=380

def cluster_lines(segs,key,a,b):
    segs=sorted(segs,key=lambda s:s[key]); groups=[]
    for s in segs:
        if groups and s[key]-groups[-1][-1][key]<=CT: groups[-1].append(s)
        else: groups.append([s])
    lines=[]
    for g in groups:
        w=[s[b]-s[a] for s in g]; c=sum(s[key]*wi for s,wi in zip(g,w))/max(sum(w),1)
        iv=sorted((s[a],s[b]) for s in g); merged=[list(iv[0])]
        for p,q in iv[1:]:
            if p<=merged[-1][1]+GAP: merged[-1][1]=max(merged[-1][1],q)
            else: merged.append([p,q])
        for p,q in merged: lines.append({"c":round(c),"a":p,"b":q})
    return lines
H=cluster_lines(B["H"],"y","x0","x1"); V=cluster_lines(B["V"],"x","y0","y1")

for e in extras:
    (V if e["o"]=="V" else H).append({"c":e["c"],"a":e["a"],"b":e["b"],**({"force":e["sect"],"note":e.get("note","")} if e.get("sect") else {})})
if perim!="-":
    top,bot=[float(v) for v in perim.split(",")]
    for yy,end in ((top,"b"),(bot,"a")):
        xs=[v["c"] for v in V if abs(v[end]-yy)<=600]
        if xs: H.append({"c":round(yy),"a":min(xs),"b":max(xs),"perim":True})

def snap(L,P):
    for l in L:
        for e in ("a","b"):
            best=None
            for p in P:
                if p["a"]-SNAP<=l["c"]<=p["b"]+SNAP:
                    d=abs(p["c"]-l[e])
                    if d<=SNAP and (best is None or d<best[0]): best=(d,p["c"])
            if best: l[e]=best[1]
for _ in range(3): snap(H,V); snap(V,H)
SNAP=520
for _ in range(2): snap(H,V); snap(V,H)
# extend a line to an end-touching perpendicular (closing small overhangs) done by snap

# nodes along each line = perpendicular crossings + own ends
EPS=5
def split(L,P):
    bays=[]
    for l in L:
        pts={l["a"],l["b"]}
        for p in P:
            if l["a"]-EPS<=p["c"]<=l["b"]+EPS and p["a"]-EPS<=l["c"]<=p["b"]+EPS: pts.add(p["c"])
        pts=sorted(x for x in pts if l["a"]-EPS<=x<=l["b"]+EPS)
        for u,v in zip(pts,pts[1:]):
            if v-u>50: bays.append({"c":l["c"],"a":u,"b":v,"line":id(l),**({"force":l["force"],"note":l["note"]} if "force" in l else {})})
    return bays
HB=split(H,V); VB=split(V,H)

# labels
d=fitz.open(pdf); p=d[int(page)]
labs=[]
for blk in p.get_text("dict")["blocks"]:
    for ln in blk.get("lines",[]):
        t="".join(s["text"] for s in ln["spans"]).strip().replace(" ","")
        if not re.fullmatch(r"(W\d+X\d+|BU\d+[xX]\d+(?:[xX]\d+)*|HSS\d+[xX]\d+[xX]\d+(?:mm)?|W\d+x\d+)",t,re.I): continue
        x0,y0,x1,y1=ln["bbox"]; xc,yc=(x0+x1)/2,(y0+y1)/2
        if not (bx0<=xc<=bx1 and by0<=yc<=by1): continue
        dx,dy=ln["dir"]; o="H" if abs(dy)<0.2 else ("V" if abs(dx)<0.2 else "D")
        labs.append({"t":t.upper().replace("BU675X200","BU675x200").replace("BU650X250","BU650x250"),
                     "x":mx*xc+cx,"y":my*yc+cy,"o":o})
def assign(bays,o):
    for lb in [l for l in labs if l["o"]==o]:
        best=None
        for bb in bays:
            along=lb["x"] if o=="H" else lb["y"]; perp=lb["y"] if o=="H" else lb["x"]
            if bb["a"]-250<=along<=bb["b"]+250:
                dd=abs(bb["c"]-perp)
                if dd<=900 and (best is None or dd<best[0]): best=(dd,bb)
        if best: best[1].setdefault("labs",[]).append(lb["t"])
    for bb in bays:
        if "force" in bb: bb["sect"]=bb["force"]; continue
        if bb.get("labs"): bb["sect"]=collections.Counter(bb["labs"]).most_common(1)[0][0]
    # propagate along same line
    byline=collections.defaultdict(list)
    for bb in bays: byline[bb["line"]].append(bb)
    for L in byline.values():
        L.sort(key=lambda z:z["a"])
        for _ in range(len(L)):
            for i,bb in enumerate(L):
                if "sect" in bb: continue
                nb=[L[j]["sect"] for j in (i-1,i+1) if 0<=j<len(L) and "sect" in L[j]]
                if nb: bb["sect"]=nb[0]; bb["prop"]=True
assign(HB,"H"); assign(VB,"V")
diag=[l for l in labs if l["o"]=="D"]
res={"H":HB,"V":VB,"diag_labels":diag}
for bb in HB+VB: bb.pop("line",None)
json.dump(res,open(out,"w"))
u=[b for b in HB+VB if "sect" not in b]
print(f"lines H{len(H)} V{len(V)} -> bays H{len(HB)} V{len(VB)}; labels {len(labs)} (diag {len(diag)}); "
      f"labelled {sum('sect' in b and not b.get('prop') for b in HB+VB)}, propagated {sum(bool(b.get('prop')) for b in HB+VB)}, UNLABELLED {len(u)}")
print("sections:",dict(collections.Counter(b.get('sect','?') for b in HB+VB)))
