# DESIGN MEMBER ASSIGNMENT — `/db/MEMB`

Groups the analysis elements of one physical member (split at every joint) into a single
**design member**, so steel design uses the member's real unbraced length / effective length.
UI: `Design → Design Parameters → Member Assignment`. Script: `scripts/member_assign.py`.

## Working request
```http
PUT /db/MEMB
```
```json
{ "Assign": { "1": { "AELEM": [1, 2], "bREVERSE": false },
              "2": { "AELEM": [69, 70, 71, 72], "bREVERSE": false } } }
```
- `AELEM` — element ids of the member, **in order along the member** (contiguous, collinear).
- Only multi-element members are stored; a single element is its own member.
- Batch `PUT` works (95 records in one call). Schema read back from a UI *Automatic / All* run.

## Where a member ends (user-instructed 2026-12-04: "after column and middle of the beam")
1. **At a column** — a beam member never runs through a column node.
2. **Where it lands on the middle of a supporting beam** — another beam line passes *through*
   the node (elements on both sides) and is at least as deep.
3. At a section change.
A beam that only frames *into* the member (T-stem) is a brace point, not a support: the member
stays continuous through it. Columns run **story to story** (2F 3.45, roof 5.45); the canopy
(2.70) and Y-support (0.60) splits stay inside the member.

## Error → working
- ❌ MIDAS **Automatic** assignment (`Assign Type: Automatic`, `Selection: All`) — 88 members, but
  it chains every collinear same-section run: 4 girders ran **through a column**
  (BU675x200 at H/14504 ×3, BU650x250 at C10) and 78 joints had a secondary beam "continuous"
  over an equal/deeper girder (e.g. a W6X20 through a BU650x250).
- ✅ Rule-based chains from `member_assign.py` — 95 members (77 beams, 18 columns), 0 through a
  column.

## Gotchas
- Element ids change on every rebuild → `DELETE /db/MEMB` and rerun `member_assign.py` after
  `build_core.py`.
- Empty collection reads `{"message": ""}`.

## Changing an existing member (2026-12-13)

- `PUT /db/MEMB` on an id that already exists returns HTTP 200 with `{"error": {"message": "Duplicated Data."}}` and
  stores nothing; one bad id rejects the whole batch. **Working:** `DELETE /db/MEMB/<id>`, then `PUT` the new record
  (new ids go in by `PUT` as before).
- Member edits (`PUT` or `DELETE`) **clear the analysis results**: analyze again afterwards.
- Splitting an element (new node + `PUT /db/ELEM` for both halves) leaves `FRLS`, `LENG`, `BMLD` and `MEMB` on the
  original id only: copy the J-end release, the unbraced length and the line loads to the new half and add it to the
  member (`scripts/rework/add_stiffener_beam.py`).
- ❌ `"No element among selected elements is designated as a member.(Not Same Property)"`: the elements of one design member
  must have the same section. ✅ Give the pieces one section first, then `PUT` the member (2026-12-16).
- Releases after a split: name both halves. A record written on the original id alone puts its J-end release at the new
  middle node and leaves the far end fixed. A record with all flags 0 is not stored (it means no release).
