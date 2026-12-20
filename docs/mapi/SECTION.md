# SECTION — `/db/SECT`

Member cross-sections. **Define every section by dimensions (DBUSER, DATATYPE 2)** — the
rolled-shape database lookup does not work on this API.

## Working request — I-shape (W-shapes & built-ups), `SHAPE "H"`
```http
PUT /db/SECT
```
```json
{ "Assign": { "1": {
  "SECTTYPE": "DBUSER",
  "SECT_NAME": "W21X55",
  "SECT_BEFORE": {
    "SHAPE": "H", "DATATYPE": 2,
    "SECT_I": { "vSIZE": [0.5283, 0.2090, 0.00953, 0.01321, 0.2090, 0.01321] },
    "USE_SHEAR_DEFORM": true, "USE_WARPING_EFFECT": false,
    "OFFSET_PT": "CC", "OFFSET_CENTER": 0
  }
} } }
```
`vSIZE` (metres) for `SHAPE "H"` = `[H(depth), B_top, tw, tf_top, B_bot, tf_bot]`
(symmetric → B_bot=B_top, tf_bot=tf_top). Stored padded to 10 values with trailing zeros.

## Working request — box/tube (SHS/HSS), `SHAPE "B"`
```json
{ "Assign": { "10": {
  "SECTTYPE": "DBUSER", "SECT_NAME": "SHS100X100X5",
  "SECT_BEFORE": { "SHAPE": "B", "DATATYPE": 2,
    "SECT_I": { "vSIZE": [0.100, 0.100, 0.005, 0.005] },
    "USE_SHEAR_DEFORM": true, "OFFSET_PT": "CC", "OFFSET_CENTER": 0 } }
} } }
```
`vSIZE` for `SHAPE "B"` = `[H, B, tw, tf]` (tw=tf=wall thickness).

## Working request — pipe (round HSS / steel pipe), `SHAPE "P"`
```json
{ "Assign": { "21": {
  "SECTTYPE": "DBUSER", "SECT_NAME": "PIPE100x6",
  "SECT_BEFORE": { "SHAPE": "P", "DATATYPE": 2,
    "SECT_I": { "vSIZE": [0.1143, 0.006] },
    "USE_SHEAR_DEFORM": true, "OFFSET_PT": "CC", "OFFSET_CENTER": 0 } }
} } }
```
`vSIZE` for `SHAPE "P"` = `[D_outside, t]` (m). Verified by reversible probe before use — one bad
section entry rejects the whole `/db/SECT` batch, so probe new shapes first.

## Error → working
1. ❌ **DB rolled lookup** `{"SHAPE":"H","DATATYPE":1,"DATABASE":"AISC05","SECT_NAME":"W21X55"}`
   — PUT 200 but `GET` returns `{"error":{"message":"Not Found Key"}}` (not stored). Tried
   `AISC05 / AISC10 / AISC15 / AISC2K / AISC(US)` — all fail. **DB section lookup unavailable.**
2. ✅ **User-dimensioned** `DATATYPE 2` (`SHAPE "H"` and `"B"`) stores and reads back correctly.

## Gotchas
- `DATATYPE 2` = user dimensions; `DATATYPE 1` = DB lookup (unavailable here).
- AISC W-shape dimensions and built-up sizes: see `APEC_STANDARD.md` §2.
- `vSIZE` is in **metres** (model length unit), not mm.

## DB sections and stiffness factors (2026-12-13 / 14, JB Dumaguete REV-J3 rework)
3. ✅ **DB rolled section, the form that stores** (read from a model built in the UI, then written back):
   ```json
   { "Assign": { "13": { "SECTTYPE": "DBUSER", "SECT_NAME": "W24x103_col",
     "SECT_BEFORE": { "OFFSET_PT": "CC", "OFFSET_CENTER": 0, "USER_OFFSET_REF": 0, "HORZ_OFFSET_OPT": 0,
       "USERDEF_OFFSET_YI": 0, "VERT_OFFSET_OPT": 0, "USERDEF_OFFSET_ZI": 0,
       "USE_SHEAR_DEFORM": true, "USE_WARPING_EFFECT": false,
       "SHAPE": "H", "DATATYPE": 1, "SECT_I": { "DB_NAME": "AISC10(US)", "SECT_NAME": "W24X103" } } } } }
   ```
   The lookup of item 1 failed because the database and shape sat at the top level: they go in
   `SECT_BEFORE.SECT_I` as `DB_NAME` / `SECT_NAME`. A `PUT` on an existing id swaps the shape in place and every
   element keeps its section id (`scripts/rework/apply.py`).
4. ❌ **A section added by `PUT /db/SECT` has no stiffness scale factor.** The model carried 0.8 on area and
   inertia of every steel section (`*SECT-SCALE` in the MGT, `/db/SECF` in the API); the new section 13 ran at 1.0
   until found by listing the ids of `/db/SECT` against `/db/SECF`. ✅ `PUT /db/SECF`:
   ```json
   { "Assign": { "13": { "ITEMS": [ { "ID": 1, "GROUP_NAME": "", "AREA_SF": 0.8, "ASY_SF": 1, "ASZ_SF": 1,
     "IXX_SF": 1, "IYY_SF": 0.8, "IZZ_SF": 0.8, "WGT_SF": 1, "W_SF": 1, "IPART": 1, "bDiffIJ": false } ] } } }
   ```
   (`scripts/rework/fix_secf.py`). Effect here: upper-storey drift 0.0215 → 0.0218. **After adding a section,
   compare the id lists of `/db/SECT` and `/db/SECF`.**

## Solid rectangle (`SHAPE "SB"`, `DATATYPE 2`): size order and orientation (2026-12-14)
- `SECT_I.vSIZE = [H, B, 0, ...]` in metres: **H first** (along local z), then B (along local y). The REV-J3 model
  names its beams `B x H` ("TB-3 400x700" is `[0.7, 0.4]`) but its pedestals the other way ("PC-1 600x800" is
  `[0.6, 0.8]`): read `vSIZE`, not the name.
- A vertical element at `ANGLE 0` has local z along global X, so H is the side along X and B the side along Y.
- Copying a section record to a new id and changing `SECT_NAME` and `vSIZE` stores first try; copy its `/db/SECF`
  record too (pedestals 0.70, footing beams 0.35 on `IYY_SF` / `IZZ_SF`), or the new section is uncracked.
- `DELETE /db/SECF/<id>` then `DELETE /db/SECT/<id>` removes an unused section; both clear the analysis results.
