"""MIDAS view captures for the calculation report (POST /view/CAPTURE): the load maps of Chapter 4 as
pictures of the Midas Gen NX model itself. Writes captures/<name>.png, cropped to the drawn content.
  floor-2f     second-floor floor loads: panel id, floor load type and one-way span arrows
  roof-sdl/-lr roof line loads (kN/m), cases SDL and LR
  line-2f-sdl  second-floor line and point loads, case SDL: parapets, stairs
  line-2f-ll   second-floor line and point loads, case LL: stairs
  model-iso    the whole model, hidden-line view
Notes (learned): ZOOM_LEVEL and BGCOLOR_* go at the top level of "Argument" (inside DISPLAY they are
ignored); zoom is exponential, +10 = x1.22 (145 fills the frame for a plan); label text is a fixed
pixel size, so pick WIDTH for the printed width (about 125 px per cm). A capture changes the view of the
open MIDAS window: restore() puts back the whole model in an isometric view.
Usage: py capture_views.py [name ...]"""
import json, os, sys
from midas import api
from PIL import Image, ImageChops
M=json.load(open("model_v5.json")); N={i+1:n for i,n in enumerate(M["nodes"])}; E={k:m for k,m in enumerate(M["members"],1)}
OUT=os.path.join(os.path.dirname(os.path.abspath(__file__)),"captures"); os.makedirs(OUT,exist_ok=True)
def level(z):
    return {"ACTIVE_MODE":"Active","N_LIST":[i for i,p in N.items() if abs(p[2]-z)<1],
            "E_LIST":[k for k,m in E.items() if abs(N[m["na"]][2]-z)<1 and abs(N[m["nb"]][2]-z)<1]}
ALL={"ACTIVE_MODE":"Active","N_LIST":list(N),"E_LIST":list(E)}
TOP={"HORIZONTAL":0,"VERTICAL":90}; ISO={"HORIZONTAL":30,"VERTICAL":25}; WHITE={"R":255,"G":255,"B":255}
def load(case,values=True,**on):
    d={"CASE_SELECTION":{"TYPE":"ST","NAME":case}} if case else {}
    if values: d["LOAD_VALUE"]={"FORMAT":"Fixed","PLACE":2}
    return {"LOAD":dict(d,**on)}
#            active        angle display                                              W     H    zoom hidden
VIEWS={
 # no case filter: with case SDL selected MIDAS hides the S2-STOR panels (display only; the loads are applied)
 "floor-2f":    (level(3450),TOP,load(None,values=False,FLOOR_LOAD_NAME=True),         2400,3000,145,False),
 "roof-sdl":    (level(5450),TOP,load("SDL",BEAM_LOAD=True),                           1300,1500,140,False),
 "roof-lr":     (level(5450),TOP,load("LR",BEAM_LOAD=True),                            1300,1500,140,False),
 "line-2f-sdl": (level(3450),TOP,load("SDL",BEAM_LOAD=True,NODAL_LOAD=True),           1500,1900,140,False),
 "line-2f-ll":  (level(3450),TOP,load("LL",BEAM_LOAD=True,NODAL_LOAD=True),            1300,1650,140,False),
 "model-iso":   (ALL,ISO,{},                                                           2400,1700,125,True),
}
def capture(name):
    act,ang,disp,w,h,zoom,hidden=VIEWS[name]; path=os.path.join(OUT,name+".png")
    if os.path.exists(path): os.remove(path)
    arg={"SET_MODE":"pre","SET_HIDDEN":hidden,"EXPORT_PATH":path,"WIDTH":w,"HEIGHT":h,"ACTIVE":act,"ANGLE":ang,
         "DISPLAY":disp,"ZOOM_LEVEL":zoom,"BGCOLOR_TOP":WHITE,"BGCOLOR_BOTTOM":WHITE}
    s,d=api("POST","/view/CAPTURE",{"Argument":arg},timeout=300)
    if not os.path.exists(path): print(name,"FAILED",s,str(d)[:200]); return
    im=Image.open(path).convert("RGB")
    bb=ImageChops.difference(im,Image.new("RGB",im.size,(255,255,255))).convert("L").point(lambda v:255 if v>12 else 0).getbbox()
    edge=[k for k,(a,b) in {"left":(bb[0],0),"top":(bb[1],0),"right":(im.size[0],bb[2]),"bottom":(im.size[1],bb[3])}.items() if a==b]
    c=im.crop((max(0,bb[0]-25),max(0,bb[1]-25),min(im.size[0],bb[2]+25),min(im.size[1],bb[3]+25))); c.save(path)
    print(f"{name:12s} {im.size} -> content {c.size}"+(f"  TOUCHES {edge}: lower the zoom" if edge else ""))
def restore():
    """whole model, isometric, and back to POST mode: a "pre" capture leaves MIDAS in pre-processing mode,
    where /post/TABLE answers "error creating utbl" although the results are still there."""
    p=os.path.join(OUT,"_restore.png")
    api("POST","/view/CAPTURE",{"Argument":{"SET_MODE":"post","SET_HIDDEN":True,"EXPORT_PATH":p,"WIDTH":800,"HEIGHT":600,
        "ACTIVE":ALL,"ANGLE":ISO,"DISPLAY":{"LOAD":{}},"ZOOM_LEVEL":100}},timeout=300)
    if os.path.exists(p): os.remove(p)
if __name__=="__main__":
    for name in (sys.argv[1:] or VIEWS): capture(name)
    restore()
