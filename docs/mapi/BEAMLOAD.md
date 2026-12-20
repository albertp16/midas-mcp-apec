# BEAM ELEMENT LOAD — `/db/BMLD`

Distributed/point loads on beam elements. **Keyed by element id**, with an `ITEMS` array
(so one element can carry several loads / load cases).

## Working request
```http
PUT /db/BMLD
```
```json
{ "Assign": { "50": { "ITEMS": [
  { "ID": 1, "LCNAME": "SDL", "CMD": "BEAM", "TYPE": "UNILOAD",
    "DIRECTION": "GZ", "USE_PROJECTION": false,
    "D": [0, 1, 0, 0], "P": [-5.0, -5.0, 0, 0] },
  { "ID": 2, "LCNAME": "LL",  "CMD": "BEAM", "TYPE": "UNILOAD",
    "DIRECTION": "GZ", "USE_PROJECTION": false,
    "D": [0, 1, 0, 0], "P": [-4.8, -4.8, 0, 0] }
] } } }
```
- Key `"50"` = **element id**. `ITEMS[*].ID` = load serial within that element.
- `TYPE "UNILOAD"` uniform; `D` = relative positions `[start, end, 0, 0]` (0..1);
  `P` = values `[w_start, w_end, 0, 0]` kN/m (negative = downward for `GZ`).
- `DIRECTION "GZ"` global-Z. `USE_PROJECTION` false = load per actual length.

## Error → working
1. ❌ **Keyed by load-id with `ELEM` inside** (`{"1":{"ELEM":50,"LCNAME":...,"P":[-5,-5]}}`)
   — PUT 200 but **stores nothing** (`GET` → `{"message":""}`).
2. ✅ **Keyed by element id with `ITEMS` array** (above) stores and reads back.

3. ❌ **A `PUT` on an element that already has loads merges by item `ID`** (2026-12-16): writing two items over three leaves
   the old third one on the beam (18.7 kN too much after a split). ✅ `DELETE /db/BMLD/<element>` (no body), then `PUT`, then
   compare the reactions of the case with the model before the change.

## Gotchas
- **Slab levels use real floor loads now** (`/db/FBLD` + `/db/FBLA`, one-way — see
  [FLOORLOAD.md](FLOORLOAD.md)). The earlier smeared line load `w = p × area / Σ(beam length)` on
  every floor beam is superseded; never keep both (double count).
- BMLD is still used where there is **no slab**: the canopy (metal roofing on purlins). Each
  canopy panel's load spans one-way along the purlins; each edge at a strip end takes half the
  strip, applied uniform on that edge's element (`panels.oneway_edge_area`). Plus the RC canopy
  strip (1.79 kN/m) on the J W10X30. Feeds mass via LTOM (`bBEAM`).
- BMLD is element-keyed: `DELETE /db/BMLD` and rewrite after every rebuild (ids change).
- **Partial length:** `"D": [0.25, 0.80, 0, 0]` loads the element from 25 % to 80 % of its length
  (parapet runs that end inside a beam).
- **Line loads of JB Dumaguete (calculation report, 2026-12-04), `build_loads.py`:** roofs SDL 1.35 /
  LR 1.00 kPa and canopy SDL 1.18 / LR 1.00 kPa one-way along the purlins (main roof onto the
  Y members, dry-storage roof onto the X members); parapets **3.78 kN/m on their real runs**
  (55.60 m, 210.2 kN); interior stair 10.05 (SDL) / 15.46 (LL) kN/m on the trimmer at the head of
  the stair opening; RC canopy strip 1.79 kN/m.
- **Walls** (cases `WALL`, `WALLM`): the report's wall lines, scaled to this model's storey
  heights, sampled every 0.1 m and binned at 0.25 m along the beam they land on, so one element
  carries several partial-length items. `WALLM` is a mass-only case: it is in `LTOM` and in no
  combination. A wall away from any beam goes to both sides of its deck strip by the lever rule.
- ❌ **Do not take `w_kNm` from the report's `loads_wall_lines.csv` for the parapets:** it is each
  parapet's load smeared over the whole beam under it in the other model (0.66 to 3.83 kN/m). The
  total was right (209.5 kN) but the picture showed it: values that were not 3.78.
