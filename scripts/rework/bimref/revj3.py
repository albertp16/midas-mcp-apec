"""REV-J3 as issued (BIM reference of 2026-12-05): the beam spans of its sheets 2-3 turned into segments in the model's metres.
Reads revj3_beamrows_raw.json (cells by x) -> revj3_beams.json. Grids from the bubbles and the scale bar of its sheet 4."""
import json, re, math, collections
GX={"A":0.10,"B":2.15,"R":3.10,"C":6.10,"S":7.70,"D":9.10,"E":12.55,"F":14.50,"G":16.00,"XB1":1.70,"XD2":9.95,"XD3":9.85}
GY={"13":0.10,"11":4.30,"10":4.88,"9":6.65,"8":8.40,"7":12.431,"6":16.10,"5":17.85,"4":18.45,"3":21.15,"2":22.55,"1":25.80,"Y5A":17.50,"YS2":14.45}
EDGE=[30,73,146,220,256,339,389,425,473,2000]; NAME=["level","line","frm","to","span","r2c","j3","frame","revj","revj2"]
def cells(row,x0):
    c=collections.defaultdict(list)
    for x,w in row:
        for i,e in enumerate(EDGE):
            if x-x0<e-3: c[NAME[i]].append(w); break
    return {k:" ".join(v) for k,v in c.items()}
def pos(tok,axis):
    """axis 'x' or 'y': coordinate named by a From / To cell"""
    t=re.sub(r"\([CP]\d\d\)","",tok).strip()
    m=re.match(r"([xy])\s+([\d.]+)",t)
    if m: return float(m.group(2))
    G=GX if axis=="x" else GY
    if t in G: return G[t]
    raise KeyError(f"{tok!r} on {axis}")
if __name__=="__main__":
    out=[]; bad=[]
    for page,ti,row in json.load(open("revj3_beamrows_raw.json")):
        c=cells(row,25 if ti==0 else 611); ln=c["line"]
        try:
            if ln=="ridge":
                p=re.findall(r"\(([\d.]+),\s*([\d.]+)\)",c["frm"]+" "+c["to"]); a=tuple(map(float,p[0])); b=tuple(map(float,p[1]))
            else:
                m=re.match(r"([xy])\s+([\d.]+)",ln)
                if m: ax,v=m.group(1),float(m.group(2))
                elif ln in GX: ax,v="x",GX[ln]
                elif ln in GY: ax,v="y",GY[ln]
                else: raise KeyError(ln)
                if ax=="x": a=(v,pos(c["frm"],"y")); b=(v,pos(c["to"],"y"))      # the line is x = v: the span runs along Y
                else: a=(pos(c["frm"],"x"),v); b=(pos(c["to"],"x"),v)
            L=math.dist(a,b); sp=float(c["span"])
            out.append(dict(level=c["level"],line=ln,frm=c["frm"],to=c["to"],a=a,b=b,span=sp,j3=c["j3"].split()[0],r2c=c["r2c"],frame=c["frame"],note=" ".join(c["j3"].split()[1:])))
            if abs(L-sp)>0.06: bad.append((c["level"],ln,c["frm"],c["to"],sp,round(L,2)))
        except Exception as e: bad.append(("ERR",str(e),c))
    print(len(out),"spans;",collections.Counter(o["j3"] for o in out)); print("span mismatch or unparsed:",len(bad))
    for b in bad: print("  ",b)
    json.dump(out,open("revj3_beams.json","w"))
