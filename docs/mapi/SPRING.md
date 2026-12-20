# POINT SPRING SUPPORT — `/db/NSPR`

Point springs at nodes (soil under footings and mats). **Keyed by node id**, with an `ITEMS` array.
Read on the JB Dumaguete REV-J3 model, 2026-12-14 (2,453 springs under 21 footings).

## Working request
```http
PUT /db/NSPR
```
```json
{ "Assign": { "1": { "ITEMS": [
  { "ID": 1, "TYPE": "LINEAR", "FormType": 0,
    "SDR": [0, 0, 172.62, 0, 0, 0],
    "F_S": [false, false, false, false, false, false],
    "DAMPING": false, "Cr": [0, 0, 0, 0, 0, 0], "EFFAREA": 0, "DK": [0, 0, 0] }
] } } }
```
- `SDR` = `[kx, ky, kz, rx, ry, rz]`, **kN/m per node** (kN·m/rad for the rotations): the subgrade modulus
  (kN/m³) times the node's tributary area. `sum(kz) / footing area` gives the modulus back (9,864 kN/m³ here).
- `TYPE "LINEAR"` takes tension as well as compression.
- A `PUT` on an existing node id **overwrites** (unlike `/db/MEMB`); 400 nodes a batch stored first try.
- One node: `GET /db/NSPR/<node>`.

## Error → working
1. ❌ `GET /db/SPRG` → HTTP 404. ✅ Point springs are `/db/NSPR`. `/db/GSPR` and `/db/SSPS` exist and are empty
   in this model.
2. ❌ Soil pressure wanted from a results table of spring forces (no table name found). ✅ Pressure =
   modulus × nodal settlement: `POST /post/TABLE` `DISPLACEMENTG`, component `DZ`, for the footing nodes
   (`scripts/rework/soil_pressure.py`). The sum of `kz × DZ` returns the applied load of each case.
3. ❌ Pressures per combination pulled combination by combination (slow, and only the combinations that exist).
   ✅ Pull the load cases once and superpose: the P-delta stiffness is that of one fixed combination, so the cases
   add. Checked against a model combination: 0.000 kPa difference.

## Gotchas
- Linear springs hold a footing down. Count the springs in tension before trusting footing forces
  (`scripts/rework/soil_uplift.py`): none in the service combinations of this model, 52 of the 64 overstrength
  combinations have some.
- The compression-only type was not written here: its `TYPE` string is unknown.
- Footing nodes of this model are also fixed in X and Y (`/db/CONS` `1100000`): the base shear leaves through
  those, not through the springs.
