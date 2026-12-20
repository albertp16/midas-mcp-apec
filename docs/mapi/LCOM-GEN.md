# LOAD COMBINATIONS — `/db/LCOM-GEN`

General load combinations. **Endpoint `/db/LCOM-GEN`** (hyphenated; `/db/LCOM` 404s).

## Working request
```http
PUT /db/LCOM-GEN
```
```json
{ "Assign": { "1": {
  "NAME": "1.2D+1.0Ex+1.0L",
  "KIND": "GEN",
  "vCOMB": [
    { "ANAL": "ST", "LCNAME": "DL",  "FACTOR": 1.2 },
    { "ANAL": "ST", "LCNAME": "SDL", "FACTOR": 1.2 },
    { "ANAL": "ST", "LCNAME": "Ex",  "FACTOR": 1.0 },
    { "ANAL": "ST", "LCNAME": "LL",  "FACTOR": 1.0 }
  ]
} } }
```
- `NAME` — combination name. **Max 20 characters** (hard MIDAS limit).
- `KIND "GEN"` — general (linear add) combination.
- `vCOMB` — terms, each `{ANAL, LCNAME, FACTOR}`. `ANAL "ST"` = static load case.
  Use negative `FACTOR` for the −E / −W direction.
- Read back at **`GET /db/LCOM-GEN`** (also `GET /db/lcom-gen`).

## Error → working
1. ❌ **Name > 20 chars** (e.g. `1.2D+1.0Wx+1.0LL+0.5LR` = 22): the **entire** PUT batch is
   rejected (HTTP 200, `GET` count 0). MIDAS surfaces it as a UI error:
   *"The permitted number of characters … is 20."* ✅ Fix: keep every `NAME` ≤ 20.
2. The `"ACTIVE"` field is unnecessary (omit it).

## Verify L1 / L2 — checker scope
The `apec-mcp-verify` checker implements **only D, L, E** combinations of NSCP 2015
§203.3.1. Any combination containing **`Lr`** (roof live) or **`W`** (wind) makes L1/L2
report *unverifiable*. For a clean pass feed exactly this D/L/E set (D = DL + SDL):

| # | Name | Combination |
|---|---|---|
| 1 | `1.4D` | 1.4(DL+SDL) |
| 2 | `1.2D+1.6L` | 1.2(DL+SDL) + 1.6 LL |
| 3–6 | `1.2D±1.0Ex+1.0L`, `1.2D±1.0Ey+1.0L` | seismic + live (f1 = 1.0 assembly) |
| 7–10 | `0.9D±1.0Ex`, `0.9D±1.0Ey` | overturning |

`LR` must be a load case of **TYPE "LR"** (see LOADCASE.md) or L2 lumps it with live load.
Keep the full Lr/W design combinations in a separate set; the checker just won't score them.

## Concrete design set — `/db/LCOM-CONC` (2026-12-09, JB Sta. Cruz)
Same body as LCOM-GEN with `"KIND": "CONC"`, `"ACTIVE": "STRENGTH"`, `"iTYPE": 0`, `"DESC"`; 19 records in one PUT,
RS terms `{"ANAL":"RS","LCNAME":"RX","FACTOR":0.1176}` accepted. The checker does not read it (L1 then reports the
strength combinations missing when LCOM-GEN holds only service ones). Written by the API because the same set as an MGT
`*LOADCOMB` block made `/doc/IMPORTMXT` reject the whole file (IMPORT.md).

## Steel design set — `/db/LCOM-STEEL` (2026-12-04)
Same body as LCOM-GEN; it reads back with `"ACTIVE": "STRENGTH"`. 99 records in one PUT.
```json
{ "Assign": { "4": { "NAME": "5 +EXPE+.3EYPE", "ACTIVE": "STRENGTH", "bCB": false, "iTYPE": 0,
  "DESC": "203-5: 1.486D + Eh + 1.0L (Ev = 0.286D)",
  "vCOMB": [ {"ANAL":"ST","LCNAME":"DL","FACTOR":1.486}, {"ANAL":"ST","LCNAME":"SDL","FACTOR":1.486},
             {"ANAL":"ST","LCNAME":"EXPE","FACTOR":1.0}, {"ANAL":"ST","LCNAME":"EYPE","FACTOR":0.3},
             {"ANAL":"ST","LCNAME":"LL","FACTOR":1.0}, {"ANAL":"ST","LCNAME":"LLS","FACTOR":1.0} ] } } }
```
**Two sets, kept apart on purpose** (`scripts/build_combos3.py`):

| Collection | Content | Why |
|---|---|---|
| `LCOM-STEEL`, `STRENGTH` (111) | the calculation report's strength combinations *as applied*: `1.4D`, `1.2D+1.6L+0.5Lr`, `1.2D+1.6Lr+1.0L`, `1.486D ± Eh + 1.0L`, `0.614D ± Eh`, `1.186D ± Eh`, with `Eh = ±(EXPE or EXNE) ± 0.3(EYPE or EYNE)` and Y primary likewise (32 each); wind `1.2D+1.6Lr ± 0.5W`, `1.2D ± W + 1.0L + 0.5Lr`, `0.9D ± W` for WLX, WLY (12) | what steel design uses; `Ev = 0.5·Ca·I·D = 0.286D`, ρ = 1.0 |
| `LCOM-STEEL`, `SERVICE` (40) | the report's allowable stress set, 203-8 to 203-15: `D`, `D+L`, `D+Lr`, `D+0.75(L+Lr)`, `D ± 0.6W`, `D ± Eh/1.4`, `D+0.75(L+Lr ± 0.6W)`, `D+0.75(L+Lr ± Eh/1.4)`, `0.6D ± 0.6W`, `0.6D ± Eh/1.4`; Eh = one of EXPE, EXNE, EYPE, EYNE | service-level, bearing and stability checks; `Ev = 0` (Sec. 208.6.1) |
| `LCOM-GEN` (30) | the basic D/L/E set per seismic case (`1.2D ± E + 1.0L`, `0.9D ± E` for EXPE, EXNE, EYPE, EYNE, RSX, RSY), `1.4D`, `1.2D+1.6L`, and `D+.25L ± RSX-MCE / RSY-MCE` | the only collection `apec-mcp-verify` reads (L1/L2) |

- D = DL + SDL, **L = LL + LLS** (both type L: give them the same factor or L2 sees a tuple).
- A response-spectrum term is `{"ANAL":"RS","LCNAME":"RSX","FACTOR":1.0}`.
- The report's factors (1.486D, 100 % + 30 %) would fail L2 and L1 if put in LCOM-GEN: L2 compares
  with `1.2D + 1.0E + f1·L`, and L1 wants exactly one seismic case per combination.
- `ACTIVE` in LCOM-STEEL: `"STRENGTH"`, `"SERVICE"` or `"INACTIVE"`. Names are short (`12 +EXPE`,
  `13 +WLX`); the formula is in `DESC`.
- The wind combinations are written, but WLX/WLY carry no load yet (`docs/mapi/SEISMIC-WIND.md`).
- The ASD set does **not** go in LCOM-GEN: the checker calls a combination "service" only when its
  dead factor is 1.0, so `0.6D ± E/1.4` would be checked against `0.9D + 1.0E` (L2 fail) and
  `0.6D ± 0.6W` makes L1/L2 unverifiable.
- A `PUT`/`DELETE` on LCOM-STEEL or LCOM-GEN does **not** clear the analysis results, and the verify
  snapshot hash does not change with LCOM-STEEL (it is not read).
