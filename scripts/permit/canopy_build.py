"""ST-03 canopy -> canopy.json (members at Z=2700, Y-supports, column split points).
Green = W10X30, orange = HSS (A=175x100x3, B=150x100x3 by nearest circle tag).
Removes the client-crossed W10X30 on grid 5 (F->J). Adds hidden J-line W10X30 under the RC canopy,
the two corner diagonals, and the two Y-supports (PIPE100x6)."""
import json, math, re, collections
import numpy as np, fitz
Z=2700
gr=json.load(open("st03_green.json")); orr=json.load(open("st03_orange.json")); cal=json.load(open("cal03.json"))
M=json.load(open("model_v5.json")); NN={i+1:n for i,n in enumerate(M["nodes"])}
cols=sorted({(round(NN[m["na"]][0]),round(NN[m["na"]][1])) for m in M["members"] if m["role"]=="COL" and NN[m["na"]][2]==0})
CT,GAP,SNAP=130,400,450

def lines(B,key,a,b,color):
    segs=sorted(B,key=lambda s:s[key]); groups=[]
    for s in segs:
        if groups and s[key]-groups[-1][-1][key]<=CT: groups[-1].append(s)
        else: groups.append([s])
    out=[]
    for g in groups:
        w=[s[b]-s[a] for s in g]; c=sum(s[key]*wi for s,wi in zip(g,w))/max(sum(w),1)
        iv=sorted((s[a],s[b]) for s in g); mg=[list(iv[0])]
        for p,q in iv[1:]:
            if p<=mg[-1][1]+GAP: mg[-1][1]=max(mg[-1][1],q)
            else: mg.append([p,q])
        out+=[{"c":c,"a":p,"b":q,"col":color} for p,q in mg]
    return out
H=lines(gr["H"],"y","x0","x1","g")+lines(orr["H"],"y","x0","x1","o")
V=lines(gr["V"],"x","y0","y1","g")+lines(orr["V"],"x","y0","y1","o")
# remove the client-crossed W10X30: grid 5 (y~17.9 m), F->J
before=len(H)
H=[h for h in H if not (h["col"]=="g" and abs(h["c"]-17899)<700 and h["b"]>9000 and h["a"]<16300)]
print("removed crossed W10X30 on grid 5:",before-len(H))
# snap line coordinate to building column lines (canopy face beams run along column lines)
def snapc(l,horiz):
    best=None
    for cx,cy in cols:
        along,perp=(cx,cy) if horiz else (cy,cx)
        if l["a"]-600<=along<=l["b"]+600:
            d=abs(perp-l["c"])
            if d<=SNAP and (best is None or d<best[0]): best=(d,perp)
    if best: l["c"]=best[1]
for l in H:
    if l["col"]=="g": snapc(l,True)
for l in V:
    if l["col"]=="g": snapc(l,False)
# orange HSS lines within 70 mm of a building column line ARE on that line (calibration scatter:
# NW block x 39/1640 -> A/B 89/1690, y 25848 -> 25790; SW block x 2148 -> 2100, y 91 -> 110)
def snap_o(L,horiz):
    vals=sorted({(c[1] if horiz else c[0]) for c in cols}); n=0
    for l in L:
        if l["col"]!="o": continue
        d=min(vals,key=lambda v:abs(v-l["c"]))
        if 0<abs(d-l["c"])<=70: l["c"]=d; n+=1
    return n
print("orange lines snapped to column lines:",snap_o(H,True)+snap_o(V,False))
# hidden W10X30 on J under the RC canopy, grid 1 -> grid 5 (column lines)
jx=max(c[0] for c in cols); ys=sorted(c[1] for c in cols if c[0]==jx)
yJ5=min(ys,key=lambda y:abs(y-17852)); yJ1=max(ys)
V.append({"c":jx,"a":yJ5,"b":yJ1,"col":"g","note":"J W10X30 under RC canopy (hidden)"})
def snap_ends(L,P):
    for l in L:
        for e in ("a","b"):
            best=None
            for p in P:
                if p["a"]-SNAP<=l["c"]<=p["b"]+SNAP:
                    d=abs(p["c"]-l[e])
                    if d<=SNAP and (best is None or d<best[0]): best=(d,p["c"])
            if best: l[e]=best[1]
for _ in range(3): snap_ends(H,V); snap_ends(V,H)
def has_perp(l,e,P):
    return any(p["a"]-5<=l["c"]<=p["b"]+5 and abs(p["c"]-l[e])<=5 for p in P)
# A dangling HSS end beside a building column frames into that column: ST-03 draws the Y-canopy top
# edges on the column flange tip (214/262 mm off the centreline). Move the WHOLE line onto the column
# centreline so it stays straight (the merge pass used to pull only the end -> slanted edge).
def onto_columns(L,P,horiz):
    moved=[]
    for l in L:
        if l["col"]!="o": continue
        for e in ("a","b"):
            if has_perp(l,e,P): continue
            for cx_,cy_ in cols:
                along,perp=(cx_,cy_) if horiz else (cy_,cx_)
                if abs(along-l[e])<=150 and 0<abs(perp-l["c"])<=300:
                    moved.append((round(l["c"]),perp,round(l[e]),along)); l["c"]=perp; l[e]=along; break
    return moved
print("HSS lines moved onto column centrelines (c_old, c_new, end_old, end_new):",
      onto_columns(H,V,True)+onto_columns(V,H,False))
snap_ends(V,H); snap_ends(H,V)
# W10X30 L-corners: two green lines whose ends meet within SNAP join at the corner (NW block: the
# W10X30 from A/22634 turns north on B/1690; the turn used to snap onto the HSS 162 mm inside it)
gH=[l for l in H if l["col"]=="g"]; gV=[l for l in V if l["col"]=="g"]; nc=0
for h in gH:
    for v in gV:
        for eh in ("a","b"):
            for ev in ("a","b"):
                if abs(h[eh]-v["c"])<=SNAP and abs(v[ev]-h["c"])<=SNAP and (h[eh],v[ev])!=(v["c"],h["c"]):
                    h[eh]=v["c"]; v[ev]=h["c"]; nc+=1
print("W10X30 corners joined:",nc)
# an HSS end stopping <=200 mm short of a building column on its own line bears on that column
nb=0
for L,horiz in ((H,True),(V,False)):
    for l in L:
        if l["col"]!="o": continue
        for e,sgn in (("a",-1),("b",1)):
            for cx_,cy_ in cols:
                along,perp=(cx_,cy_) if horiz else (cy_,cx_)
                if abs(perp-l["c"])<1 and 0<(along-l[e])*sgn<=200: l[e]=along; nb+=1
print("HSS ends run on to a column:",nb)
# face W10X30 is continuous along the building face: a column symbol hides 176-701 mm of the green band
# between a cross-member landing and the column, leaving the bay open (no floor-load panel). Merge
# collinear green lines whose gap is <=750 mm.
def close_gaps(L):
    g=sorted([l for l in L if l["col"]=="g"],key=lambda l:(round(l["c"]),l["a"])); out=[]; n=0
    for l in g:
        if out and abs(out[-1]["c"]-l["c"])<1 and 0<l["a"]-out[-1]["b"]<=750:
            out[-1]["b"]=max(out[-1]["b"],l["b"]); n+=1
        else: out.append(l)
    L[:]=[l for l in L if l["col"]!="g"]+out
    return n
print("face W10X30 gaps closed:",close_gaps(H)+close_gaps(V))
# extension pass: a dangling end runs on along its own line to the next perpendicular member
# (<=1700 mm, e.g. cross members cut by the signage outline) or, for W10X30, to a building column (<=700 mm)
def extend(L,P,horiz):
    n=0
    for l in L:
        for e,sgn in (("a",-1),("b",1)):
            if has_perp(l,e,P): continue
            best=None
            if l["col"]=="g":
                for cx_,cy_ in cols:
                    along,perp=(cx_,cy_) if horiz else (cy_,cx_)
                    d=(along-l[e])*sgn
                    if abs(perp-l["c"])<60 and 0<d<=700 and (best is None or d<best): best=d
            for p in P:
                if p["a"]-5<=l["c"]<=p["b"]+5:
                    d=(p["c"]-l[e])*sgn
                    if 0<d<=1700 and (best is None or d<best): best=d
            if best: l[e]+=sgn*best; n+=1
    return n
print("extended ends:",extend(H,V,True)+extend(V,H,False))
print("face W10X30 gaps closed after extension:",close_gaps(H)+close_gaps(V))
EPS=5
def split(L,P):
    bays=[]
    for l in L:
        pts={l["a"],l["b"]}
        for p in P:
            if l["a"]-EPS<=p["c"]<=l["b"]+EPS and p["a"]-EPS<=l["c"]<=p["b"]+EPS: pts.add(p["c"])
        for cx,cy in cols:   # building columns on the line -> nodes
            along,perp=(cx,cy) if L is H else (cy,cx)
            if abs(perp-l["c"])<60 and l["a"]-EPS<=along<=l["b"]+EPS: pts.add(along)
        pts=sorted(pts)
        for u,v in zip(pts,pts[1:]):
            if v-u>50: bays.append(dict(l,a=u,b=v))
    return bays
HB=split(H,V); VB=split(V,H)
# HSS tags (vector circle letters A/B)
p=fitz.open(r"C:\Users\alber\Downloads\JB DUMAGUETE SIBULAN_CD_ST_PERMIT_20261203.pdf")[5]
def fit(pp):
    a=np.array(pp,float); A=np.vstack([a[:,0],np.ones(len(a))]).T; return np.linalg.lstsq(A,a[:,1],rcond=None)[0]
mx,cx=fit(cal["x"]); my,cy=fit(cal["y"])
tags=[(w[4],mx*(w[0]+w[2])/2+cx,my*(w[1]+w[3])/2+cy) for w in p.get_text("words")
      if w[4] in ("A","B") and (w[0]+w[2])/2<930 and 200<(w[1]+w[3])/2<1170]
def sect_of(b,horiz):
    if b["col"]=="g": return "W10X30"
    mxp=((b["a"]+b["b"])/2,b["c"]) if horiz else (b["c"],(b["a"]+b["b"])/2)
    t=min(tags,key=lambda t:math.hypot(t[1]-mxp[0],t[2]-mxp[1]))
    return "HSS175x100x3" if (t[0]=="A" and math.hypot(t[1]-mxp[0],t[2]-mxp[1])<2500) else "HSS150x100x3"
beams=[[b["a"],b["c"],b["b"],b["c"],sect_of(b,True)] for b in HB]+[[b["c"],b["a"],b["c"],b["b"],sect_of(b,False)] for b in VB]
# corner diagonals (NW bay of north canopy; SE corner of east/south canopies)
oH=[l for l in H if l["col"]=="o"]; oV=[l for l in V if l["col"]=="o"]
north=max(oH,key=lambda l:l["c"]); south=min(oH,key=lambda l:l["c"]); east=max(oV,key=lambda l:l["c"])
faceN=max(c[1] for c in cols); faceS=min(c[1] for c in cols)
xcross=sorted({l["c"] for l in oV if l["a"]>=faceN-300})       # north cross members
x0n=north["a"]; x1st=min(x for x in xcross if x>x0n+300)
beams.append([x0n,north["c"],x1st,faceN,"HSS150x100x3"])
beams.append([jx,faceS,east["c"],south["c"],"HSS150x100x3"])
# Y-supports: symbol centres on the west edges of the two Y-canopies (from ST-03)
def ptmm(ox,oy):   # overlay px (0.45 x 300dpi, origin 110,180 pt) -> mm
    xp=110+ox/0.45/(300/72); yp=180+oy/0.45/(300/72); return mx*xp+cx, my*yp+cy
ysup=[]
for ox,oy in ((165,765),(165,1420)):
    xs,ysy=ptmm(ox,oy)
    west=min([l for l in oV if l["a"]-300<=ysy<=l["b"]+300],key=lambda l:abs(l["c"]-xs))
    xs=west["c"]
    ysup.append([xs,ysy,0, xs,ysy,600,"PIPE100x6"])
    ysup.append([xs,ysy,600, xs,ysy-600,Z,"PIPE100x6"])
    ysup.append([xs,ysy,600, xs,ysy+600,Z,"PIPE100x6"])
splits=sorted({(cx_,cy_) for cx_,cy_ in cols for b in beams
               if (abs(b[1]-b[3])<1 and abs(b[1]-cy_)<60 and min(b[0],b[2])-5<=cx_<=max(b[0],b[2])+5)
               or (abs(b[0]-b[2])<1 and abs(b[0]-cx_)<60 and min(b[1],b[3])-5<=cy_<=max(b[1],b[3])+5)})
json.dump({"z":Z,"beams":beams,"ysupports":ysup,"colsplits":splits},open("canopy.json","w"))
print("canopy beams:",len(beams),collections.Counter(b[4] for b in beams))
print("Y-supports at:",[(round(y[0]),round(y[1])) for y in ysup[::3]],"| building columns split at 2.70 m:",len(splits))
print("north outer y",round(north["c"]),"south outer y",round(south["c"]),"east outer x",round(east["c"]),"faces N/S",faceN,faceS,"J",jx)
