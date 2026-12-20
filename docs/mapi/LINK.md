# Elastic links — `/db/ELNK` (Gen NX, 2026-12-11, LRMC M3)

## Record (as `GET /db/ELNK` returns it; `PUT` with the same body works)
```json
{ "Assign": { "1": {
  "NODE": [1, 2], "BNGR_NAME": "LEG LINKS", "ANGLE": 0, "LINK": "GEN",
  "R_S": [false, false, false, false, false, false],
  "SDR": [100000, 100000, 100000, 1000, 1000, 1000],
  "bSHEAR": false, "DR": [0.5, 0.5] } } }
```
- `LINK`: `GEN` (six stiffnesses `SDR` = SDx, SDy, SDz, SRx, SRy, SRz, kN/m and kN·m/rad; `R_S` = rigid flags),
  `COMP` / `TENS` (compression- / tension-only, `SDR[0]` only), `RIGID`, `SADDLE`, multi-linear.
- Local x runs from `NODE[0]` to `NODE[1]`; the axial result is + tension, − compression.
- **`BNGR_NAME`** is the boundary group (define it first in `/db/BNGR`); a `GROUP_NAME` key is ignored.
- Element ids are the link's own numbering (1…), separate from `/db/ELEM`.

## Text import (`*ELASTICLINK` block of an .mgtx through `/doc/IMPORTMXT`) — stored as above
```
*ELASTICLINK    ; Elastic Link
; iNO, iNODE1, iNODE2, LINK, ANGLE, R_SDx, R_SDy, R_SDz, R_SRx, R_SRy, R_SRz, SDx, SDy, SDz, SRx, SRy, SRz, bSHEAR, DRy, DRz, GROUP   ; LINK=GEN
; iNO, iNODE1, iNODE2, LINK, ANGLE, SDx, bSHEAR, DRy, DRz, GROUP   ; LINK=TENS, COMP
   1, 1, 2, GEN, 0, NO, NO, NO, NO, NO, NO, 100000, 100000, 100000, 1000, 1000, 1000, NO, 0.5, 0.5, LEG LINKS
   2, 2, 3, COMP, 0, 200000, NO, 0.5, 0.5, LEG LINKS
```
The `GROUP` field lands in `BNGR_NAME` when the group is in `*BNDR-GROUP`.

## Results: `POST /post/TABLE`
`{"TABLE_NAME": "Elastic Link", "TABLE_TYPE": "ELASTICLINK", "NODE_ELEMS": {"KEYS": [link ids]}, "LOAD_CASE_NAMES": ["CASE(ST)"]}`
→ `HEAD ['Index','No.','Load','Node','Axial','Shear-y','Shear-z','Torsion','Moment-y','Moment-z']`, two rows per link
(one per node). `ELASTICLINKFORCE` / "Elastic Link Force" / "Link Force" → "error creating utbl".
A `COMP` link in tension reads 0 (the static analysis iterates on them without any nonlinear control).

## Error → working
- A 5-node test built by `PUT` with `CONS` carrying `GROUP_NAME: "SUPPORTS"` **before** `BNGR` held that group →
  `CONS` answered "Unknown Error" and `/doc/ANAL` "[Error] Boundary Condition has not been defined." → define `BNGR`
  first, then `CONS`.
- `/post/TABLE` "Reaction" → "error creating utbl"; **"Reaction(Global)" / `REACTIONG`** works (HEAD Node, Load, FX…MZ,
  plus a summation sub-table).
- **Nodes that no element uses are deleted by `/doc/ANAL`, and the rigid and elastic links on them with them** (LRMC M7,
  2026-12-12): five offset points a side of a joint, each a slave of a `*RIGIDLINK` and an end of an `*ELASTICLINK` but of no
  element. The import read back 17,454 nodes / 1,302 `RIGD` / 1,350 `ELNK`; after the analysis 15,204 / 852 / 0, and the part
  held by the links was free (`.XOUT`: `DOF MAY BE SINGULAR`, 56 s instead of minutes). The analysis still answered `command
  complete` and the link table was `{'message': ''}`. -> make the offsets of stiff short **beam elements** instead of rigid links, and
  compare the `NODE` and `ELNK` counts after the analysis with those before it.
