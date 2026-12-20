"""columns under the unbalanced force cases: 1.486D + L + UB, H1 about the strong axis.  py rework/col_ub.py <tag> <UB case> <x> <y>"""
import sys,json
sys.path.insert(0,"rework"); from midas import api
from screen import caps,h1
tag,lc=sys.argv[1:3]; pts=[(float(sys.argv[i]),float(sys.argv[i+1])) for i in range(3,len(sys.argv),2)]
I=json.load(open(f"rework/{tag}_forces.json"))["info"]; K=[int(k) for k,v in I.items() if v["col"] and any(abs(v["xy"][0]-x)<.02 and abs(v["xy"][1]-y)<.02 for x,y in pts)]
C=["DL","SDL","WALL","LL","LLS",lc]
a={"TABLE_NAME":"T","TABLE_TYPE":"BEAMFORCE","UNIT":{"FORCE":"kN","DIST":"m"},"STYLES":{"FORMAT":"Fixed","PLACE":3},"COMPONENTS":["Elem","Load","Part","Axial","Moment-y","Moment-z"],"NODE_ELEMS":{"KEYS":K},"LOAD_CASE_NAMES":[c+"(ST)" for c in C],"PARTS":["PartI","PartJ"]}
t=api("POST","/post/TABLE",{"Argument":a})[1]["T"]; H=t["HEAD"]; X=[H.index(c) for c in("Elem","Load","Part","Axial","Moment-y","Moment-z")]; P={}
for r in t["DATA"]: P.setdefault((r[X[0]],r[X[2]]),{})[r[X[1]].split("(")[0]]=[float(r[j]) for j in X[3:]]
for (k,p),v in P.items():
    f=[1.486*(v["DL"][j]+v["SDL"][j]+v["WALL"][j])+v["LL"][j]+v["LLS"][j]+v[lc][j] for j in range(3)]; i=I[k]; c=caps(i["name"].upper().replace("_COL",""),i["Lb"]*1000,i["Lm"]*1000)
    print("  ",k,i["name"],i["xy"][:2],i["z"],p,"N %.0f My %.0f Mz %.0f -> H1 %.2f"%(*f,h1(*f,c)))
