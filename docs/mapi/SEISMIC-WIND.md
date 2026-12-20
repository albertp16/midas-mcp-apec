# STATIC SEISMIC / WIND LOADS — `/db/SEIS`, `/db/WIND`  ⚠️ not writable in this build

The auto-generated lateral loads (Load → Seismic Loads / Wind Loads) cannot be created through the
API in the installed Gen NX 2026 build. Same behaviour `/db/STOR` had.

## Error → working
| Attempt | Result |
|---|---|
| `GET /db/SEIS`, `GET /db/WIND` | 200 `{"message":""}` (empty collections exist) |
| `PUT /db/SEIS {"Assign":{"1":{}}}` (empty), or the manual's "User Type" body (`SEIS_CODE "USER TYPE"`, `SCALE_FACTOR_X/Y`, `ACCIDENT_ECCEN_X/Y`, `SEISMIC_FORCE:[{STORY_NAME,FORCE_X,FORCE_Y}]`), keyed by id or by load-case number, with or without `LCNAME` | ❌ 200 + `"Wrong Field"` |
| `PUT /db/WIND {"Assign":{"1":{}}}` | ❌ 200 + `"Wrong Field"` |
| `/db/SSEIS` (the endpoint of the JSON manual, pages dated 2026-06) | ❌ 404 — not in this build |
| **Static seismic as nodal loads on the rigid diaphragms** (`/db/CNLD`) | ✅ `scripts/seismic_loads.py` |

## Working approach — story forces as `F + Mz` on the diaphragm
NSCP 2015 Sec. 208.5.2, computed in `seismic_loads.py`:
1. **Seismic weight by story** from the model itself: member self-weight (half to each end node),
   floor loads (`FBLD` × panel area, factors DL 1, SDL 1, LLS 0.25), line loads, point loads.
   Nodes at the base are excluded; the canopy (2.70 m, not a story) goes with the second floor.
2. `T = Ct·hn^0.75` (Ct 0.0853 steel MRF), `V = Cv·I·W/(R·T)` ≤ `2.5·Ca·I·W/R`, ≥ `0.11·Ca·I·W`
   and (Zone 4) `0.8·Z·Nv·I·W/R`; `Ft = 0.07·T·V` if T > 0.7 s; `Fx ∝ wx·hx`.
3. Per story and case (`EXPE`, `EXNE`, `EYPE`, `EYNE`): the force acts at the centre of mass
   shifted ± 5 % of the plan dimension perpendicular to it (Sec. 208.5.6). Applied at the
   diaphragm node nearest the centre of mass as `FX` (or `FY`) plus
   `MZ = −Fx·(y_p − y_node)` (or `+Fy·(x_p − x_node)`).
JB Dumaguete, walls included (mass factors DL 1, SDL 1, LLS 0.25, WALL 0.5, WALLM 1): W 4287.9 kN
(2F 3620.7, roof 667.2), T 0.304 s, Cs 0.1787 (upper limit governs), V 766.5 kN (2F 593.7, roof
172.8); e = 0.795 / 1.284 m (2F) — equal to MIDAS's own `STOR.SEIS_ACC_ECCENT_X/Y`. Without the
walls: W 3461.0, V 618.6 kN.

## Verify (`check_loads.py`)
Base reactions per case = applied: `EXPE` FX 766.47 / 766.47 kN, Mz about the origin
−11374.2 / −11374.2 kN·m (and the other three likewise).

## Gotchas
- MIDAS `STORY_MASS` (`/post/TABLE`) counts only nodes on story levels (4051.4 kN here): the canopy
  mass is in the analysis but not in that table.
- Wind (`WLX`, `WLY`) stays **unloaded** until it is generated in the UI or computed as story
  forces the same way; no wind combinations are written (`build_combos3.py`).
- To use the native generator: create one static seismic load in the UI, then `GET /db/SEIS` to read
  the schema back (the route that solved `/db/STOR`).

## `/db/SEIS` in a model made in the UI (2026-12-14, JB Dumaguete rework)

- Not writable, but readable: the REV-J3 model carries a UBC 1997 static seismic record (`SEIS_LOAD_CODE "UBC1997"`,
  one per load case) with a `PROFILE` of story weights and forces.
- **MIDAS recomputes the profile at each analysis** from the story data and the mass: after the foundation was removed
  and the base moved to level 0 the record read Roof 460.3 kN at 7.95, 2F 3,862.7 kN at 3.95, G.L. 0, forces
  149.5 + 623.3 = 772.7 kN, equal to the reactions of the case. `PERIOD_CODE_X` stayed at its stored 0.4265 s; the
  base shear is on the 2.5 Ca I / R plateau here (0.17875 W), so the period does not enter.

## Static seismic by text import (works, JB CDO Velez, 2026-12-17)

`/db/SEIS` and new stories cannot be written by `PUT`, but a text import can create both: export (`/doc/EXPORTMXT`),
put `*STORY` before `*STLDCASE` and `*SEIS` (`CODE=UBC1997, ...`) inside the `*USE-STLD, <case>` block, `/doc/NEW`, `/doc/IMPORTMXT`.

- **Save and open the file again before the analysis.** Straight after an import the response spectrum cases come out zero, with no warning.
- A story level must match a node level to 0.1 mm or so (7.345 against 7.3452 fails: "a story which does not include any node").
- With no story diaphragm MIDAS loads the nodes of each level by their mass, so a sloping roof needs one story per node level.
- `PUT /db/SECT` wipes `REBB` / `REBC`. Leave `*LOADCOMB` out of the text and write the combinations by `PUT`.
- Scripts: `midas_model/autoeq.py`, `autoeq_run.py` in the JB CDO Velez repo.
- Once the case holds a `SEIS` record, `PUT /db/SEIS` updates it (R changed 3.5 -> 8.5 that way, 2026-12-17); only creating it needs the import.
