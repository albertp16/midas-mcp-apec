# ELEMENT — `/db/ELEM`

Line/area elements. Beams and columns are **both** `TYPE "BEAM"` — verticality comes from
the node coordinates, not the element type.

## Working request
```http
PUT /db/ELEM
```
```json
{ "Assign": { "1": {
  "TYPE": "BEAM",
  "MATL": 1,
  "SECT": 1,
  "NODE": [1, 2],
  "ANGLE": 0
} } }
```
- `TYPE` — `"BEAM"` | `"TRUSS"` | `"PLATE"` …
- `MATL`, `SECT` — integer ids into `/db/MATL`, `/db/SECT`.
- `NODE` — connectivity list (2 ids for a beam/column).
- `ANGLE` — beta/orientation angle (degrees). 0 = default section orientation.

## Read / delete
`GET /db/ELEM`, `GET /db/ELEM/<id>`, `DELETE /db/ELEM/<id>`, `DELETE /db/ELEM` (all).

## Beta angle for vertical members (columns) — VERIFIED
For a vertical element (local x ∥ global Z):
- **`ANGLE 0` → section depth/web along global X** (strong-axis bending resists X loads)
- **`ANGLE 90` → web along global Y**

Evidence (cantilever test, W21X55, 3 m, FX = 10 kN at tip, `scripts/permit/beta_test.py`):
`ANGLE 0` → DX = **1.04 mm** (strong axis; hand calc 0.95), `ANGLE 90` → DX = **22.44 mm**
(weak axis; hand calc 22). Map drawing column symbols: web E–W → 0, web N–S → 90.
Horizontal beams keep `ANGLE 0` (web vertical).

## Error → working
- ✅ Worked first try.
- ❌ Columns all at `ANGLE 0` ignored the drawings' column orientation. ✅ Read each column's
  I-symbol on the permit (ST-02 ground, ST-04 above 2F — they can differ, e.g. E5) and set 0/90.

## Gotchas
- Verify **S1** classifies a section as beam- or column-type (by name/shape) and flags a
  mismatch. Built-up `BU…` I-sections used on columns are reported "beam section on column"
  — intentional, document it (see SECTION.md). Standard `W…` names are accepted on columns.
- Element ids here are assigned in build order; keep a stable member→id map so later
  load scripts (BMLD) can target floor beams by id.
- Delete order: to rebuild, `DELETE /db/ELEM` before `/db/NODE`/`/db/MATL`/`/db/SECT`
  (elements reference them).

## Braces (2026-12-16)
- ✅ `{"TYPE": "TRUSS", "MATL": 2, "SECT": 43, "NODE": [foot, apex, 0, 0, 0, 0, 0, 0], "ANGLE": 0, "STYPE": 0}`: axial force only,
  read from `/post/TABLE` `TRUSSFORCE`. MIDAS's steel check covers it, on the element length unless `/db/LENG` gives `LY` / `LZ`.
- The apex needs a node on the beam: split the beam (see MEMBER.md for what must follow the split). New nodes make MIDAS ask for the
  story data at the next analysis (STORY.md).
