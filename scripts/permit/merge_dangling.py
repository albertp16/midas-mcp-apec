"""Merge dangling member ends (degree-1 nodes above base) into the nearest node or member at the
same level within TOL. Usage: py merge_dangling.py <in.json> <out.json>"""
import sys, json, math, collections
M=json.load(open(sys.argv[1])); nodes=[list(n) for n in M["nodes"]]; mem=M["members"]; TOL=400
reg={(round(n[0]),round(n[1]),round(n[2])):i+1 for i,n in enumerate(nodes)}
def nid(x,y,z):
    k=(round(x),round(y),round(z))
    if k not in reg: nodes.append([float(k[0]),float(k[1]),float(k[2])]); reg[k]=len(nodes)
    return reg[k]
for it in range(4):
    deg=collections.Counter()
    for m in mem: deg[m["na"]]+=1; deg[m["nb"]]+=1
    moved=0
    for i in [i for i in range(1,len(nodes)+1) if deg[i]==1 and nodes[i-1][2]>1]:
        x,y,z=nodes[i-1]
        own=[m for m in mem if i in (m["na"],m["nb"])][0]
        other=own["nb"] if own["na"]==i else own["na"]
        cand=[(math.hypot(nodes[j-1][0]-x,nodes[j-1][1]-y),j) for j in range(1,len(nodes)+1)
              if j not in (i,other) and abs(nodes[j-1][2]-z)<1 and deg[j]>=1]
        best=min(cand) if cand else None
        tgt=None
        if best and best[0]<=TOL: tgt=best[1]
        else:   # project onto nearest member at same level
            bs=None
            for m in mem:
                if m is own: continue
                a=nodes[m["na"]-1]; b=nodes[m["nb"]-1]
                if abs(a[2]-z)>1 or abs(b[2]-z)>1: continue
                dx,dy=b[0]-a[0],b[1]-a[1]; L2=dx*dx+dy*dy
                if L2==0: continue
                t=max(0,min(1,((x-a[0])*dx+(y-a[1])*dy)/L2)); qx,qy=a[0]+t*dx,a[1]+t*dy
                dd=math.hypot(qx-x,qy-y)
                if dd<=TOL and (bs is None or dd<bs[0]): bs=(dd,qx,qy)
            if bs: tgt=nid(bs[1],bs[2],z)
        if tgt:
            if own["na"]==i: own["na"]=tgt
            else: own["nb"]=tgt
            moved+=1
    if not moved: break
    print(f"pass {it+1}: moved {moved} dangling ends")
# drop now-unused nodes: rebuild compactly
used=sorted({m["na"] for m in mem}|{m["nb"] for m in mem}); newid={o:k+1 for k,o in enumerate(used)}
nodes2=[nodes[o-1] for o in used]
for m in mem: m["na"]=newid[m["na"]]; m["nb"]=newid[m["nb"]]
mem=[m for m in mem if m["na"]!=m["nb"]]
bases=[i+1 for i,n in enumerate(nodes2) if abs(n[2])<1]
json.dump({"nodes":nodes2,"members":mem,"bases":bases,"levels":M["levels"]},open(sys.argv[2],"w"))
print("nodes",len(nodes2),"members",len(mem),"bases",len(bases))
