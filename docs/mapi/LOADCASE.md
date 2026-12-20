# STATIC LOAD CASE — `/db/STLD`

## Working request
```http
PUT /db/STLD
```
```json
{ "Assign": {
  "1": { "NAME": "DL",  "TYPE": "D",  "DESC": "Self weight" },
  "2": { "NAME": "SDL", "TYPE": "D",  "DESC": "Superimposed dead (incl slab)" },
  "3": { "NAME": "LL",  "TYPE": "L",  "DESC": "Live load" },
  "4": { "NAME": "LR",  "TYPE": "LR", "DESC": "Roof live" },
  "5": { "NAME": "Ex",  "TYPE": "E",  "DESC": "Seismic X" },
  "6": { "NAME": "Ey",  "TYPE": "E",  "DESC": "Seismic Y" },
  "7": { "NAME": "Wx",  "TYPE": "W",  "DESC": "Wind X" },
  "8": { "NAME": "Wy",  "TYPE": "W",  "DESC": "Wind Y" }
} } }
```
`GET` echoes `{"NO":1,"NAME":"DL","TYPE":"D","DESC":".."}`.

## TYPE codes
`D` dead · `L` live · `LR` roof live · `W` wind · `E` earthquake · `EP` earth pressure ·
`USER` user. (See the MGT seed `new_model_defaults.mgt` for the full APEC case list.)

## Error → working
- ✅ Create worked first try.
- ❌ **Roof live typed as `"L"`** → verify **L2** lumps roof-live with live load and the
  factors clash (`1.2D+1.6L+0.5Lr` reads L = {0.5, 1.6}). ✅ Fix: type roof live **`"LR"`**.

## Gotchas
- ⚠️ **MIDAS renumbers load cases sequentially.** `PUT /db/STLD {"Assign":{"99":{...}}}` was
  stored as id **9** (next free), so `DELETE /db/STLD/99` silently missed it and a test case
  (`TBETA`) leaked into the model (verify showed 9 cases). Always `GET /db/STLD` and delete by the
  id MIDAS actually assigned (match on `NAME`).
- Loads attach to a case by **NAME** (BODF/BMLD use `LCNAME`), so renaming a case after
  loads exist breaks the link. Changing only `TYPE` keeps the loads.
