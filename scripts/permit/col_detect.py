"""Detect column I-symbols on ST-02 from raster tiles (no vector text), get web orientation,
and pair with PC-n / section tags. Usage: py -I col_detect.py <pdf> <page> <out.json>"""
import sys, json, re, io, collections
import numpy as np, fitz
from PIL import Image
pdf,page,out=sys.argv[1],int(sys.argv[2]),sys.argv[3]
d=fitz.open(pdf); p=d[page]; PX=300/72
X0,Y0,X1,Y1=255,370,770,1160
W,H=int((X1-X0)*PX),int((Y1-Y0)*PX)
canvas=Image.new("RGB",(W,H),"white")
for info in p.get_image_info(xrefs=True):
    b=info["bbox"]
    if b[2]<X0 or b[0]>X1 or b[3]<Y0 or b[1]>Y1: continue
    im=Image.open(io.BytesIO(d.extract_image(info["xref"])["image"])).convert("RGB")
    tw,th=int(round((b[2]-b[0])*PX)),int(round((b[3]-b[1])*PX))
    canvas.paste(im.resize((tw,th)),(int(round((b[0]-X0)*PX)),int(round((b[1]-Y0)*PX))))
canvas.save("st02_raster.png")
A=np.asarray(canvas).astype(int)
dark=(A[...,0]<70)&(A[...,1]<70)&(A[...,2]<70)
# opening: remove thin lines (erode 2px, dilate 2px)
def erode(m,k):
    o=m.copy()
    for ax in (0,1):
        for s in range(1,k+1): o&=np.roll(m,s,ax)&np.roll(m,-s,ax)
    return o
def dilate(m,k):
    o=m.copy()
    for ax in (0,1):
        for s in range(1,k+1): o|=np.roll(m,s,ax)|np.roll(m,-s,ax)
    return o
m=dilate(erode(dark,1),3)   # keep thick strokes, then merge flanges+web into one blob
# connected components (BFS)
lab=np.zeros(m.shape,int); comps=[]; cur=0
ys,xs=np.nonzero(m)
seen=set()
for y0,x0 in zip(ys,xs):
    if lab[y0,x0]: continue
    cur+=1; stack=[(y0,x0)]; lab[y0,x0]=cur; pts=[]
    while stack:
        y,x=stack.pop(); pts.append((y,x))
        for dy,dx in ((1,0),(-1,0),(0,1),(0,-1)):
            yy,xx=y+dy,x+dx
            if 0<=yy<m.shape[0] and 0<=xx<m.shape[1] and m[yy,xx] and not lab[yy,xx]:
                lab[yy,xx]=cur; stack.append((yy,xx))
    a=np.array(pts); comps.append((a[:,1].min(),a[:,0].min(),a[:,1].max(),a[:,0].max(),len(a)))
# calibration ST-02 (1:100)
calx=[(280,0),(338,2054),(453,6107),(497,7654),(538,9104),(561,9904),(586,10804),(694,14604),(736,16104)]
caly=[(398,25899),(490,22649),(532,21149),(591,18449),(624,17899),(671,16249),(779,12449),(894,8399),(943,6649),(991,4949),(1041,3199),(1132,0)]
def fit(pp):
    a=np.array(pp,float); M=np.vstack([a[:,0],np.ones(len(a))]).T; return np.linalg.lstsq(M,a[:,1],rcond=None)[0]
mx,cx=fit(calx); my,cy=fit(caly)
cols=[]
for x0,y0,x1,y1,n in comps:
    w,h=x1-x0+1,y1-y0+1; L,S=max(w,h),min(w,h)
    if 34<=L<=110 and 14<=S<=50 and L/S>=1.4 and n>=200:
        xc,yc=(x0+x1)/2,(y0+y1)/2
        xpt,ypt=X0+xc/PX,Y0+yc/PX
        cols.append({"x":round(mx*xpt+cx),"y":round(my*ypt+cy),"web":"X" if w>h else "Y",
                     "depth_mm":round(L/PX*35.28),"flange_mm":round(S/PX*35.28),"pt":[round(xpt,1),round(ypt,1)]})
# tags: lines containing PC-n and/or size
tags=[]
for blk in p.get_text("dict")["blocks"]:
    for ln in blk.get("lines",[]):
        t=" ".join(s["text"] for s in ln["spans"]).strip()
        if re.search(r"PC-\d|W\d+X\d+|BU\d+X\d+",t,re.I):
            x0,y0,x1,y1=ln["bbox"]; xc,yc=(x0+x1)/2,(y0+y1)/2
            if X0<=xc<=X1 and Y0<=yc<=Y1: tags.append({"t":t,"x":mx*xc+cx,"y":my*yc+cy})
json.dump({"cols":cols,"tags":tags},open(out,"w"),indent=1)
print("column symbols:",len(cols)," tags:",len(tags))
print("web dirs:",collections.Counter(c["web"] for c in cols))
print("sizes (depth x flange mm):",collections.Counter((c["depth_mm"]//25*25,c["flange_mm"]//25*25) for c in cols).most_common(8))
