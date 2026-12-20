"""Overlay graph bays (colored by section, text) on the plan render. Usage:
py graph_overlay.py <png> <x0pt> <y0pt> <cal.json> <graph.json> <out_prefix>"""
import sys, json
import numpy as np
from PIL import Image, ImageDraw, ImageFont
png,x0,y0,calf,gf,pre=sys.argv[1],float(sys.argv[2]),float(sys.argv[3]),sys.argv[4],sys.argv[5],sys.argv[6]
cal=json.load(open(calf))
def fit(pairs):
    a=np.array(pairs,float); A=np.vstack([a[:,0],np.ones(len(a))]).T
    return np.linalg.lstsq(A,a[:,1],rcond=None)[0]
mx,cx=fit(cal["x"]); my,cy=fit(cal["y"]); PX=300/72
def topx(xm,ym): return ((xm-cx)/mx-x0)*PX, ((ym-cy)/my-y0)*PX
G=json.load(open(gf)); im=Image.open(png).convert("RGB"); d=ImageDraw.Draw(im)
try: f=ImageFont.truetype("arial.ttf",26)
except Exception: f=ImageFont.load_default()
pal={}; cols=[(230,0,0),(0,0,230),(200,0,200),(0,150,150),(230,120,0),(120,60,0),(0,0,0),(160,0,80),(0,110,0),(90,90,255),(255,0,120)]
for o in ("H","V"):
    for b in G[o]:
        s=b.get("sect","?"); c=pal.setdefault(s,cols[len(pal)%len(cols)]) if s!="?" else (255,0,255)
        if o=="H": p1=topx(b["a"],b["c"]); p2=topx(b["b"],b["c"])
        else: p1=topx(b["c"],b["a"]); p2=topx(b["c"],b["b"])
        d.line([p1,p2],fill=c,width=9 if s=="?" else 5)
        mxp=((p1[0]+p2[0])/2,(p1[1]+p2[1])/2)
        txt=s.replace("BU675x200","BU675").replace("BU650x250","BU650")+("*" if b.get("prop") else "")
        d.text((mxp[0]+6,mxp[1]+4),txt,fill=c,font=f)
W,Hh=im.size
im.crop((0,0,W,Hh//2)).resize((W*2//3,Hh//3)).save(pre+"_top.png")
im.crop((0,Hh//2,W,Hh)).resize((W*2//3,Hh//3)).save(pre+"_bot.png")
print("legend:",{k:v for k,v in pal.items()})
