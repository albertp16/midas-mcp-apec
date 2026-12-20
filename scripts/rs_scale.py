"""Scale the design response-spectrum cases RSX / RSY to the static base shear (NSCP 2015
Sec. 208.5.3.5.4; report: "scaled to the static base shear ... substituted for the static cases").
Run AFTER an analysis with RSX/RSY at any scale; writes the new SCALE and prints the story masses.
Then re-run POST /doc/ANAL.   Usage: py rs_scale.py"""
import json
from midas import api
M=json.load(open("model_v5.json")); bases=M["bases"]; S=json.load(open("seismic_summary.json")); V=S["V"]
def T(tt,comps,lcs,keys=bases):
    arg={"TABLE_NAME":"T","TABLE_TYPE":tt,"UNIT":{"FORCE":"kN","DIST":"m"},"STYLES":{"FORMAT":"Fixed","PLACE":3},"COMPONENTS":comps,"LOAD_CASE_NAMES":lcs}
    if keys is not None: arg["NODE_ELEMS"]={"KEYS":keys}
    t=api("POST","/post/TABLE",{"Argument":arg},timeout=300)[1]; t=t.get("T",{}) if isinstance(t,dict) else {}
    return t.get("HEAD",[]),t.get("DATA",[])
def shear(lc,comp):
    H,rows=T("REACTIONG",["Node","Load","FX","FY","FZ"],[lc+"(RS)"]); return abs(sum(float(r[H.index(comp)]) for r in rows))
H,rows=T("STORY_MASS",[],["DL(ST)"],keys=None)
print("MIDAS story mass:",H); mtot=0
for r in rows:
    print("  ",r)
    if r[H.index("Story")]: mtot+=float(r[H.index("X-DIR")])
print(f"  story masses x g = {mtot*9.806:.1f} kN: MIDAS counts only the nodes on story levels; the canopy (2.70 m) is not a story."
      f" seismic_loads.py W = {S['W']:.1f} kN includes it, in the second-floor story force")
sp=api("GET","/db/SPLC")[1]["SPLC"]; out={}
for k,v in sp.items():
    if v["NAME"] in ("RSX","RSY"):
        vr=shear(v["NAME"],"FX" if v["NAME"]=="RSX" else "FY"); new=v["SCALE"]*V/vr
        print(f"{v['NAME']}: base shear {vr:.1f} kN at scale {v['SCALE']:.4f}; static V {V:.1f} kN -> scale {new:.4f} ({V/vr:.3f} x)")
        if abs(V/vr-1)>0.002: v["SCALE"]=round(new,5); out[k]=v     # a PUT clears the analysis results: only when needed
    else:
        print(f"{v['NAME']}: elastic base shear {shear(v['NAME'],'FX' if 'X' in v['NAME'] else 'FY'):.0f} kN (scale {v['SCALE']})")
if out:
    s,d=api("PUT","/db/SPLC",{"Assign":out}); print("PUT SPLC",s,str(d)[:120] if isinstance(d,dict) and "error" in d else "ok",
          [(v["NAME"],v["SCALE"]) for v in api("GET","/db/SPLC")[1]["SPLC"].values()],"-> RE-RUN THE ANALYSIS")
else: print("scales already match the static base shear: nothing written, results kept")
