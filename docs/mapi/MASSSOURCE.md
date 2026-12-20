# MASS SOURCE (loads to masses) — `/db/LTOM`

Converts static load cases to seismic mass. **Endpoint `/db/LTOM`** (not MASS/MLTB/SMAS — 404).
Pair with `STYP.bSELFWEIGHT = true` for the self-weight part.

## Working request
```http
PUT /db/LTOM
```
```json
{ "Assign": { "1": {
  "DIR": "XY",
  "bNODAL": true, "bBEAM": true, "bFLOOR": true, "bPRES": true,
  "GRAV": 9.806,
  "vLC": [ { "LCNAME": "DL", "FACTOR": 1.0 },
           { "LCNAME": "SDL", "FACTOR": 1.0 } ]
} } }
```
- `DIR` — mass direction, `"XY"` (horizontal). `GRAV` — 9.806 m/s².
- `bNODAL/bBEAM/bFLOOR/bPRES` — which load *types* within the listed cases convert to mass.
  Floor loads applied as **beam line loads** need `bBEAM: true`.
- **`vLC`** — list of `{LCNAME, FACTOR}` (the load cases → mass, with scale factors).

## Error → working
- ❌ `vLOAD` / `vLOADCASE` / `vDATA` / `LOADCASE` / `FACTOR_LIST` as the list key — all PUT 200
  but store nothing (`GET → {"message":""}`).
- ❌ `iDIR` (int) for direction — not stored.
- ✅ **`DIR:"XY"` + `vLC:[{LCNAME,FACTOR}]`** stores (schema confirmed from the MIDAS JSON
  manual snippet: direction + per-type booleans + gravity + `vLC`).

## Gotchas
- Self-weight is a **body force** (`/db/BODF`) — `bBEAM`/`bNODAL` do **not** convert it.
  Get self-weight mass from `STYP.bSELFWEIGHT = true`; use LTOM for SDL/superimposed dead.
- Satisfies verify **M1** (mass source includes self-weight + dead/SDL). With a connected
  floor the resulting seismic weight matched the independent estimate → **M2** passes
  (JB Dumaguete: ≈ 3515 kN = 491.7 self-weight + ~3023 SDL).
