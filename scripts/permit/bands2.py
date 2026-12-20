"""Extract beam bands from a 300-dpi plan render; close the thin centerline that splits
each band into two halves (dilate across the band), then take band centerlines.
Usage: py bands2.py <png> <clip_x0_pt> <clip_y0_pt> <cal.json> <out.json> [k=4] [Lmin=40]"""
import sys, json
import numpy as np
from PIL import Image
png,cx0,cy0,calf,out=sys.argv[1],float(sys.argv[2]),float(sys.argv[3]),sys.argv[4],sys.argv[5]
K=int(sys.argv[6]) if len(sys.argv)>6 else 4
LMIN=int(sys.argv[7]) if len(sys.argv)>7 else 40
cal=json.load(open(calf))
def fit(pairs):
    a=np.array(pairs,float); A=np.vstack([a[:,0],np.ones(len(a))]).T
    return np.linalg.lstsq(A,a[:,1],rcond=None)[0]
mx,cxm=fit(cal["x"]); my,cym=fit(cal["y"])
PX=300/72.0
def tomm(px,py): return mx*(cx0+px/PX)+cxm, my*(cy0+py/PX)+cym

img=np.asarray(Image.open(png).convert("RGB")).astype(int)
R,G,B=img[...,0],img[...,1],img[...,2]
COLOR=sys.argv[8] if len(sys.argv)>8 else "green"
if COLOR=="orange": mask=(R>200)&(G>80)&(G<170)&(B<70)
else: mask=(G>70)&(G<170)&(R<60)&(B<60)

def dilate(m,axis,k):
    o=m.copy()
    for s in range(1,k+1):
        o|=np.roll(m,s,axis=axis); o|=np.roll(m,-s,axis=axis)
    return o

def runs(row,Lmin):
    d=np.diff(np.concatenate(([0],row.astype(np.int8),[0])))
    st=np.where(d==1)[0]; en=np.where(d==-1)[0]-1
    return [(a,b) for a,b in zip(st,en) if b-a+1>=Lmin]

def extract(M,Lmin,tmin=12):
    bands=[]; active=[]
    for y in range(M.shape[0]):
        rr=runs(M[y],Lmin); used=set(); new=[]
        for b in active:
            l0,l1=b["last"]; hit=None
            for k,(a0,a1) in enumerate(rr):
                if k in used: continue
                if min(l1,a1)-max(l0,a0) > 0.5*min(l1-l0,a1-a0): hit=k; break
            if hit is None: bands.append(b)
            else:
                used.add(hit); a0,a1=rr[hit]
                b["rows"].append(y); b["x0"].append(a0); b["x1"].append(a1); b["last"]=(a0,a1); new.append(b)
        for k,(a0,a1) in enumerate(rr):
            if k not in used: new.append({"rows":[y],"x0":[a0],"x1":[a1],"last":(a0,a1)})
        active=new
    bands+=active
    return [{"c":float(np.mean(b["rows"])),"a0":float(np.percentile(b["x0"],25)),
             "a1":float(np.percentile(b["x1"],75)),"t":len(b["rows"])} for b in bands if len(b["rows"])>=tmin]

H=extract(dilate(mask,0,K),LMIN); V=extract(dilate(mask,1,K).T,LMIN)
res={"H":[],"V":[]}
for b in H:
    x0,y=tomm(b["a0"],b["c"]); x1,_=tomm(b["a1"],b["c"])
    res["H"].append({"y":round(y),"x0":round(min(x0,x1)),"x1":round(max(x0,x1)),"t":b["t"]})
for b in V:
    x,y0=tomm(b["c"],b["a0"]); _,y1=tomm(b["c"],b["a1"])
    res["V"].append({"x":round(x),"y0":round(min(y0,y1)),"y1":round(max(y0,y1)),"t":b["t"]})
json.dump(res,open(out,"w"))
t=[b["t"] for b in H+V]
print(f"H {len(H)}  V {len(V)}  thickness px median {int(np.median(t))} (min {min(t)}, max {max(t)})")
