"""Intersect/merge members so everything connects: split beams at interior node points
(T-joints: secondary beam framing into a girder) and at beam-beam crossings (X).
Columns untouched. clean_model2.json -> clean_model3.json"""
import json, collections, math, sys
INP = sys.argv[1] if len(sys.argv)>1 else "clean_model2.json"
OUT = sys.argv[2] if len(sys.argv)>2 else "clean_model3.json"
M=json.load(open(INP))
nodes=[list(n) for n in M["nodes"]]
members=M["members"]
TOL=30.0  # mm, perpendicular distance for 'point on segment'

# node registry (integer mm key)
reg={}
for i,n in enumerate(nodes,1): reg[(round(n[0]),round(n[1]),round(n[2]))]=i
def getid(x,y,z):
    k=(round(x),round(y),round(z))
    if k not in reg:
        nodes.append([float(k[0]),float(k[1]),float(k[2])]); reg[k]=len(nodes)
    return reg[k]

cols=[m for m in members if m["role"]=="COL"]
beams=[m for m in members if m["role"]=="BEAM"]

# group beams by z-level (both ends same z; skip sloped)
bylvl=collections.defaultdict(list)
for m in beams:
    za=nodes[m["na"]-1][2]; zb=nodes[m["nb"]-1][2]
    if abs(za-zb)<30: bylvl[round((za+zb)/2)].append(m)
    else: bylvl["sloped"].append(m)

def on_seg(px,py,ax,ay,bx,by):
    """perp dist and param t if p within [a,b]"""
    dx,dy=bx-ax,by-ay; L2=dx*dx+dy*dy
    if L2==0: return None
    t=((px-ax)*dx+(py-ay)*dy)/L2
    if t<=1e-6 or t>=1-1e-6: return None   # strictly interior
    cx,cy=ax+t*dx,ay+t*dy
    d=math.hypot(px-cx,py-cy)
    return (d,t) if d<TOL else None

def seg_int(a1,a2,b1,b2):
    """intersection point of 2 segments if interior to both, else None"""
    x1,y1=a1; x2,y2=a2; x3,y3=b1; x4,y4=b2
    den=(x1-x2)*(y3-y4)-(y1-y2)*(x3-x4)
    if abs(den)<1e-6: return None
    t=((x1-x3)*(y3-y4)-(y1-y3)*(x3-x4))/den
    u=((x1-x3)*(y1-y2)-(y1-y3)*(x1-x2))/den
    if 1e-6<t<1-1e-6 and 1e-6<u<1-1e-6:
        return (x1+t*(x2-x1), y1+t*(y2-y1))
    return None

new_members=list(cols)
for z,segs in bylvl.items():
    if z=="sloped":
        new_members+=segs; continue
    # all node points at this level (endpoints of these beams + any node at z)
    pts=set()
    for m in segs:
        pts.add((round(nodes[m["na"]-1][0]),round(nodes[m["na"]-1][1])))
        pts.add((round(nodes[m["nb"]-1][0]),round(nodes[m["nb"]-1][1])))
    for i,n in enumerate(nodes,1):
        if abs(n[2]-z)<30: pts.add((round(n[0]),round(n[1])))
    # crossings add new points
    for i in range(len(segs)):
        a1=(nodes[segs[i]["na"]-1][0],nodes[segs[i]["na"]-1][1])
        a2=(nodes[segs[i]["nb"]-1][0],nodes[segs[i]["nb"]-1][1])
        for j in range(i+1,len(segs)):
            b1=(nodes[segs[j]["na"]-1][0],nodes[segs[j]["na"]-1][1])
            b2=(nodes[segs[j]["nb"]-1][0],nodes[segs[j]["nb"]-1][1])
            ip=seg_int(a1,a2,b1,b2)
            if ip: pts.add((round(ip[0]),round(ip[1])))
    # split each beam at interior points lying on it
    for m in segs:
        ax,ay,az=nodes[m["na"]-1]; bx,by,bz=nodes[m["nb"]-1]
        cuts=[]
        for (px,py) in pts:
            r=on_seg(px,py,ax,ay,bx,by)
            if r: cuts.append((r[1],px,py))
        cuts.sort()
        chain=[(ax,ay)]+[(px,py) for _,px,py in cuts]+[(bx,by)]
        for s in range(len(chain)-1):
            p,q=chain[s],chain[s+1]
            ia=getid(p[0],p[1],z); ib=getid(q[0],q[1],z)
            if ia!=ib:
                new_members.append({"sect":m["sect"],"role":"BEAM","na":ia,"nb":ib})

# dedup
seen=set(); dd=[]
for m in new_members:
    k=(min(m["na"],m["nb"]),max(m["na"],m["nb"]),m["sect"],m["role"])
    if k in seen: continue
    seen.add(k); dd.append(m)

bases=[i+1 for i,n in enumerate(nodes) if abs(n[2])<1]
# dangling check
deg=collections.Counter()
for m in dd: deg[m["na"]]+=1; deg[m["nb"]]+=1
dang=sum(1 for i in range(1,len(nodes)+1) if deg[i]==1)
print(f"nodes {len(nodes)} members {len(dd)} (cols {sum(1 for m in dd if m['role']=='COL')}, beams {sum(1 for m in dd if m['role']=='BEAM')})")
print(f"dangling nodes now: {dang}  (bases {len(bases)})")
json.dump({"nodes":nodes,"members":dd,"bases":bases,"levels":M["levels"]},open(OUT,"w"))
print("wrote", OUT)
