# NODE — `/db/NODE`

Structural nodes (joints). Coordinates in **metres** (model units kN·m).

## Working request
```http
PUT /db/NODE
```
```json
{ "Assign": { "1": { "X": 0.0, "Y": 0.0, "Z": 0.0 } } }
```
Assign many at once: `{"Assign": {"1": {...}, "2": {...}, ... "170": {...}}}`.

## Read / delete
- `GET /db/NODE` → `{"NODE": {"1": {"X":..,"Y":..,"Z":..}}}`; empty model → `{"message":""}`.
- `GET /db/NODE/1` → single node.
- `DELETE /db/NODE/1` (one) · `DELETE /db/NODE` (all).

## Error → working
- ✅ First try worked. Confirmed with a reversible probe: PUT id 9001 → GET → DELETE,
  model returned to `{"message":""}`.

## Gotchas
- Snap coordinates to **1 mm** before sending. MIDAS duplicate-node tolerance is 1 mm;
  two joints 0.4 mm apart stay distinct and fail verify **G2**. (Hit this when column
  nodes were rounded to integer mm but beam ends kept 0.1 mm — 41 false duplicates.)
- A node connected to nothing fails verify **G1**; every node must touch an element,
  support, or mass.

## Deleting many nodes and elements (2026-12-14, JB Dumaguete foundation strip)

- One `DELETE /db/NODE/<id>` or `DELETE /db/ELEM/<id>` costs 0.3 to 0.6 s. Four parallel workers bring it to about
  0.35 s each; eight are no faster. 2,103 elements and 2,480 nodes took about 40 minutes.
- **Deleting a node takes its records with it**: its `/db/CONS`, `/db/NSPR` and `/db/CNLD` entries are gone after the
  call (probe on one node: present before, absent after). Deleting an element takes its `/db/BMLD` loads.
- **`DELETE /db/<COLL>` with a body is not a delete by list.** `DELETE /db/RIGD` with `{"Assign": {two ids}}` removed
  all 25 records. One `DELETE /db/<COLL>/<id>` per item, never a body.
- Order: rigid links, then elements, then the nodes no element uses. A node still used by an element is refused.
- After nodes on a whole level are gone, the next analysis stops on a dialog: see `STORY.md`.
