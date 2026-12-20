"""try a column rule on the open model: py rework/coltry.py <tag> <shape for depth along X> <shape for depth along Y> [elem=shape ...]"""
import sys,json,subprocess,os
from midas import api
tag,sx,sy=sys.argv[1:4]; E=api("GET","/db/ELEM")[1]["ELEM"]; S=api("GET","/db/SECT")[1]["SECT"]; A={}
for k,e in E.items():
    n=S[str(e["SECT"])]["SECT_NAME"]
    if n.endswith("_col"): A[k]=(sx if abs(e.get("ANGLE",0))<1 else sy)+":col"
for a in sys.argv[4:]: k,v=a.split("="); A[k]=v
json.dump(A,open(f"rework/{tag}_cols.json","w")); subprocess.run([sys.executable,"rework/apply_shapes.py",f"rework/{tag}_cols.json","--keep-unused"],env=dict(os.environ,PYTHONPATH=os.getcwd()),stdout=subprocess.DEVNULL)
