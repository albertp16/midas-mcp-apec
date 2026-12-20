"""Close the open 2F edges per ST-04 (latest permit). clean_model3.json -> clean_model4_pre.json
Added members are tagged "src":"ST-04 inferred" so they can be traced/reviewed."""
import json
M=json.load(open("clean_model3.json"))
nodes=[list(n) for n in M["nodes"]]; mem=M["members"]
reg={(round(n[0]),round(n[1]),round(n[2])):i for i,n in enumerate(nodes,1)}
def nid(x,y,z):
    k=(round(x),round(y),round(z))
    if k not in reg:
        nodes.append([float(k[0]),float(k[1]),float(k[2])]); reg[k]=len(nodes)
        print(f"   + new node n{reg[k]} {k}")
    return reg[k]
Z=3450
adds=[
  # grid 12 front edge, F/G -> J : W24X62 per ST-04 bottom-edge labels
  ((10223,177),(12432,177),"W24X62"),
  ((12432,177),(14364,177),"W24X62"),
  ((14364,177),(15920,177),"W24X62"),
  # grid B between grid 2 and 3 : close the W6X20 gap
  ((2059,22124),(2059,21051),"W6X20"),
]
existing={(min(m["na"],m["nb"]),max(m["na"],m["nb"])) for m in mem}
for (x1,y1),(x2,y2),sect in adds:
    a=nid(x1,y1,Z); b=nid(x2,y2,Z)
    if (min(a,b),max(a,b)) in existing: print("   exists",a,b); continue
    mem.append({"sect":sect,"role":"BEAM","na":a,"nb":b,"src":"ST-04 inferred"})
    print(f"   + beam {sect} ({x1},{y1})->({x2},{y2})  n{a}-n{b}")
json.dump({"nodes":nodes,"members":mem,"bases":M["bases"],"levels":M["levels"]},open("clean_model4_pre.json","w"))
print("wrote clean_model4_pre.json")
