# NODAL LOAD — `/db/CNLD`

Concentrated loads at nodes. **Keyed by node id**, with an `ITEMS` array (same pattern as
`/db/CONS` and `/db/BMLD`).

## Working request
```http
PUT /db/CNLD
```
```json
{ "Assign": { "9902": { "ITEMS": [
  { "ID": 1, "LCNAME": "TBETA", "GROUP_NAME": "",
    "FX": 10, "FY": 0, "FZ": 0, "MX": 0, "MY": 0, "MZ": 0 }
] } } }
```
Forces in kN, moments kN·m (model units). `LCNAME` must be an existing `/db/STLD` case.

## Error → working
- ✅ Stored and read back first try (used in the beta-angle cantilever test).

## Gotchas
- Delete by node id: `DELETE /db/CNLD/<nodeId>`.
