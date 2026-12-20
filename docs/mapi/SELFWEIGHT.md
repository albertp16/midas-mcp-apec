# SELF-WEIGHT (body force) — `/db/BODF`

## Working request
```http
PUT /db/BODF
```
```json
{ "Assign": { "1": { "LCNAME": "DL", "FV": [0.0, 0.0, -1.0] } } }
```
- `LCNAME` — static load case to receive self-weight (must exist in `/db/STLD`).
- `FV` — gravity factor vector `[gx, gy, gz]`; `-1.0` in Z applies full self-weight down.

`GET /db/BODF` → `{"BODF":{"1":{"LCNAME":"DL","GROUP_NAME":"","FV":[0,0,-1]}}}`.

## Error → working
- ✅ Worked first try.

## Gotchas
- Self-weight magnitude depends entirely on correct **material density** (`/db/MATL` `DEN`)
  and **section area**. DB materials give density 0 → self-weight 0. Use user-defined
  materials (see MATERIAL.md).
- Self-weight is a **body force**, not a beam/nodal load — `/db/LTOM` with the `bBEAM`/
  `bNODAL` flags will **not** convert it to mass. Get self-weight into seismic mass via
  `STYP.bSELFWEIGHT = true` (see STRUCTURETYPE.md / MASSSOURCE.md).
