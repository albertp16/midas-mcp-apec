# Digitizing framing from a permit PDF (vector tags + raster beams)

How the JB Dumaguete model was rebuilt from the **latest permit set** instead of an older DXF.
Scripts: `scripts/permit/`. Use this when the drawings are the authority and the 3D/DXF is stale.

## 0. Why not the DXF
The 3D columniation DXF (Nov 26) predated the permit (Dec 3): column sizes differed
(PC-3 W21X93, PC-5 W24X103, PC-6 W21X101, PC-7 W21X122 vs W21X55 in the DXF), ST-04 beam sizes were
absent (W18X40, W8X58, BU650x250, W24X62), member positions drifted 100–200 mm, and 4 columns the
DXF ran from the ground are **planted** on ST-04. Always check the drawing revision dates first.

## 1. Know what in the PDF is vector vs raster (`pdf_probe` pattern, PyMuPDF)
- `page.get_text("words"/"dict")` → **size tags are vector text** with exact positions and a
  direction vector (`dir`): horizontal → E–W beam, vertical → N–S beam, diagonal → column callout.
- `page.get_image_info()` → the sheet was a **9×6 tiling of 240×240 pt raster images** (1000 px
  each = 300 dpi). Beams (green bands), column I-symbols, hatching are **raster**. Some tags are
  raster too (ST-02 had only 16 vector `PC-n` tags for 25 columns).
- Render at the native 300 dpi (`get_pixmap(clip, dpi=300)`); 1 px = 7.2 mm at 1:85, 8.5 mm at 1:100.

## 2. Calibrate pt → mm from grid bubbles
Grid bubble letters/numbers are vector words. Fit x_mm and y_mm linearly against the dimensioned
grid (`cal.json`, `cal03.json`). Drop bubbles drawn with elbow leaders (ST-03: C, D, grid 4) — they
are displaced. Check the slope equals the sheet scale (1:85 → 29.99 mm/pt; 1:100 → 35.28 mm/pt).

## 3. Beams from the raster (`bands2.py`, `graph_build.py`)
- Colour mask: beams RGB ≈ (0, 96–120, 0) green; canopy HSS (240, 120, 0) orange.
- Each band has a thin dark centre stroke splitting it into two halves → **dilate across the band**
  (k≈7 px) before taking centrelines, else every beam comes out as a pair ~100 mm apart.
- Row/column run-tracking → band centrelines; cluster parallel lines (≤130 mm), merge collinear
  pieces across gaps ≤750 mm (column symbols and labels interrupt the green).
- Snap ends to perpendicular lines (380 mm, then a second 520 mm pass); split at all T/X joints.
- **Beams hidden under wall hatching are not green** (perimeter under PW-1/PW-2 parapets, the RC
  canopy W10X30). Add them explicitly (`st04_extras.json`) and take their size from the nearby tag;
  tag each as inferred.
- Attach tags: nearest parallel bay within 900 mm whose span covers the tag; then propagate along
  the same line to untagged bays (continuous Revit beams carry one tag). Cross-check odd ones
  against dimension strings (e.g. the 7154 RC-wall dim put W24X62 from E, not G).

## 4. Columns: size + web orientation (`col_detect.py`, `col_detect04.py`)
- Compose the raster tiles **without vector text**, threshold black, open (remove thin lines),
  connected components.
- Reject CHB stiffener columns (solid bars, depth 450–500 incl. stroke) — real I-symbols have
  flange ≥ 265 mm and depth < 440 or > 590 (incl. ~70 mm stroke).
- **Web direction = long axis of the symbol** (`|—|` = web E–W, `I` = web N–S).
- Symbol size identifies the family (W14 / W21 / W21-wide / W24 / BU635) — use it to catch tag
  mis-pairing; read raster tags visually where vector tags are missing.
- Read ST-04 symbols for columns above the 2F separately — orientation can change (E5: W21X93 web X
  below, PC W21X55 web Y above). Planted columns ("PC") start on 2F beams.
- MIDAS: web X → `ANGLE 0`, web Y → `ANGLE 90` (verified, see `mapi/ELEMENT.md`).

## 5. Assemble and connect (`assemble.py`, `intersect_members.py`, `merge_dangling.py`)
- Columns attach to the nearest 2F node (≤250 mm) else project onto the nearest beam (≤450 mm,
  splitting it) — several columns sit mid-span on a beam.
- Roof: transcribe from the roof framing reference on the same column lines.
- Canopy (ST-03): green = W10X30 face beams (snap to column lines), orange = HSS frames (A/B tag →
  175x100x3 / 150x100x3), add corner diagonals, Y-supports (PIPE100x6 stem + 2 arms), split building
  columns at the canopy level where face beams frame in. Remove client-deleted members by location.
- Final pass: merge any dangling end into the nearest node/member at the same level (≤400 mm).
  **This pass moves one end only, so it turns an offset into a slanted member** — it must find
  nothing to do. Fix offsets upstream in `canopy_build.py` by moving whole lines:
  - HSS line within 70 mm of a building column line → on that line (calibration scatter).
  - A dangling HSS end beside a column (≤150 mm along, ≤300 mm off): the drawing shows the edge on
    the column **flange tip** — move the whole line to the column centreline (west Y-canopy top
    edges were 214/262 mm off and came out slanted).
  - Two W10X30 ends meeting within 450 mm → join as an L-corner (don't snap onto the HSS inside it).
  - An HSS end ≤200 mm short of a column on its own line → run on to the column.
  - Collinear W10X30 face-beam runs with a gap ≤750 mm (column symbol hides the band) → merge;
    run this again after the extension pass. An open gap leaves the bay without a closed panel.
- Acceptance: **zero open ends above base** except intentional cantilevers; **no non-orthogonal
  level beam** other than the drawn diagonals (3 roof W12X30, 2 canopy corner HSS); no duplicate
  node pairs; merge pass reports no moves.
