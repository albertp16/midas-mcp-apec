import sys, fitz, collections, re
p=fitz.open(sys.argv[1]); print("pages",len(p))
for i,pg in enumerate(p):
    words=pg.get_text("words"); txt=pg.get_text()
    title=[l for l in txt.splitlines() if re.search(r"\bST-\d+|\bCN-\d+|FRAMING|FOUNDATION|SCHEDULE|GENERAL NOTES|ELEVATION|SECTION",l)][:4]
    ann=list(pg.annots() or [])
    print(f"--- page {i+1}: size {round(pg.rect.width)}x{round(pg.rect.height)} words {len(words)} images {len(pg.get_images())} annots {len(ann)} | {title}")
    kinds=collections.Counter(a.type[1] for a in ann); 
    if ann: print("   annot types:",dict(kinds))
    for a in ann:
        c=(a.info.get("content") or "").strip().replace("\r"," | ").replace("\n"," | ")
        if c: print(f"   [{a.type[1]}] by {a.info.get('title','')!r} at ({round(a.rect.x0)},{round(a.rect.y0)},{round(a.rect.x1)},{round(a.rect.y1)}): {c[:400]}")
    sizes=collections.Counter(w[4] for w in words if re.fullmatch(r"W\d+[xX]\d+|BU\d+[xX]\d+.*|HSS.*|PC-?\d+|SC-?\d+",w[4]))
    if sizes: print("   size tags:",dict(sizes.most_common(40)))
