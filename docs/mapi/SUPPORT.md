# SUPPORT (boundary condition) — `/db/CONS`

Nodal constraints. **Endpoint is `/db/CONS`** (not SPRT/BNDR/CONSTRAINT — those 404).

## Working request
```http
PUT /db/CONS
```
```json
{ "Assign": { "1": { "ITEMS": [ { "ID": 1, "CONSTRAINT": "1111110", "GROUP_NAME": "" } ] } } }
```
Key = **node id**. `CONSTRAINT` is a 0/1 DOF string `Dx Dy Dz Rx Ry Rz [Ww]` stored as
**7 chars** (7th = warping, free):
- Fixed = `"1111110"`
- Pinned = `"1110000"`

Fix all base nodes: `{"Assign": { "<nodeId>": {"ITEMS":[{"ID":1,"CONSTRAINT":"1111110","GROUP_NAME":""}]} , ... }}`.

## Error → working
- ✅ Worked first try with the 7-char padded string.

## Gotchas
- Verify **B1** wants **all** base (lowest-level) nodes restrained and **no** supports above
  the base. Restrain exactly the z = 0 column-base nodes; planted-column bases that sit on a
  floor are **not** supports.
- `/db/CONSTRAINT`, `/db/SPRT`, `/db/BNDR` all return 404 — only `/db/CONS` exists.
