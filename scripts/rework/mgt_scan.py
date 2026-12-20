import sys, re, collections
for path in sys.argv[1:]:
    t=open(path,encoding="utf-8",errors="replace").read(); L=t.splitlines()
    print("=====",path.split("/")[-1],len(L),"lines")
    blocks=collections.OrderedDict(); cur=None
    for ln in L:
        if ln.startswith("*"):
            cur=ln.split(";")[0].strip(); blocks.setdefault(cur,[])
        elif cur and ln.strip() and not ln.lstrip().startswith(";"): blocks[cur].append(ln)
    print("blocks:",", ".join(f"{k}({len(v)})" for k,v in blocks.items()))
    for k in ("*UNIT","*STLDCASE","*STORY","*SPFUNC","*SPLDCASE","*EIGEN-CTRL","*STRUCTYPE","*DGN-CODE","*DGN-SECT"):
        if k in blocks: print(k,":"); [print("   ",x[:170]) for x in blocks[k][:16]]
    sec={}
    for x in blocks.get("*SECTION",[]):
        p=[q.strip() for q in x.split(",")]
        if p and p[0].isdigit() and len(p)>2: sec[int(p[0])]=p[2]
    use=collections.Counter(); zs=collections.Counter(); N={}
    for x in blocks.get("*NODE",[]):
        p=[q.strip() for q in x.split(",")]
        try: N[int(p[0])]=tuple(float(v) for v in p[1:4]); zs[round(float(p[3]),3)]+=1
        except Exception: pass
    kinds=collections.Counter()
    for x in blocks.get("*ELEMENT",[]):
        p=[q.strip() for q in x.split(",")]
        try:
            s=int(p[3]); a,b=N[int(p[4])],N[int(p[5])]; vert=abs(a[2]-b[2])>0.5*max(abs(a[0]-b[0])+abs(a[1]-b[1]),1e-9)
            use[(sec.get(s,s),"COL" if vert else "BEAM")]+=1; kinds[p[1]]+=1
        except Exception: pass
    print("nodes",len(N),"elements",sum(use.values()),dict(kinds))
    print("levels (z: nodes):",sorted(zs.items())[:14])
    print("sections in use:"); [print(f"   {k[0]:22s} {k[1]:4s} {v}") for k,v in sorted(use.items(),key=lambda kv:(kv[0][1],str(kv[0][0])))]
