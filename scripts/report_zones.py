"""Zones of the calculation report (APEC-JB-Dumagette, Chapter 4) mapped on the MIDAS panels.
The report's data/loads/slab_labels.csv has one zone label per closed bay of the APEC tool's model, in
the same model metres as the MIDAS model (levels 3.95 / 7.95 there, 3.45 / 5.45 here - permit governs).
Each MIDAS panel takes the label of the report points inside it (majority), else of the nearest point.
Usage: py report_zones.py   (prints the zone areas against the report's Tables 4.x)"""
import csv, collections, math
from panels import faces_at, N
REPORT=r"C:\Users\alber\Desktop\JFC PROJECT\JB Dumagette\APEC-JB-Dumagette"
LEVEL={3450:"3.95",5450:"7.95"}
# zone -> (description, report area m2)
REPORT_AREA={"DINE":182.05,"BALC":86.65,"STOR":64.31,"UDECK":58.55,"OPEN":7.44,"ROOFY":203.62,"ROOFX":50.67}

def labels():
    rows=[l for l in open(REPORT+r"\data\loads\slab_labels.csv") if not l.startswith("#")]
    out=collections.defaultdict(list)
    for r in csv.DictReader(rows): out[r["level_m"]].append((float(r["x_m"])*1000,float(r["y_m"])*1000,r["label"]))
    return out
def inside(x,y,poly):
    c=False
    for i in range(len(poly)):
        (x1,y1),(x2,y2)=poly[i],poly[(i+1)%len(poly)]
        if (y1>y)!=(y2>y) and x<(x2-x1)*(y-y1)/(y2-y1)+x1: c=not c
    return c
def zones(z):
    """[(zone, area_m2, face_nodes, how)] for every panel at level z"""
    L=labels()[LEVEL[z]]; out=[]
    for a,f in faces_at(z):
        poly=[(N[k][0],N[k][1]) for k in f]
        hit=collections.Counter(lab for x,y,lab in L if inside(x,y,poly))
        if hit:
            zone=hit.most_common(1)[0][0]; how="inside" if len(hit)==1 else "mixed "+str(dict(hit))
        else:
            cx=sum(p[0] for p in poly)/len(poly); cy=sum(p[1] for p in poly)/len(poly)
            d,zone=min((math.hypot(x-cx,y-cy),lab) for x,y,lab in L); how=f"nearest {d:.0f} mm"
        out.append((zone,a,f,how))
    return out
if __name__=="__main__":
    for z in (3450,5450):
        Z=zones(z); tot=collections.defaultdict(float); cnt=collections.Counter()
        for zone,a,f,how in Z: tot[zone]+=a; cnt[zone]+=1
        print(f"z={z}: {len(Z)} panels, {sum(tot.values()):.1f} m2")
        for k in sorted(tot): print(f"   {k:6s} {cnt[k]:3d} panels {tot[k]:7.2f} m2   report {REPORT_AREA.get(k,0):7.2f}   diff {tot[k]-REPORT_AREA.get(k,0):+6.2f}")
        for zone,a,f,how in Z:
            if how!="inside":
                cx=sum(N[k][0] for k in f)/len(f); cy=sum(N[k][1] for k in f)/len(f)
                print(f"   check: {zone:6s} {a:6.2f} m2 at ({cx:.0f},{cy:.0f}) {how}")
