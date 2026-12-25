# CLAUDE.md — APEC MIDAS Gen NX model-building via MAPI

Guidance for building and verifying **MIDAS Gen NX** structural models through the
MIDAS Open API (MAPI) for APEC (Albert Pamonag Engineering Consultancy).

This repo configures one MCP server (`apec-mcp-verify`, read-only model verification)
and documents the MAPI write schemas that were reverse-engineered against the live
cloud model. Treat the per-entity files in `docs/mapi/` as the source of truth for
request bodies — each one records the exact **error → working** path so we never
re-derive a schema twice.

> **Read `APEC_STANDARD.md` before changing engineering defaults** (materials, loads,
> combinations, modeling conventions). Those are supervised values: apply or change
> them **only** when the prompt explicitly instructs it.

## 1. API basics

- **Base URL:** `https://moa-engineers.midasit.com:443/gen` (from `.mcp.json` → `MIDAS_BASE_URL`).
- **Auth:** header `MAPI-Key: <key>` (+ `Content-Type: application/json`) on every request.
  Key is in `.mcp.json` → `MIDAS_MAPI_KEY`. **Never print the key or commit it to code**
  (note: several scripts under `~/Desktop/codes/midas-gen-nx-api/scripts/*.py` hard-code a
  live key — rotate/move to env).
- **Write envelope:** every `/db/*` create/update is **`PUT`** with
  `{"Assign": {"<id>": { ...fields... }}}`. One call may assign many ids at once.
- **Read:** `GET /db/<COLL>` (whole collection) or `GET /db/<COLL>/<id>` (one). An **empty**
  collection returns `{"message": ""}`; a missing endpoint returns HTTP 404 `{"error":...}`.
- **Delete:** `DELETE /db/<COLL>/<id>` (one) or `DELETE /db/<COLL>` (whole collection). **Never send a body with `DELETE`:** a
  body listing two ids wiped the whole collection. There is no delete by list (see `docs/mapi/NODE.md`).
- **Silent rejects:** a malformed `PUT` often returns **HTTP 200** but does **not** store.
  Always read the PUT **response body** — MIDAS reports the real reason there
  (`{"error":{"message":"Wrong Field"}}`, `"Not Found Key"`, or a UI-style validation
  string such as the 20-char load-combination-name limit). Then `GET` back to confirm.
- **Units:** set once via `PUT /db/UNIT` → `{"FORCE":"KN","DIST":"M"}`. All geometry below
  is **metres**, sections are **metres**, loads **kN / kN·m**.

## 2. Standard build pipeline (DXF → MIDAS → verify)

1. **Extract geometry** from the Revit 3D DXF (members are `INSERT` blocks on layers
   `S-COLS`/`S-BEAM`; recover centerlines from each block's solid vertices — long-axis
   end-centroids). See `scripts/` (extractors).
2. **Clean/snap**: snap plan coords to grid clusters, snap Z to level planes, force
   columns plumb, merge/split stacked columns, round node coords to **1 mm** so co-located
   joints merge (MIDAS duplicate tolerance is 1 mm → check G2).
3. **Rescale heights** to the architectural/permit datum when the 3D model disagrees
   (confirm levels with the client — elevations/permit govern).
4. **Build** in this order: `UNIT → MATL → SECT → NODE → ELEM → CONS` (core), then
   `STLD → BODF → BMLD → STYP → LTOM → EIGV → LCOM-GEN` (loads/mass/modal/combos), then
   `FBLA` (slab floor loads) and `MEMB` (design members). Scripts, in order:
   `build_core.py → build_loads.py → floor_loads.py → seismic_loads.py → member_assign.py →
   build_combos3.py`. `build_loads.py` is a clean slate for everything that hangs on a load case
   (it deletes the cases and recreates them), so the four scripts after it always rerun.
   NODE/ELEM ids change on every rebuild, so `BMLD`, `FBLA`, `CNLD` and `MEMB` are always
   rewritten; `STOR` survives.
5. **Analyze:** `POST /doc/ANAL {}` (success body `{"message":"MIDAS GEN NX command complete"}`),
   `rs_scale.py` (response spectrum to the static base shear), analyze again, then
   `check_loads.py` (floor-load coverage, reactions = applied, one-way path, earthquake base
   shear) and read the `.XOUT` for `WARNING`. **Analyze last:** any `PUT` after it clears the results.
6. **Verify:** `apec-mcp-verify` → `pull_snapshot(source="midas")` then `run_checks(...)`.
   **Re-pull the snapshot after every model change** — it is cached.

## 3. Verify checks (apec-mcp-verify, 12 deterministic)

`G1` free node · `G2` duplicate node · `B1` support consistency · `B2` release pattern ·
`S1` section–member role · `S2` material property range · `M1` mass source completeness ·
`M2` total seismic weight (needs `expected_seismic_weight_kN`) · `L1` combination completeness ·
`L2` load factors · `D1` diaphragm per story · `D2` modal mass ≥ 90%.

The checker implements **only D, L, E** strength combos (NSCP 2015 §203.3.1); any combo
using `Lr` or `W` makes L1/L2 *unverifiable*. For a clean L1/L2 pass feed it the D/L/E set
and keep Lr/W combos as a separate design envelope (see `docs/mapi/LCOM-GEN.md`).

## 4. MAPI entity reference (`docs/mapi/`)

| Entity | Endpoint | Doc |
|---|---|---|
| Nodes | `/db/NODE` | [NODE.md](docs/mapi/NODE.md) |
| Elements | `/db/ELEM` | [ELEMENT.md](docs/mapi/ELEMENT.md) |
| Materials | `/db/MATL` | [MATERIAL.md](docs/mapi/MATERIAL.md) |
| Sections | `/db/SECT` | [SECTION.md](docs/mapi/SECTION.md) |
| Supports | `/db/CONS` | [SUPPORT.md](docs/mapi/SUPPORT.md) |
| Load cases | `/db/STLD` | [LOADCASE.md](docs/mapi/LOADCASE.md) |
| Self-weight | `/db/BODF` | [SELFWEIGHT.md](docs/mapi/SELFWEIGHT.md) |
| Beam loads | `/db/BMLD` | [BEAMLOAD.md](docs/mapi/BEAMLOAD.md) |
| Structure type | `/db/STYP` | [STRUCTURETYPE.md](docs/mapi/STRUCTURETYPE.md) |
| Mass source | `/db/LTOM` | [MASSSOURCE.md](docs/mapi/MASSSOURCE.md) |
| Eigenvalue | `/db/EIGV` | [EIGENVALUE.md](docs/mapi/EIGENVALUE.md) |
| Nodal loads | `/db/CNLD` | [NODALLOAD.md](docs/mapi/NODALLOAD.md) |
| Load combos | `/db/LCOM-GEN` | [LCOM-GEN.md](docs/mapi/LCOM-GEN.md) |
| Stories/diaphragm | `/db/STOR` | [STORY.md](docs/mapi/STORY.md) (create in UI, update by full PUT) |
| Floor loads | `/db/FBLD`, `/db/FBLA` | [FLOORLOAD.md](docs/mapi/FLOORLOAD.md) |
| Design members | `/db/MEMB` | [MEMBER.md](docs/mapi/MEMBER.md) |
| Response spectrum | `/db/SPFC`, `/db/SPLC` | [SPECTRUM.md](docs/mapi/SPECTRUM.md) |
| Static seismic / wind | `/db/SEIS`, `/db/WIND` | [SEISMIC-WIND.md](docs/mapi/SEISMIC-WIND.md) **(not writable; story loads via CNLD)** |
| Steel / concrete design combos | `/db/LCOM-STEEL`, `/db/LCOM-CONC` | [LCOM-GEN.md](docs/mapi/LCOM-GEN.md) |
| Import a whole MGT | `/doc/IMPORTMXT` | [IMPORT.md](docs/mapi/IMPORT.md) (replaces the open model) |
| Construction stages | `/db/STAG`, `/db/STCT`, `/db/BNGR`, `/db/LDGR` | [STAGE.md](docs/mapi/STAGE.md) (stages, groups, `CS` cases, CS combination terms) |
| View capture | `/view/CAPTURE` | [VIEW.md](docs/mapi/VIEW.md) |
| Design module | `/post/STEELCODECHECK`, `/db/DSTL`, `/db/LENG`, `/db/KFAC`, `/db/DCON` | [DESIGN.md](docs/mapi/DESIGN.md) (MIDAS's steel code check runs by `POST` with `{"Argument": {}}`; one record per design member; no `LENG` record = element length as `Lb`) |
| Elastic links | `/db/ELNK` | [LINK.md](docs/mapi/LINK.md) (GEN / COMP / TENS, boundary group `BNGR_NAME`, `*ELASTICLINK` text rows, the force table) |
| Point springs (soil) | `/db/NSPR` | [SPRING.md](docs/mapi/SPRING.md) (kN/m per node, linear takes tension; soil pressure = modulus × settlement) |
| Section stiffness factors | `/db/SECF` | [SECTION.md](docs/mapi/SECTION.md) (a section added by `PUT` gets none; DB shapes go in `SECT_BEFORE.SECT_I`) |
| Analysis & results | `/doc/ANAL`, `/post/TABLE` | [ANALYSIS.md](docs/mapi/ANALYSIS.md) |
| Pushover: API limits and window steps | hinge types, `/db/PHGE`, `/db/POLC`, `/db/POGD`, run, curve | [PUSHOVER-API-VS-WINDOW.md](docs/mapi/PUSHOVER-API-VS-WINDOW.md) (**read before a pushover**: what the API cannot do, the window commands used instead, and the calls that close the program) |

## 5. Current project: JB Dumaguete Sibulan

Steel frame (grids A–J × 1–12): a 2-storey block whose roof is at 5.45 m, a single-storey part
roofed at the 3.45 m level, and a perimeter canopy. **Built from the permit set
`..._PERMIT_20261203.pdf` (governs)** — see `docs/PERMIT_EXTRACTION.md`:
- 2F framing: ST-04 (raster beams + vector tags) — 208 beams, 10 sizes.
- Columns: ST-02 sizes (PC-1…PC-7) and **web orientation from the column symbols**; above 2F from
  ST-04 (incl. 4 planted columns H6, H8, C10, H-south and the E5 size/orientation change).
- Roof: client roof-framing reference image (ST-05 viewport is blank) on the same column lines.
- Canopy: ST-03 at **z = 2.70 m (confirmed by client, 2026-12-04)**, W10X30 face beams + HSS150/175 frames +
  2 Y-supports (PIPE100x6); client-crossed W10X30 on grid 5 (F→J) removed.
- Client edits: SC-1 stair posts (4 × SHS100x100x5) removed.

Levels: GF 0, canopy 2.70, 2F 3.45, roof 5.45 m (roof level reconfirmed by the user, 2026-12-04). Model: 321 nodes, 509 members (61 cols,
448 beams), 21 sections, 3 materials, 27 fixed bases, 8 load cases, mass source, 30 modes,
10 D/L/E combos, 3 stories (1F, 2F + roof rigid diaphragms), 95 design members.
Geometry: `scripts/model_dumaguete.json`; image `docs/dumaguete_permit_model.png` (predates the
canopy straightening).

Loads — **on the basis of the calculation report** `JFC PROJECT/JB Dumagette/APEC-JB-Dumagette`
(Chapter 4; user, 2026-12-04: "update the loading based on the report"). The report's zone data
(`data/loads/slab_labels.csv`) is in the same model metres as this model:
- **Load cases** (report Table "Static Load Cases"): DL, SDL, LL, LLS, LR, WLX, WLY, EXPE, EXNE,
  EYPE, EYNE, plus WALL and WALLM (the report's wall data); response spectrum RSX, RSY (DBE) and
  RSX-MCE, RSY-MCE.
- **Second floor = slab → one-way floor loads by zone** (79 panels, deck along X): dining and
  balcony slab 2.77 (DL) + SDL 2.52 + LL 4.80; dry storage the same with **LLS 6.00**; utility deck
  slab 4.54 + SDL 1.75 + LL 6.00 kPa; the stair opening none. See `docs/mapi/FLOORLOAD.md`.
- **Roofs and canopy = no slab → line loads along the purlins:** roofs SDL 1.35 / LR 1.00 kPa
  (main roof onto the Y members, dry-storage roof onto the X members); canopy SDL 1.18 / LR 1.00.
  The roof is G.I. roofing on purlins: the 2.4 kPa "roof slab" first assumed here is gone.
- **Parapets** 3.78 kN/m on the report's runs (55.60 m, 210.2 kN). **Stairs:** 10.05 / 15.46 kN/m
  (SDL / LL) on the trimmer at the head of the stair opening, 6.9 / 22.2 kN at grid A / 6A.
  RC canopy strip 1.79 kN/m (permit ST-03, not in the report).
- **Walls** (user, 2026-12-04: "Yes, add walls", heights recomputed for the permit levels): the
  report's `loads_wall_lines.csv` (CHB 2.4 kPa, glazing 0.5 kPa, clear height = storey − 0.55 m, all
  assumed there) scaled by this model's storey heights: `WALL` second-floor walls 992.0 × 1.45/3.45
  = **416.9 kN** on the second-floor beams (in D); `WALLM` mass only, upper half of the ground-floor
  walls 486.9 × 2.90/3.40 = **415.3 kN** at 2F and of the second-floor walls 483.5 × 1.45/3.45 =
  **203.2 kN** at the roof (in no combination). **The 2.00 m upper storey (3.45 → 5.45) makes the
  second-floor walls only 1.45 m high** — roof level +5.45 confirmed by the user, 2026-12-04
  ("Yes, keep 5.45 m"); if it is ever revised, the walls scale with it.
- **Mass:** DL + SDL + 0.25 LLS + 0.5 WALL + WALLM. Seismic weight 4287.9 kN (2F 3620.7, roof 667.2).
- **Seismic** (Ca 0.572, Cv 1.024, I 1.0, R 8.0): T 0.304 s, V = 0.1787 W = 766.5 kN (2F 593.7, roof
  172.8), as story loads on the diaphragms with ± 5 % eccentricity (`/db/SEIS` is not writable);
  RSX/RSY scaled to 766.5 kN; MCE = 1.5 × DBE, elastic (8753 / 8597 kN).
- **Combinations** (user, 2026-12-04: "add load combination"): both tables of the report in
  `LCOM-STEEL`, 151 — strength 111 (203-1 to 203-7: Ev = 0.286D, 100 % + 30 %, and the wind ones)
  and allowable stress 40 flagged `SERVICE` (203-8 to 203-15: Ev = 0, one Eh case at a time). The
  checker's 30 stay in `LCOM-GEN`. D = DL + SDL + WALL. The wind terms are inert until WLX / WLY
  carry load. Rewriting combinations does not clear the analysis results.
- Totals (reactions = applied): DL 1739.9 (552.4 self-weight), SDL 1667.8, LL 1684.0, LLS 387.3,
  LR 370.1, WALL 416.9, WALLM 618.5 kN.
- **Still differs from the report's results** (W 5,025 kN, V 898 kN): shorter walls and columns at
  the permit levels, and no wind (WLX, WLY empty).
- The report's Chapter 4 pictures are captures of this model (`capture_views.py`, report PR 25).
- **Design members** end at columns and where a beam lands on the middle of a supporting beam
  (see `docs/mapi/MEMBER.md`); not the MIDAS automatic grouping.
- West Y-canopy top edges sit on the column centrelines (A4 18446, A9 6602) — the drawing shows
  them on the flange tip, 214/262 mm out; canopy depth there is modelled that much shorter.
Inferred (hidden under hatch, sized from nearby tags): PW-2 wall W6X20, grid A 2–4 W18X40,
grid 2 A→PW-2 W18X71, grid J below 5, grid B bottom BU675x200, bottom-left W6X20, J canopy W10X30.

**Verify: 10/12 pass** (G1 G2 B1 B2 S2 M1 M2 L2 D1 D2; `expected_seismic_weight_kN = 4332`,
`live_load_factor_f1 = 1`). Analysis runs with no warnings. Failing, both known:
- S1 — BU635X250 built-up columns flagged as beam sections (intentional; documented).
- L1 — 8 findings, all for RSX-MCE / RSY-MCE: the checker wants strength combinations for every
  seismic case; the MCE cases are performance-evaluation cases (`D + 0.25L ± E_MCE`). Without the
  two MCE load cases L1 passes.

**Variant without the canopy** (user, 2026-12-13: "remove the canopy"): `Midas/dumagette without
canopy.mgbx`, a copy the user saved; `Midas/dumagette.mgbx` keeps the canopy and everything above.
- `scripts/remove_canopy.py` drops the 150 beams of the 2.70 m level and the two Y-supports (156
  members) and joins the 18 columns that were split there: 207 nodes, 335 members (41 columns,
  294 beams), 16 sections in use (`build_core.py` writes only the used ones), 25 fixed bases,
  57 design members (columns are single elements now). Geometry: `scripts/model_dumaguete_no_canopy.json`.
- Loads as above less the canopy roofing / live load and the RC canopy strip. Seismic weight
  4081.6 kN (2F 3414.4, roof 667.2), V 729.6 kN (2F 557.5, roof 172.1); RSX / RSY scales 0.1302 /
  0.1344; MCE elastic 8403 / 8140 kN. Reactions = applied: DL 1689.0 (501.5 self-weight),
  SDL 1520.7, LL 1684.0, LLS 387.3, LR 257.5, WALL 416.9, WALLM 618.5 kN. No analysis warnings.
- Verify 10/12 with `expected_seismic_weight_kN = 4133`: the same two known failures (S1 on the 4
  BU635X250 column elements 17, 19, 36, 37; L1 for the MCE cases).
- **The scripts read `model_v5.json` in the working folder**: copy `model_dumaguete.json` (with
  canopy) or `model_dumaguete_no_canopy.json` there under that name, and check the MIDAS window
  title first — the pipeline wipes and rebuilds whichever file is open.

**Rework for Abi's comments of 2026-12-11** (user, 2026-12-13: "let's rework Abi's comment on the framing. the approach
is PBD"): a different model, the REV-J3 superstructure on its foundation (`Midas/rework/JB Dumaguete rework D.mgbx`),
not the session model above. Scheme E (`JB Dumaguete rework E.mgbx`, 2026-12-14) is the lighter one on D+A's pattern,
checked with MIDAS's own steel code check; scheme F (`JB Dumaguete rework F.mgbx`) is E with the y = 8.4 girder run
through to the column at (16, 8.4) and the carrier girders lowered; scheme G (`JB Dumaguete rework G.mgbx`) is F after a
second sizing pass (50.77 t; 0 of 206 over 1.0 in MIDAS's check, 8 above 0.95). Scheme H (`JB Dumaguete rework H.mgbx`) is G with the pedestals and
footing beams reduced (the footing beams are sized by stiffness: they fix the column bases). Without the foundation, fixed at level 0:
`JB Dumaguete rework H - fixed supports at level 0.mgbx` (scheme H steel) and scheme I (`JB Dumaguete rework I - fixed supports at level 0.mgbx`:
5 beam shapes W12x16 / W16x26 / W18x46 / W24x62 / W24x162, columns W24x76, W24x84 at C09, W18x50; 49.98 t; passes on fixed supports only,
not on the footings) and scheme J (`JB Dumaguete rework J - fixed supports at level 0.mgbx`: scheme I plus a ground-floor column W18x50 at
C / 11 (6.10, 4.30), carrier girders W24x117 instead of W24x162; 48.02 t) and scheme K (`JB Dumaguete rework K - fixed supports at level 0.mgbx`:
scheme J plus six chevron braces HSS100x100x8 / x9 inside solid walls, columns W12x50 and W18x50; 47.81 t; E terms of the combinations
for R 7.0 along X and 6.0 along Y; uplift at the braced bases, foundation not designed for it). **Braces are chevrons only** (user,
2026-12-16). Steel BIM references: `docs/bim_reference/` (REV-K = scheme I, REV-L = scheme J, REV-M = scheme K). Sizes, schemes A to K, the D+A what-if and the
foundation review are in
`docs/ABI_COMMENTS_20261211.md`; scripts in `scripts/rework/` (they read whichever model is open: check the window
title, and every what-if script saves a copy and reopens scheme D).

Superseded: the earlier model from the 3D DXF (Nov 26) — older sizes/positions; do not use.

Fix history (error → working), in order:
1. DB materials gave zero unit weight → user-defined P_TYPE 2 with `DEN` (S2).
2. Heights from 3D DXF (5.92/9.95 m) disagreed with elevations/permit → remapped levels.
3. 12 stacked/duplicate columns in the DXF → merged per (x,y,section) and split at levels.
4. 41 near-duplicate joints (0.4 mm) → round all nodes to 1 mm (G2).
5. Secondary beams not split at girders (43 dangling ends) → intersect pass (T + X joints).
6. Open 2F edges (grid 12 F–J, grid B 2–3) → closed per ST-04 (W24X62, W6X20), tagged inferred.
7. Combo names > 20 chars rejected; Lr typed L; W/Lr combos unverifiable → D/L/E set (L1, L2).
8. 12 modes gave X = 76.9 % → 30 modes, `iDIM 40` (D2). **Keep `build_loads.py` at 30 modes.**
9. DXF sizes/positions stale vs permit → rebuilt from the permit PDF (vector tags + raster bands).
10. Beam bands split in two halves by a centre stroke → dilate across band before centrelines.
11. Perimeter beams under wall hatch not extracted → explicit inferred extras with tag sizes.
12. Columns mid-span on beams (snap 577–1795 mm) → attach to nearest beam segment and split.
13. All columns at `ANGLE 0` → web per drawing symbol; convention verified (0 = web X, 90 = web Y).
14. Canopy ends stopped at column symbols / signage outline → extension + dangling-merge pass.
15. Test load case leaked (MIDAS renumbered STLD 99 → 9) → delete by assigned id/name.
16. `build_loads.py` reset `LR` to TYPE "L" each run → fixed to TYPE "LR".
17. `/db/STOR` rejected every write ("Wrong Field") → stories auto-generated in the UI (0.60 and
    2.70 unselected); full 15-field record then updates by PUT (D1).
18. Floor loads as smeared beam line loads → real one-way floor loads (`FBLD` + `FBLA`), one PUT
    per panel (a bad panel rejects a whole batch with "Unknown Error").
19. Smeared `BMLD` floor line loads left in place beside `FBLA` (double count) → `build_loads.py`
    writes only canopy + RC-strip line loads.
20. West Y-canopy top edges slanted (HSS drawn on the column flange tip, then the dangling-merge
    pass pulled one end onto the column) → whole line moved to the column centreline; NW/SW block
    jogs (39/89, 1640/1690, 25848/25790, 2148/2100, 91/110) snapped to column lines; W10X30
    L-corner joined. The 4 canopy panels that had failed then stored.
21. Roof pentagon panel rejected for one-way/two-way/centroid → polygon-length (type 4) for that
    panel only; a panel edge without a beam is also rejected.
22. Analysis warning `MAXIMUM NUMBER OF ITERATION HAS BEEN REACHED` (30 modes, `iDIM 40`; `iITER`
    is capped at 20 by MIDAS) → `iDIM 60` = 2·Nf, no warning. **Keep `iDIM = 2 × iFREQ`.**
23. MIDAS automatic member assignment ran 4 girders through columns and secondaries through
    girders → rule-based `member_assign.py` (ends at columns and at supporting beams).
24. 5 canopy bays had no load: face W10X30 had 176–701 mm gaps where a column symbol hides the
    band → collinear face-beam gaps ≤ 750 mm merged (before and after the extension pass).
25. Canopy treated as a floor (`FL-CANOPY` panels) → removed; canopy load as one-way member line
    loads (floor loads are for slabs only).
26. Loads were project assumptions (2F 5.1 / 4.8, roof slab 3.4, canopy 0.3 / 0.6) → the calculation
    report's Chapter 4: zones, slab in DL, LLS case, roofing on purlins, parapets, stairs.
27. `/db/SEIS`, `/db/WIND` reject every write; `/db/SSEIS` of the manual is 404 in this build →
    NSCP static forces computed in `seismic_loads.py`, applied as `F + Mz` on the diaphragms.
28. Checker failed L1/L2 on the report's combinations (Ev in D, 100 % + 30 %, Lr) → report set in
    `LCOM-STEEL`, checker set in `LCOM-GEN` (it reads only that).
29. `modes: 0`, M2 / D2 unverifiable after a clean analysis → `rs_scale.py` had re-`PUT` the
    spectrum cases, which clears the results; it now writes only when the scale changes.
30. Parapet values on the picture were 0.66–3.83, not 3.78 → the report's CSV smears each parapet
    over its beam; applied 3.78 kN/m on the real runs with partial-length `D`.
31. `open_application` started two extra empty Gen NX instances → closed; raise the running
    window by its process instead.
32. Capture options ignored inside `DISPLAY`; zoom 190 far too close; tables dead after a capture;
    dry-storage panels missing with case SDL selected → `docs/mapi/VIEW.md`.
33. Seismic weight 3,461 kN against the report's 5,025: no walls → cases `WALL` (gravity, mass × 0.5)
    and `WALLM` (mass only) from the report's wall lines, scaled to the permit storey heights; each
    line sampled every 0.1 m onto the beam under it, else onto both sides of its deck strip.
34. Report's wind strength combinations and the whole allowable-stress table were not in the model
    → added to `LCOM-STEEL` (ASD as `SERVICE`); in `LCOM-GEN` the 0.6D ones would read as strength
    combinations to the checker (L2 fail; L1/L2 unverifiable through W).
35. Canopy to be removed → not by deleting elements in place (the scripts take element id = row of
    the geometry file): `remove_canopy.py` writes a geometry without it, then the whole pipeline
    reruns on the copy the user saved for it.
