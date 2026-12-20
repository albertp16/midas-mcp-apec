# APEC_STANDARD.md — supervised engineering defaults

> **SUPERVISED FILE.** These are APEC house defaults for MIDAS structural models.
> Apply or change a value here **only when the prompt explicitly instructs it**.
> Do not auto-apply, auto-tune, or "improve" these from inference. When a project
> needs a different value, the engineer states it in the prompt; record the deviation
> in that project's notes, not here.

## 1. Materials (steel) — `/db/MATL`, user-defined (P_TYPE 2)

DB-lookup materials set modulus but leave **unit weight = 0** (fails verify S2 and gives
zero self-weight). Always define user-defined with explicit density.

| id | Name | Fy (MPa) | E (kN/m²) | Poisson | Weight density (kN/m³) | Use |
|---|---|---|---|---|---|---|
| 1 | A992 | 345 | 199 948 000 | 0.30 | 76.98 | rolled W-shapes |
| 2 | A36 | 248 | 199 948 000 | 0.30 | 76.98 | built-up plate sections |
| 3 | A500-Gr.B | 317 | 199 948 000 | 0.30 | 76.98 | HSS / SHS tubes |

Fy is design metadata (not a `/db/MATL` field). Steel grades follow the drawing's
Structural Steel Notes: angles/channels/plates A36; HSS A500 Gr.B; pipe A53 Gr.B;
rolled W-shapes default **A992** unless the drawing states otherwise.

## 2. Sections — `/db/SECT`, user-dimensioned

DB rolled-shape lookup (`DATATYPE 1`) does **not** work on this API ("Not Found Key").
Define every section by dimensions: W-shapes and built-ups as `SHAPE "H"`, tubes as
`SHAPE "B"` (see `docs/mapi/SECTION.md`). AISC W-shape dimensions (mm, `[d, bf, tw, tf]`):

| Section | d | bf | tw | tf |
|---|---|---|---|---|
| W21X55 | 528.3 | 209.0 | 9.53 | 13.21 |
| W14X43 | 347.0 | 203.2 | 7.75 | 13.46 |
| W12X30 | 313.4 | 165.6 | 6.60 | 11.20 |
| W6X20  | 157.5 | 152.9 | 6.60 | 9.27 |
| W8X40  | 209.6 | 205.2 | 9.14 | 14.22 |
| W18X71 | 469.1 | 193.8 | 12.60 | 20.60 |
| W21X93 | 549.1 | 213.9 | 14.70 | 23.60 |

Built-ups from the schedule designation `BU<d>x<bf>x<tw>x<tf>`:
BU675x200 = 675·200·12·28; BU650x250 = 650·250·12·32. **BU635X250 web/flange not on the
permit column schedule — assumed 12/32; confirm with engineer.**

## 3. Supports — `/db/CONS`

Steel column bases on isolated footings with base plates + anchor bolts: model **fixed**
(`CONSTRAINT "1111110"`) by default for SMRF. Pinned (`"1110000"`) only if the connection
detail is a true pin and the prompt says so.

## 4. Gravity loads (assumed — confirm per project)

Metal-deck composite floors. How the loads go on (instructed 2026-12-04):

- **Slab areas get MIDAS floor loads, one-way** — metal deck spans one way. Floor load types in
  `/db/FBLD`, one panel per closed bay in `/db/FBLA` with `FLOOR_DIST_TYPE 1`, the panel's first
  edge along the deck span (see `docs/mapi/FLOORLOAD.md`). Take the span direction from the
  framing plan's span symbols; the load must land on the joists, not on the girders parallel to
  the span.
- **Floor loads are for slabs only.** An area with no slab (canopy, metal roofing on purlins) is
  not a floor: apply its load as member line loads (`/db/BMLD`) following the purlin span.
- Never apply the same area load both ways (floor load + line load = double count).
- Superseded: smearing the floor pressure over every floor beam as a uniform line load
  (`w = pressure × plan_area / Σ(floor-beam length)`).

| Level | Dead/SDL incl. slab (kPa) | Live (kPa) |
|---|---|---|
| 2F (occupied / kitchen-dining) | 5.1 (slab 3.6 + SDL 1.5) | 4.8 (restaurant, public assembly) |
| Roof | 3.4 (slab 2.4 + roofing/MEP 1.0) | 1.0 (roof live `LR`) |

`LR` must be load-case **TYPE "LR"**, not "L", or the checker lumps it with live load.
Restaurant = public assembly ⇒ seismic live-load factor **f1 = 1.0**.

## 5. Mass source — `/db/STYP` + `/db/LTOM`

Seismic mass = self-weight + superimposed dead. Self-weight → mass via `STYP.bSELFWEIGHT = true`;
superimposed dead → mass via `LTOM` with `vLC: [{DL,1.0},{SDL,1.0}]`, `DIR "XY"`, gravity 9.806.
Live load is **not** in seismic mass for assembly occupancy (add 0.25·storage LL only where
applicable).

## 6. Design loads (from drawings — CN-01)

- Codes: NSCP 2015, ACI 318M-14, AISC 14th, AWS D1.1.
- Wind: V = 270 kph (ultimate), Occupancy IV, Exposure D, Kzt 1.0, Kd 0.85, enclosed, rigid,
  G 0.85, GCpi ±0.18.
- Seismic: Occupancy IV, I 1.0, Source Type A, Soil SD, Z 0.4 (Zone 4), 1.7 km to source,
  Na 1.50, Nv 2.00, Ca 0.66, Cv 1.28, **SMRF, R 8.0, Ω 2.8**, ELF/LDP.
- Concrete f'c 20.68 MPa (3000 psi); slab-on-grade 17.24 MPa.

## 7. NSCP 2015 strength combinations (LRFD §203.3.1), D = DL + SDL

Full design envelope:
`1.4D` · `1.2D+1.6L+0.5Lr` · `1.2D+1.6Lr+(1.0L or 0.5W)` · `1.2D+1.0W+1.0L+0.5Lr` ·
`1.2D+1.0E+1.0L` · `0.9D+1.0W` · `0.9D+1.0E` (with ±Ex, ±Ey, ±Wx, ±Wy).

The `apec-mcp-verify` checker validates only the **D/L/E** subset (`1.4D`, `1.2D+1.6L`,
`1.2D±E+1.0L`, `0.9D±E`). Keep both: the D/L/E set for the verify gate, and the Lr/W
combos for the full design (the checker marks Lr/W combos *unverifiable*, not wrong).
Combination **names are capped at 20 characters** by MIDAS.

## 8. Modeling conventions

- Units kN, m. Geometry snapped to 1 mm (duplicate-node tolerance).
- Columns plumb; full-height columns split at every framing level they pass through.
- **Column orientation follows the drawings' column symbols** (ground floor plan for columns below
  2F, framing plan for columns above — they may differ). MIDAS vertical member: `ANGLE 0` = web
  along global X, `ANGLE 90` = web along global Y (verified). Never leave all columns at 0.
- The latest-dated drawing set governs member sizes and positions; a 3D/DXF export older than the
  permit is geometry help only.
- Built-up I-sections used as columns are valid; the checker's S1 flags them as "beam"
  sections — document as an intentional exception, do not rename to fake a W-shape.
- Eigenvalue: 12 modes default (`/db/EIGV`), increase until modal mass ≥ 90% each
  direction — requires rigid floor diaphragms (`/db/STOR`).

## 9. Design member assignment — `/db/MEMB` (instructed 2026-12-04)

Elements are split at every joint, so steel design needs each physical member grouped into one
design member. A design member ends:

- **after a column** — a beam member never runs through a column; and
- **at the middle of a supporting beam** — where the member lands on a beam that passes through
  the joint and is at least as deep.

A beam that only frames into the member is a brace point; the member stays continuous through
it. Columns run story to story. Do not use the MIDAS *Automatic* assignment as-is — it chains
collinear elements through columns and girders. See `docs/mapi/MEMBER.md`.
