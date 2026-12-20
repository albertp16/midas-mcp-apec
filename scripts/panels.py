"""Closed panels of the beam graph at a level + one-way load path helpers (shared by floor_loads.py
and build_loads.py). Panels = CCW bounded faces of the planar graph of BEAM members at elevation z."""
import json, math, collections
M=json.load(open("model_v5.json")); nodes=M["nodes"]; N={i+1:n for i,n in enumerate(nodes)}
E={k:m for k,m in enumerate(M["members"],1)}

def faces_at(z,maxarea=1e9):
    adj=collections.defaultdict(set)
    for m in M["members"]:
        if m["role"]!="BEAM": continue
        a,b=N[m["na"]],N[m["nb"]]
        if abs(a[2]-z)<1 and abs(b[2]-z)<1: adj[m["na"]].add(m["nb"]); adj[m["nb"]].add(m["na"])
    ang=lambda u,v: math.atan2(N[v][1]-N[u][1],N[v][0]-N[u][0])
    order={u:sorted(vs,key=lambda v:ang(u,v)) for u,vs in adj.items()}
    used=set(); faces=[]
    for u in order:
        for v in order[u]:
            if (u,v) in used: continue
            face=[]; a,b=u,v
            for _ in range(500):
                used.add((a,b)); face.append(a)
                nb=order[b]; i=nb.index(a)
                c=nb[(i-1)%len(nb)]          # next edge clockwise from the reverse edge -> face on the left
                a,b=b,c
                if (a,b)==(u,v): break
            pts=[N[k] for k in face]
            area=sum(pts[i][0]*pts[(i+1)%len(pts)][1]-pts[(i+1)%len(pts)][0]*pts[i][1] for i in range(len(pts)))/2e6
            faces.append((area,face))
    return [(a,f) for a,f in faces if 0.05<a<=maxarea]   # CCW bounded faces (outer face is negative)

faceN=max(n[1] for n in nodes if abs(n[2])<1 and n[0]>-1000); faceS=min(n[1] for n in nodes if abs(n[2])<1 and n[0]>-1000)
def deck_axis(z,f):
    """load-transfer (deck / purlin span) axis. 2F: ST-04 span symbols E-W (joists N-S) -> X.
    Roof: N-S joists in every block -> X. Canopy: N/S strips -> X (purlins E-W onto N-S cross members);
    east strip, Y-canopies, NW block -> Y (purlins N-S)."""
    if z in (3450,5450): return "X"
    cy=sum(N[k][1] for k in f)/len(f)
    return "X" if (cy>faceN or cy<faceS) else "Y"

def orient(f,axis):
    """rotate node list so edge 1st->2nd is parallel to the transfer axis (A1 = 0); else best edge + angle."""
    best=None
    for i in range(len(f)):
        a,b=N[f[i]],N[f[(i+1)%len(f)]]; dx,dy=b[0]-a[0],b[1]-a[1]; L=math.hypot(dx,dy)
        al=abs(dx)/L if axis=="X" else abs(dy)/L
        if best is None or al>best[0]: best=(al,i,math.degrees(math.atan2(dy,dx)))
    al,i,ang=best
    f2=f[i:]+f[:i]
    tgt=0.0 if axis=="X" else 90.0
    a1=(tgt-ang+90)%180-90
    return f2, (0.0 if al>0.999 else round(a1,2))

def oneway_edge_area(f,axis,n=400):
    """tributary area (m2) each panel edge receives when the load spans one-way along `axis`: strips
    parallel to the axis, half of each strip to the edge at either end. Returns {(node_i,node_j): m2}."""
    ia,ip=(0,1) if axis=="X" else (1,0)          # along-axis coord, perpendicular coord
    P=[N[k] for k in f]; lo=min(p[ip] for p in P); hi=max(p[ip] for p in P); d=(hi-lo)/n
    out=collections.defaultdict(float)
    for s in range(n):
        c=lo+(s+0.5)*d; hits=[]
        for i in range(len(P)):
            a,b=P[i],P[(i+1)%len(P)]
            if (a[ip]-c)*(b[ip]-c)<0:
                t=(c-a[ip])/(b[ip]-a[ip]); hits.append((a[ia]+t*(b[ia]-a[ia]),i))
        hits.sort()
        for (x0,i0),(x1,i1) in zip(hits[0::2],hits[1::2]):
            for i in (i0,i1): out[(f[i],f[(i+1)%len(f)])]+=(x1-x0)*d/2/1e6
    return out

elem_of={frozenset((m["na"],m["nb"])):k for k,m in E.items()}
