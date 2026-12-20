# FLOOR LOADS — `/db/FBLD` (types) + `/db/FBLA` (panel assignments)

Area loads on **slab** panels, distributed by MIDAS to the beams. Use for metal-deck slabs
(**one-way**). Not for the canopy — no slab there, so it carries member line loads (`BMLD`).
Scripts: `scripts/floor_loads.py` (panels), `scripts/panels.py` (face enumeration),
`scripts/check_loads.py` (audit).

## 1. Floor load type — `/db/FBLD`
```json
{ "Assign": { "1": { "NAME": "FL-2F", "DESC": "2F metal deck: slab 3.6 + SDL 1.5 ; LL 4.8",
  "ITEM": [ { "LCNAME": "SDL", "FLOOR_LOAD": -5.1, "OPT_SUB_BEAM_WEIGHT": false },
            { "LCNAME": "LL",  "FLOOR_LOAD": -4.8, "OPT_SUB_BEAM_WEIGHT": false } ] } } }
```
`FLOOR_LOAD` in kPa, **negative = downward**. One type holds several load cases.

## 2. Panel assignment — `/db/FBLA`
```json
{ "Assign": { "1": {
  "FLOOR_LOAD_TYPE_NAME": "FL-2F",
  "FLOOR_DIST_TYPE": 1, "LOAD_ANGLE": 0,
  "SUB_BEAM_NUM": 0, "SUB_BEAM_ANGLE": 0, "UNIT_SELF_WEIGHT": 0,
  "DIR": "GZ", "OPT_PROJECTION": false, "DESC": "one-way X 7.54 m2",
  "OPT_EXCLUDE_INNER_ELEM_AREA": false, "OPT_ALLOW_POLYGON_TYPE_UNIT_AREA": false,
  "GROUP_NAME": "", "NODES": [116, 117, 2, 1, 106]
} } }
```
- `NODES` — panel boundary, in order (CCW). Collinear mid-edge nodes are fine.
- `FLOOR_DIST_TYPE` — `1` one-way · `2` two-way · `3` polygon-centroid · `4` polygon-length.
- **One-way direction:** the load travels **parallel to the 1st→2nd node edge** (rotated by
  `LOAD_ANGLE`) and lands on the edges at the strip ends. So order the nodes with the first edge
  along the deck span and keep `LOAD_ANGLE 0`. Deck spans X → only the Y-direction beams load.

## Rules learned (error → working)
| Attempt | Result |
|---|---|
| Batch `PUT` of all panels when one is bad | ❌ `"Unknown Error"`, **nothing** stored → write **one record per PUT** |
| Panel with an edge that has **no beam** (e.g. a split diagonal) | ❌ "Unknown Error" — every edge needs a beam |
| One-/two-way (`1`, `2`) or polygon-centroid (`3`) on a **true pentagon** | ❌ "Unknown Error" |
| Same pentagon with polygon-length (`4`) | ✅ stored, total load conserved |
| Jogged/slanted panels from sloppy geometry (5 panels) | ❌ — fixed by straightening the geometry, not by changing the type |
| Rectangles and triangles, one-way | ✅ |
| MGT import (`/doc/IMPORTMXT`): `*FLOORLOAD` row `iDIST 1`, nodes turned so the 1st side runs along X | ✅ stored as `FLOOR_DIST_TYPE 1`; the X beams carry 0 (beam shears), the Y beams all (JB Sta Cruz future roof, 2026-12-09) |
| Same MGT: a second `*USE-STLD` + `*BEAMLOAD` block for a case whose elements already carry beam loads | ✅ the loads **add** (reactions = applied); used for concave one-way bays written as beam loads |

## Types by zone (JB Dumaguete, from the calculation report, 2026-12-04)
One type per zone, each carrying the deck slab in **DL**, the superimposed dead load and its live
case. `scripts/report_zones.py` gives every panel the zone label of the report's
`data/loads/slab_labels.csv` that falls inside it (same model metres; no panel had mixed labels).

| Type | Zone | DL slab | SDL | Live | Panels | Area (m²) |
|---|---|---|---|---|---|---|
| `S2-DINE` | dining, JKP, toilets, mascot | 2.77 | 2.52 | LL 4.80 | 34 | 182.82 |
| `S2-BALC` | balcony, claim-booth roof, east ledge | 2.77 | 2.52 | LL 4.80 | 15 | 85.43 |
| `S2-STOR` | dry storage | 2.77 | 2.52 | **LLS** 6.00 | 15 | 64.54 |
| `S1-UDECK` | utility deck | 4.54 | 1.75 | LL 6.00 | 15 | 58.53 |
| — | stair opening | no floor load | | | 1 | 8.19 |

The roofs (G.I. roofing on purlins) and the canopy have no slab → line loads (`BEAMLOAD.md`).
`LLS` is a case of its own so that 25 % of it enters the mass (`LTOM` factor 0.25).

## Verify after analysis (`check_loads.py`)
- **Coverage:** every beam on a slab level must border ≥ 1 panel (0 = the bay is not closed).
- **Totals:** Σ reactions per case = Σ pressure × panel area + BMLD + CNLD. JB Dumaguete: SDL
  1667.79 = 1667.79 kN, LL 1683.96 = 1683.96, LLS 387.27 = 387.27, LR 370.14 = 370.14;
  DL 1739.89 = 1187.54 slabs + 552.35 self-weight.
- **One-way path:** in the SDL case the shear change inside an element is the distributed load
  it carries. On the second floor the X-direction beams carry only the parapets and the stair.

## Display
- Colours per type: `GET/PUT /db/CO_F` (`NAME`, `WF_*`, `HF_*`, `HE_*`, `OPT_BLEND`, `BLEND_FACTOR`).
  Deleting and recreating `FBLD` resets them, and an API view capture does not use them.
- Pictures: `docs/mapi/VIEW.md` (`FLOOR_LOAD_NAME` without a case filter).

## Gotchas
- Do **not** also write the same area load as `BMLD` line loads — double count (seismic weight
  jumps). `build_loads.py` writes only the canopy and RC-strip line loads.
- `FBLA` is node-based: a NODE/ELEM rebuild invalidates it → `DELETE /db/FBLA`, rebuild, rerun
  `floor_loads.py`.
- Mass: `LTOM.bFLOOR = true` converts floor loads of the listed cases to mass.
- Other load endpoints that exist (unused): `/db/FMLD`, `/db/PRES`, `/db/PSLT`.
