# STRUCTURE TYPE — `/db/STYP`

Global structure/mass control. One record (id 1) exists by default.

## Default (GET)
```json
{ "STYP": { "1": {
  "STYP": 0, "MASS": 1, "GRAV": 9.806, "TEMP": 0,
  "bALIGNBEAM": false, "bALIGNSLAB": false, "bMASSOFFSET": false,
  "bROTRIGID": false, "bSELFWEIGHT": false
} } }
```

## Working request — convert self-weight to mass
Read the record, flip `bSELFWEIGHT`, PUT it back:
```http
PUT /db/STYP
```
```json
{ "Assign": { "1": {
  "STYP": 0, "MASS": 1, "GRAV": 9.806, "TEMP": 0,
  "bALIGNBEAM": false, "bALIGNSLAB": false, "bMASSOFFSET": false,
  "bROTRIGID": false, "bSELFWEIGHT": true
} } }
```

## Fields
- `MASS` — mass-direction control (default 1). `GRAV` — gravity 9.806 m/s².
- **`bSELFWEIGHT`** — convert model self-weight to mass (set **true** for seismic mass).
- `bROTRIGID` — rotational rigidity option. `bMASSOFFSET` — mass offset.

## Error → working
- ✅ Round-trip (GET → modify `bSELFWEIGHT` → PUT) worked.

## Notes
- `bSELFWEIGHT true` covers the **self-weight** part of seismic mass; superimposed dead
  (SDL) still needs `/db/LTOM` (self-weight is a body force LTOM won't pick up).
- Together with LTOM this satisfies verify **M1** (mass source includes self-weight +
  dead/SDL).
