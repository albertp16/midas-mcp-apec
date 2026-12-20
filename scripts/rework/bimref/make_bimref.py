"""Revised steel BIM reference: section changes only, REV-J3 (as issued 2026-12-05) > the model snapshot.
Usage: py bimref/make_bimref.py <snapshot.json> <out.pdf> <REV label> <date> "<status line>" """
import json, math, sys, os, collections
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages
from matplotlib.textpath import TextPath
from matplotlib.font_manager import FontProperties
from matplotlib.patches import Rectangle, Polygon, Circle
HERE=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,HERE)
import data as D
from revj3 import GX, GY
snap,out,REV,DATE,STATUS=sys.argv[1:6]
OR="#e8590c"; DK="#111111"; GR="#666666"; LG="#bbbbbb"; GN="#1a7f37"; PW,PH=1191,842
cols,beams,log=D.build(json.load(open(snap)))
model=json.load(open(snap)); N={int(k):v for k,v in model["nodes"].items()}
NSCHED=max(1,-(-sum(1 for b in beams if b["changed"])//174)); BR=collections.defaultdict(list)                       # chevrons: apex -> legs
for k,v in model.get("braces",{}).items(): BR[tuple(v["p"][1])].append(dict(v,elem=k))
NBS=1 if BR else 0; NSHEET=3+NBS+NSCHED; TITLE=f"JB DUMAGUETE (SIBULAN) - STEEL FRAME, {REV}"
BOLD=FontProperties(weight="bold"); REG=FontProperties()
def tw(s,fs,bold=False):
    return max(TextPath((0,0),l,size=fs,prop=BOLD if bold else REG).get_extents().width for l in s.split("\n"))
def page(pdf,sub,expl,n):
    fig=plt.figure(figsize=(PW/72,PH/72)); ax=fig.add_axes([0,0,1,1]); ax.set_xlim(0,PW); ax.set_ylim(PH,0); ax.axis("off")
    ax.text(21,32,TITLE,fontsize=13,fontweight="bold",color=DK,va="center"); ax.text(21,56,sub,fontsize=10.5,color=DK,va="center")
    for i,l in enumerate(expl): ax.text(21,73+8*i,l,fontsize=6.3,color=GR,va="center")
    ax.plot([21,PW-21],[806,806],color=DK,lw=0.8)
    ax.text(21,817,STATUS,fontsize=5.5,fontweight="bold",color=OR,va="center")
    ax.text(PW-21,817,f"APEC  |  {DATE}  |  sheet {n} of {NSHEET}  |  {REV}",fontsize=6.4,color=DK,va="center",ha="right")
    # key
    ax.text(PW-21,28,f"orange: REV-J3 shape > {REV} shape (changed)",fontsize=6,color=OR,ha="right",va="center")
    ax.text(PW-21,38,"black: same shape as REV-J3",fontsize=6,color=DK,ha="right",va="center")
    ax.text(PW-21,48,"green: member not in REV-J3",fontsize=6,color=GN,ha="right",va="center")
    return fig,ax
def table(ax,x,y,head,widths,rows,fs=6.0,rh=9.6,colors=None,bold0=False):
    """rows: list of lists of str; colors: per row colour (or per cell list). Returns the y under the table."""
    W=sum(widths); ax.add_patch(Rectangle((x,y),W,rh+1.5,fc="#eeeeea",ec="none"))
    cx=x
    for h,w in zip(head,widths): ax.text(cx+3,y+(rh+1.5)/2,h,fontsize=fs,fontweight="bold",color=DK,va="center"); cx+=w
    y+=rh+1.5
    for i,r in enumerate(rows):
        cx=x; c=colors[i] if colors else DK
        for j,(t,w) in enumerate(zip(r,widths)):
            cc=c[j] if isinstance(c,(list,tuple)) else c
            ax.text(cx+3,y+rh/2,t,fontsize=fs,color=cc,va="center",fontweight="bold" if (bold0 and j==0) else "normal"); cx+=w
        ax.plot([x,x+W],[y+rh,y+rh],color="#dddddd",lw=0.3); y+=rh
    return y
# ---------------------------------------------------------------- sheet 1: the changes
pdf=PdfPages(out)
nb=sum(1 for b in beams if b["changed"] and not b["isnew"]); nn=sum(1 for b in beams if b["isnew"]); nc=sum(c["changed"] and not c["isnew"] for c in cols); ncn=sum(c["isnew"] for c in cols); nnew=sum(1 for b in beams if b["isnew"] and b["oldtxt"]=="new member")
fig,ax=page(pdf,f"SECTION CHANGES FROM REV-J3 (BIM REFERENCE OF 2026-12-05) TO {REV}",
    [f"Every member reads REV-J3 shape > {REV} shape. Member positions, levels, column orientation and end connections stay as REV-J3, except the framing changes listed at the right. Changed: {nc} of {len(cols)-ncn} column storeys, {nb} of {len(beams)-nn} beam spans; {nnew} new spans; {nn-nnew} edge members at x -0.70 are in the model but not in the REV-J3 list."+(f" {ncn} new column (green)." if ncn else "")],1)
# columns
ax.text(21,104,f"Columns ({len(cols)-ncn} storeys"+(f", {ncn} new)" if ncn else ")"),fontsize=8,fontweight="bold",color=DK,va="center")
rows=[[c["mark"],c["storey"],f"{c['x']:.3f}, {c['y']:.3f}",c["old"],c["new"] if c["changed"] else "same",c["dep"]] for c in cols]
half=(len(rows)+1)//2; cw=[26,34,62,48,48,24]
for i,part in enumerate((rows[:half],rows[half:])):
    cl=[[DK,DK,DK,DK,(GN if cols[i*half+j]["isnew"] else OR if cols[i*half+j]["changed"] else GR),DK] for j in range(len(part))]
    table(ax,21+i*(sum(cw)+12),114,["Col","Storey","Centre X, Y (m)","REV-J3",REV,"depth"],cw,part,colors=cl,rh=10.2)
# beams by change
x0=21+2*(sum(cw)+12)+10
ax.text(x0,104,"Beams, by change",fontsize=8,fontweight="bold",color=DK,va="center")
cnt=collections.defaultdict(lambda:[0,0,0.0])
for b in beams:
    k=(b["old"] or b["oldtxt"],b["new"]); cnt[k][0 if b["level"]=="2F" else 1]+=1; cnt[k][2]+=b["span"]
keys=sorted(cnt,key=lambda k:(k[0] in ("new member","not listed"),k[0]==k[1],-cnt[k][2]))
rows=[[k[0],k[1] if k[0]!=k[1] else "same",str(cnt[k][0] or "-"),str(cnt[k][1] or "-"),f"{cnt[k][2]:.1f}"] for k in keys]
cl=[[DK,(GN if k[0] in ("new member","not listed") else OR if k[0]!=k[1] else GR),DK,DK,DK] for k in keys]
yb=table(ax,x0,114,["REV-J3",REV,"2F spans","Roof spans","m"],[58,52,40,46,34],rows,colors=cl,rh=10.2)
# shapes
x1=x0+250
ax.text(x1,104,f"Shapes of {REV}",fontsize=8,fontweight="bold",color=DK,va="center")
use=collections.defaultdict(lambda:[0,0])
for c in cols: use[c["new"]][0]+=1
for b in beams: use[b["new"]][1]+=1
sh=sorted(use,key=lambda s:(-float(s.split("x")[1])))
rows=[[s,D.metric(s)]+[str(v) for v in D.dims(s)]+[str(use[s][0] or "-"),str(use[s][1] or "-")] for s in sh]
ys=table(ax,x1,114,["Shape","Metric","d","bf","tw","tf","kg/m","col.","beam"],[46,52,24,24,24,24,30,24,26],rows,rh=10.2,bold0=True)
ncs=len({c["new"] for c in cols}); nbs=len({b["new"] for b in beams})
ax.text(x1,ys+10,f"{nbs} beam shapes, {ncs} column shapes, {len(use)} shapes in all (mm; AISC shapes, ASTM A36).",fontsize=6.3,color=GR,va="center")
gone=sorted({c["old"] for c in cols if not c["isnew"]}|{b["old"] for b in beams if b["old"]})
gone=[g for g in gone if g not in use]
if BR:
    bc=collections.Counter(l["sect"] for q in BR.values() for l in q)
    ax.text(x1,ys+30,f"Braces: {len(BR)} chevrons, "+", ".join(f"{s} ({n} legs)" for s,n in sorted(bc.items()))+"; ASTM A500 Gr. B.",fontsize=6.3,color=GN,va="center"); ys+=10
ax.text(x1,ys+(10 if BR else 20),"REV-J3 shapes no longer used: "+(", ".join(gone) or "none")+".",fontsize=6.3,color=GR,va="center")
# framing changes
yf=max(yb,ys+(20 if BR else 30))+22
ax.text(x0,yf,"Framing changes from REV-J3",fontsize=8,fontweight="bold",color=DK,va="center")
FR=json.load(open(sys.argv[6] if len(sys.argv)>6 else os.path.join(HERE,"framing_changes.json")))
for i,l in enumerate(FR): ax.text(x0,yf+13+9.5*i,l,fontsize=6.3,color=DK,va="center")
pdf.savefig(fig); plt.close(fig)
# ---------------------------------------------------------------- plans
S=23.0
def plan(pdf,lv,zt,title,n):
    cl=[c for c in cols if (c["storey"]=="GF-2F")==(lv=="2F")]; bl=[b for b in beams if b["level"]==lv]
    fig,ax0=page(pdf,title,[f"Beams on their lines in the model; columns of the storey below this level at the model's column lines, drawn to size. Tag beside each member: REV-J3 shape > {REV} shape where it changes, the shape alone where it does not."],n)
    xmin,xmax,ymin,ymax=-2.6,18.6,-1.5,27.3
    ax=fig.add_axes([40/PW,1-(96+(ymax-ymin)*S)/PH,(xmax-xmin)*S/PW,(ymax-ymin)*S/PH]); ax.set_xlim(xmin,xmax); ax.set_ylim(ymin,ymax); ax.set_aspect("equal"); ax.axis("off")
    for g,x in GX.items():
        if g.startswith("X"): continue
        ax.plot([x,x],[-0.6,26.6],color="#cccccc",lw=0.4,ls=(0,(4,3)),zorder=0); ax.add_patch(Circle((x,27.0),0.3,fc="white",ec=DK,lw=0.5)); ax.text(x,27.0,g,fontsize=6.5,ha="center",va="center")
    for g,y in GY.items():
        if g.startswith("Y"): continue
        ax.plot([-0.9,17.0],[y,y],color="#cccccc",lw=0.4,ls=(0,(4,3)),zorder=0); ax.add_patch(Circle((-1.6,y),0.3,fc="white",ec=DK,lw=0.5)); ax.text(-1.6,y,g,fontsize=6.5 if len(g)<2 else 5.6,ha="center",va="center")
    boxes=[]; segs=[(tuple(b["a"]),tuple(b["b"]),i) for i,b in enumerate(bl)]
    def cost(box,own):
        c=0
        for q in boxes:
            ox=min(box[2],q[2])-max(box[0],q[0]); oy=min(box[3],q[3])-max(box[1],q[1])
            if ox>0 and oy>0: c+=1000*ox*oy+200
        for a,b,i in segs:
            if i==own: continue
            # segment against the box (axis-aligned members: bounding test is exact)
            if min(a[0],b[0])<box[2] and max(a[0],b[0])>box[0] and min(a[1],b[1])<box[3] and max(a[1],b[1])>box[1]: c+=30
        if box[0]<xmin+0.1 or box[2]>xmax-0.1 or box[1]<ymin+0.1 or box[3]>ymax-0.1: c+=500
        return c
    # beams
    for i,b in enumerate(bl):
        col=GN if b["isnew"] else OR if b["changed"] else DK
        ax.plot([b["a"][0],b["b"][0]],[b["a"][1],b["b"][1]],color=col,lw=1.5 if b["changed"] else 0.9,solid_capstyle="butt",zorder=2)
    # chevrons of the storey below this level
    for ap,lg in BR.items():
        if abs(ap[2]-zt)>0.01: continue
        f=sorted([l["p"][0][:2] for l in lg]); hz=abs(f[0][1]-f[1][1])<0.01
        ax.plot([f[0][0],f[1][0]],[f[0][1],f[1][1]],color=GN,lw=4.2,alpha=0.35,solid_capstyle="butt",zorder=1.5)
        t=f"chevron below\n{lg[0]['sect']}"; fs=4.2; w=tw(t,fs,True)/S+0.1; h=fs*2.5/S+0.06; mx,my=(f[0][0]+f[1][0])/2,(f[0][1]+f[1][1])/2
        out_=(0,1) if (hz and my>20) else (-1,0) if mx<1 else (1,0); bw,bh=(w,h) if hz else (h,w)
        cx=mx+out_[0]*(0.62+bw/2); cy=my+out_[1]*(0.12+bh/2)
        ax.text(cx,cy,t,fontsize=fs,fontweight="bold",color=GN,ha="center",va="center",rotation=0 if hz else 90,linespacing=1.05,zorder=8,bbox=dict(boxstyle="square,pad=0.05",fc="white",ec="none",alpha=0.9)); boxes.append((cx-bw/2,cy-bh/2,cx+bw/2,cy+bh/2))
    # columns to size
    for c in cl:
        d,bf,_,_,_=D.dims(c["new"]); d/=1000; bf/=1000; w,h=(d,bf) if c["dep"]=="X" else (bf,d)
        ax.add_patch(Rectangle((c["mx"]-w/2,c["my"]-h/2),w,h,fc=GN if c["isnew"] else OR if c["changed"] else DK,ec="none",zorder=4)); boxes.append((c["mx"]-w/2-0.05,c["my"]-h/2-0.05,c["mx"]+w/2+0.05,c["my"]+h/2+0.05))
    # column tags first
    for c in cl:
        t=f"new column\n{c['new']}" if c["isnew"] else f"{c['mark']} {c['old']}\n> {c['new']}" if c["changed"] else f"{c['mark']} {c['new']}"; fs=4.4
        w=tw(t,fs,True)/S+0.12; h=(fs*1.25*(t.count("\n")+1))/S+0.08; best=None
        for j,(dx,dy) in enumerate(((1,1),(-1,1),(1,-1),(-1,-1),(1,0),(-1,0),(0,1),(0,-1))):
            for k,off in enumerate((0.35,0.75)):
                cx=c["mx"]+dx*(w/2+off*0.6 if dx else 0); cy=c["my"]+dy*(h/2+off if dy else 0)
                if dx and dy: cx=c["mx"]+dx*(w/2+0.2)
                box=(cx-w/2,cy-h/2,cx+w/2,cy+h/2); cc=cost(box,-1)+0.1*j+0.3*k
                if best is None or cc<best[0]: best=(cc,box,cx,cy)
        _,box,cx,cy=best; boxes.append(box)
        ax.text(cx,cy,t,fontsize=fs,fontweight="bold",color=GN if c["isnew"] else OR if c["changed"] else DK,ha="center",va="center",linespacing=1.05,zorder=7,
                bbox=dict(boxstyle="round,pad=0.15",fc="white",ec=GN if c["isnew"] else OR if c["changed"] else "#999999",lw=0.4))
    # beam tags, short spans first
    for i,b in sorted(enumerate(bl),key=lambda ib:ib[1]["span"]):
        a,q=b["a"],b["b"]; L=math.dist(a,q); ang=math.degrees(math.atan2(q[1]-a[1],q[0]-a[0])); ang=(ang+90)%180-90
        if ang<-89.9: ang=90.0                      # vertical tags read from the right
        one=f"{b['old']} > {b['new']}" if (b["changed"] and not b["isnew"]) else b["new"]; fs=3.9 if b["changed"] else 3.6
        t=one
        if b["changed"] and not b["isnew"] and tw(one,fs)/S>L-0.25: t=f"{b['old']} >\n{b['new']}"
        w=tw(t,fs)/S+0.06; h=(fs*1.2*(t.count("\n")+1))/S+0.04
        ux,uy=(q[0]-a[0])/L,(q[1]-a[1])/L; nx,ny=-uy,ux; ca,sa=abs(math.cos(math.radians(ang))),abs(math.sin(math.radians(ang)))
        bw,bh=w*ca+h*sa,w*sa+h*ca; best=None
        for j,tt in enumerate((0.5,0.36,0.64,0.25,0.75,0.15,0.85)):
            for side in (1,-1):
                off=h/2+0.10; cx=a[0]+ux*L*tt+nx*off*side; cy=a[1]+uy*L*tt+ny*off*side
                box=(cx-bw/2,cy-bh/2,cx+bw/2,cy+bh/2); cc=cost(box,i)+0.05*j+(0.02 if side<0 else 0)
                if best is None or cc<best[0]: best=(cc,box,cx,cy)
        _,box,cx,cy=best; boxes.append(box)
        ax.text(cx,cy,t,fontsize=fs,color=GN if b["isnew"] else OR if b["changed"] else "#333333",ha="center",va="center",rotation=ang,rotation_mode="anchor",linespacing=1.0,zorder=6,
                bbox=dict(boxstyle="square,pad=0.03",fc="white",ec="none",alpha=0.9))
    ax.plot([0,5],[-1.1,-1.1],color=DK,lw=1.2); ax.text(0,-1.35,"0",fontsize=5.5,ha="center",va="center"); ax.text(5,-1.35,"5 m",fontsize=5.5,ha="center",va="center")
    # right panel
    x0=560
    nch=sum(1 for b in bl if b["changed"] and not b["isnew"])
    ax0.text(x0,104,f"Beams changed on this level ({nch} of {sum(1 for b in bl if not b['isnew'])} spans)",fontsize=8,fontweight="bold",color=DK,va="center")
    cnt=collections.Counter((b["old"] or b["oldtxt"],b["new"]) for b in bl)
    keys=sorted(cnt,key=lambda k:(k[0] in ("new member","not listed"),k[0]==k[1],-cnt[k]))
    rows=[[k[0],("> "+k[1]) if k[0]!=k[1] else "same",f"{cnt[k]} span"+("s" if cnt[k]>1 else "")] for k in keys]
    table(ax0,x0,114,["REV-J3",REV,""],[70,70,50],rows,colors=[[DK,(GN if k[0] in ("new member","not listed") else OR if k[0]!=k[1] else GR),GR] for k in keys],rh=10.5)
    x1=x0+230; st="GF-2F" if lv=="2F" else "2F-RF"
    ax0.text(x1,104,f"Columns {st} ({sum(c['changed'] and not c['isnew'] for c in cl)} of {sum(not c['isnew'] for c in cl)} change"+(f", {sum(c['isnew'] for c in cl)} new)" if any(c['isnew'] for c in cl) else ")"),fontsize=8,fontweight="bold",color=DK,va="center")
    rows=[[c["mark"],c["old"],("> "+c["new"]) if c["changed"] else "same",c["dep"]] for c in cl]
    table(ax0,x1,114,["Col","REV-J3",REV,"depth"],[30,60,64,30],rows,colors=[[DK,DK,(GN if c["isnew"] else OR if c["changed"] else GR),DK] for c in cl],rh=10.5)
    pdf.savefig(fig); plt.close(fig)
plan(pdf,"2F",3.95,"SECOND-FLOOR FRAMING (top of steel +3.95)",2)
plan(pdf,"RF",7.95,"ROOF FRAMING (top of steel +7.95)",3)
# ---------------------------------------------------------------- brace elevations
def gridname(v,G):
    return next((k for k,g in G.items() if abs(g-v)<0.03 and not k.startswith(("X","Y"))),None)
def braces(pdf,n):
    fig,ax0=page(pdf,"CHEVRON BRACES (inverted V, inside the walls)",["Work points on the column and beam centrelines of the model, in metres. Every leg is new (green). Levels: 0.00, +3.95, +7.95. Brace and gusset connections are not designed yet."],n)
    ln=collections.defaultdict(list)
    for ap,lg in BR.items():
        d=0 if abs(lg[0]["p"][0][1]-ap[1])<0.01 else 1; ln[(d,round(ap[1-d],2))].append((ap,lg))
    SC=44.0; pos=[(60,470),(470,470),(60,785),(470,785)]
    for (key,ls),(ox,oy) in zip(sorted(ln.items(),key=lambda q:-len(q[1])),pos):
        d,c=key; ends=sorted({round(l["p"][0][d],3) for _,g in ls for l in g}); lo,hi=ends[0],ends[-1]; X=lambda v:ox+(v-lo)*SC*(0.95); Y=lambda z:oy-40-z*SC*0.72
        G=GX if d==0 else GY; nm=gridname(c,GX if d==1 else GY); zm=max(ap[2] for ap,_ in ls)
        ax0.text(ox-20,Y(zm)-34,f"{'Grid '+nm if nm else ('y ' if d==0 else 'x ')+format(c,'.2f')} ({'x' if d==1 else 'y'} {c:.2f}), seen along {'Y' if d==0 else 'X'}",fontsize=8,fontweight="bold",color=DK,va="center")
        for e in ends:
            for st,(z0,z1) in (("GF-2F",(0,3.95)),("2F-RF",(3.95,7.95))):
                if z1>zm+0.01: continue
                q=[k for k in cols if k["storey"]==st and abs((k["mx"],k["my"])[d]-e)<0.05 and abs((k["mx"],k["my"])[1-d]-c)<0.05]
                if not q: continue
                ax0.plot([X(e)]*2,[Y(z0),Y(z1)],color=OR if q[0]["changed"] else DK,lw=2.2,solid_capstyle="butt"); ax0.text(X(e)-5,Y((z0+z1)/2),q[0]["new"],fontsize=5.6,rotation=90,ha="center",va="center",color=OR if q[0]["changed"] else DK,bbox=dict(boxstyle="square,pad=0.1",fc="white",ec="none"))
            g=gridname(e,G); ax0.text(X(e),Y(0)+11,f"{g+'  ' if g else ''}{e:.2f}",fontsize=6,ha="center",va="center",color=DK)
        for ap,lg in ls:
            f=sorted(l["p"][0][d] for l in lg); z0=lg[0]["p"][0][2]
            bm=next((b["new"] for b in beams if b["level"]==("2F" if ap[2]<5 else "RF") and abs(b["a"][1-d]-c)<0.05 and abs(b["b"][1-d]-c)<0.05 and min(b["a"][d],b["b"][d])-0.05<=ap[d]<=max(b["a"][d],b["b"][d])+0.05),"")
            ax0.plot([X(f[0]),X(f[1])],[Y(ap[2])]*2,color=OR,lw=2.2,solid_capstyle="butt"); ax0.text(X(ap[d]),Y(ap[2])-8,f"{bm}   (apex {'xy'[d]} {ap[d]:.2f})",fontsize=6,ha="center",va="center",color=OR)
            for l in lg:
                a,b=l["p"][0],l["p"][1]; ax0.plot([X(a[d]),X(b[d])],[Y(a[2]),Y(b[2])],color=GN,lw=1.8); ang=math.degrees(math.atan2(-(Y(b[2])-Y(a[2])),X(b[d])-X(a[d]))); ang=(ang+90)%180-90
                ax0.text((X(a[d])+X(b[d]))/2,(Y(a[2])+Y(b[2]))/2,l["sect"],fontsize=5.8,fontweight="bold",color=GN,rotation=ang,ha="center",va="center",bbox=dict(boxstyle="square,pad=0.12",fc="white",ec="none"))
        for z in (0,3.95,7.95):
            if z<=zm+0.01: ax0.text(X(hi)+14,Y(z),f"{z:+.2f}" if z else "0.00",fontsize=6,va="center",color=DK)
        ax0.plot([X(lo)-8,X(hi)+8],[Y(0)]*2,color=GR,lw=0.6)
    rows=[]
    for ap,lg in sorted(BR.items(),key=lambda q:(q[0][2],q[0][0],q[0][1])):
        for l in sorted(lg,key=lambda q:q["p"][0]): a,b=l["p"]; rows.append(["GF-2F" if b[2]<5 else "2F-RF",f"{a[0]:.2f}, {a[1]:.2f}, {a[2]:+.2f}",f"{b[0]:.2f}, {b[1]:.2f}, {b[2]:+.2f}",l["sect"],f"{math.dist(a,b):.2f}"])
    ax0.text(865,104,"Brace legs",fontsize=8,fontweight="bold",color=DK,va="center"); table(ax0,865,114,["Storey","Foot X, Y, Z (m)","Apex X, Y, Z (m)","Section","L (m)"],[34,82,82,66,30],rows,colors=[[DK,DK,DK,GN,DK]]*len(rows),rh=10.8)
    pdf.savefig(fig); plt.close(fig)
if BR: braces(pdf,4)
# ---------------------------------------------------------------- beam schedule: the spans that change
chg=sorted([b for b in beams if b["changed"]],key=lambda b:(b["isnew"],b["level"]!="2F",b["order"])); PER=58; cw=[24,36,84,84,30,50,54]
for si in range(NSCHED):
    part0=chg[si*3*PER:(si+1)*3*PER]
    fig,ax=page(pdf,f"BEAM SCHEDULE: THE {sum(1 for b in chg if not b['isnew'])} SPANS THAT CHANGE"+(f" AND THE {sum(1 for b in chg if b['isnew'])} NOT IN THE REV-J3 LIST" if any(b["isnew"] for b in chg) else "")+(f" ({si+1} of {NSCHED})" if NSCHED>1 else ""),[f"Lines and ends by grid, or by coordinate (m) where off the grids; the column at an end in brackets. XB1 = x 1.70; XD2 = x 9.95; XD3 = x 9.85; Y5A = y 17.50; YS2 = y 14.45; 7 = y 12.43. A REV-J3 span that now has two shapes is listed in its pieces. Every other span keeps its REV-J3 shape (sheets 2 and 3)."],4+NBS+si)
    for i in range(3):
        part=part0[i*PER:(i+1)*PER]
        if not part: continue
        rr=[[b["level"],b["line"],b["frm"],b["to"],f"{b['span']:.2f}",b["old"] or b["oldtxt"],b["new"]] for b in part]
        cl=[[DK,DK,DK,DK,DK,DK,(GN if b["isnew"] else OR)] for b in part]
        table(ax,21+i*(sum(cw)+18),100,["Level","Line","From","To","Span","REV-J3",REV],cw,rr,colors=cl,fs=5.8,rh=11.6)
    pdf.savefig(fig); plt.close(fig)
d=pdf.infodict(); d["Title"]=f"JB Dumaguete (Sibulan) {REV} - BIM reference: steel section changes ({DATE})"; d["Author"]="APEC"; d["Subject"]="Section changes from REV-J3. NOT FOR CONSTRUCTION."
pdf.close()
json.dump(dict(cols=cols,beams=beams,log=log),open(out.replace(".pdf",".json"),"w"))
print("written",out,"|",len(cols),"column storeys,",len(beams),"beam rows | log:",len(log))
for l in log: print("  LOG",l)
