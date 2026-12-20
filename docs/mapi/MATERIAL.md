# MATERIAL — `/db/MATL`

Steel/concrete materials. **Use the user-defined form (P_TYPE 2) with explicit density.**

## Working request (user-defined — REQUIRED)
```http
PUT /db/MATL
```
```json
{ "Assign": { "1": {
  "TYPE": "STEEL",
  "NAME": "A992",
  "PARAM": [ { "P_TYPE": 2,
              "ELAST": 199948000,
              "POISN": 0.3,
              "THERMAL": 1.2e-5,
              "DEN": 76.98,
              "MASS": 7.849 } ]
} } }
```
- `ELAST` kN/m² (steel ≈ 1.99948e8) · `POISN` 0.3 · `DEN` weight density kN/m³ (76.98) ·
  `THERMAL` 1.2e-5. `MASS` echoes back 0 (mass density is derived from `DEN/g`) — that is fine.

## Error → working
1. ❌ **DB form** `PARAM:[{"P_TYPE":1,"STANDARD":"ASTM09(S)","DB":"A992"}]` — HTTP 200 and
   it stores, **but sets `ELAST` only; unit weight stays 0** → self-weight is zero, and
   verify **S2** fails ("unit weight 0.0 outside 76.0–78.6"). DB names that resolve:
   `A992`, `A36`, `A500-46` under standard `ASTM09(S)`.
2. ❌ **Overwriting** an existing DB material (id already present) with a P_TYPE-2 body is
   silently ignored — the record keeps `P_TYPE 1`. Must **`DELETE /db/MATL` first**, then PUT.
3. ✅ **Delete-then-create as P_TYPE 2** with explicit `DEN` → S2 passes, self-weight nonzero.

## Gotchas
- `Fy` (yield) is **not** a `/db/MATL` field — it lives in design data. Record it as metadata.
- Verify S2 range for steel unit weight: **76.0–78.6 kN/m³** → use 76.98.
- **Material name: 16 characters at most** (2026-12-16, JB CDO Velez): a longer one rejects the whole batch with
  `"The possible number of characters that can be entered in Material Name is 16."`. User-defined concrete (`TYPE "CONC"`, `P_TYPE 2`) stores first try.
