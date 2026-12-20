# IMPORT MGT — `POST /doc/IMPORTMXT`

Loads a whole model from an MGT/MGTX command file. Used for JB Sta. Cruz Davao (2026-12-09,
`JFC PROJECT/JB STA CRUZ DAVAO/03_Structural/midas_model/push_to_midas.py`).

## Working request
```json
{ "Argument": "C:\\...\\model.mgtx" }
```
- `Argument` is a **file path on the MIDAS machine**, not the text. `.mgt` and `.mgtx` both work.
- Success: `{"message":"MIDAS GEN NX command complete"}`.
- It **replaces** the open model (no merge). Check the open model first (`GET /db/NODE`, window title).

## Error → working
| Attempt | Result |
|---|---|
| Model + `*LOADCOMB` (KIND CONC and GEN, RS terms) in one MGT | ❌ HTTP 200, `{"error":{"message":"[Error] Load Combination Factor has been incorrectly entered. (Factor > 0.0)"}}`, and **nothing** is stored (every table empty), although every factor was positive |
| Model MGT without `*LOADCOMB`, then the combinations by `PUT /db/LCOM-CONC` / `/db/LCOM-GEN` | ✅ all stored (see LCOM-GEN.md, "Concrete design set") |

## Gotchas
- The analysis (`POST /doc/ANAL`) saves the open `.mgbx`; MIDAS keeps the previous file as `.bak`.
- With `*PANEL-ZONE` on, MIDAS leaves out the beam self-weight inside the column panel zones: the
  DL reactions come out lower than a centreline take-off (JB Sta. Cruz: 32.6 kN of 1,221).
- **MIDAS crashed twice on `IMPORTMXT`** (JB Sta. Cruz, 2026-12-10: `0xc000041d` in `BCGCBPRO3330u141.dll`, then
  `0xc0000005`). Both times the MIDAS window had first been read through the Windows accessibility interface (a
  computer-use screenshot that walks the UI tree). Untouched instances imported the same files fine; bisected on scratch
  copies, every step worked. Remedy: restart GenNX with the project file (a fresh instance connects MAPI by itself) and
  push without reading the window first. The MAPI link can also drop (`client does not exist`, HTTP 404): reconnect from
  the Apps tab → Connect.
- **A comma in a load case's description empties the import** (LRMC M7, 2026-12-12): `DC-STEM , CS, DC precast stem weight on
  its own nodes, set in S4` in `*STLDCASE` (one field too many) -> HTTP 200 `MIDAS GEN NX command complete` and **nothing** stored
  (NODE 0, ELEM 0). Without the comma the same file stored everything. Count `/db/NODE` after every import; the message proves nothing.
- **Import without touching the open project** (2026-12-12): `POST /doc/NEW {}`, `IMPORTMXT`, then `POST /doc/SAVEAS
  {"Argument": "<path>.mgbx"}` before the analysis. The analysis saves the open file, so without the `SAVEAS` it lands in the last project.
- **Long project title rejected** (JB Sta. Cruz, 2026-12-10): `*PROJINFO` `TITLE=` of 101 characters with `+` signs ->
  HTTP 200 `{"error":{"message":"[Error] Project Information input data contain errors."}}`, nothing imported. Titles
  of up to 63 characters without `+` import fine.
- **Switching the open file**: after a reconnect (Apps -> Connect in the user's window), `POST /doc/OPEN
  {"Argument": "<path>.mgbx"}` opened another file in that window (`MIDAS GEN NX command complete`). A second GenNX
  instance started while one was running closed by itself after about three minutes.

## A 15,000-node shell model (LRMC M1, 2026-12-11)
`EXTERNAL PROJ/LMRC/First-Balfour-LMRC/tools/m1_midas.py` (writer `shell_mgt.py --mgtx` form, Gen NX 9.6.0 rows):
14,979 nodes, 13,516 `PLATE` (iSUB 3, LCAXIS 0), 1,140 `BEAM`, 276 `TRUSS`, 878 `*RIGIDLINK` slaves, 22 `*CONLOAD`
cases, `*SECT-SCALE`, `*PROJINFO`, 7-field `*CONSTRAINT` (`1110000`) imported in 15 s with
`{"message":"MIDAS GEN NX command complete"}`; `GET` read back every count (`RIGD` 852 masters). `*LOADCOMB` was
left out of the file and the 33 `GEN` combinations put by `/db/LCOM-GEN` in one `PUT` (negative factors fine).
`POST /doc/ANAL` took 25 s (84,595 equations) and saved the open `model.mgbx` beside the `.XOUT`.
- Whether `*SECT-SCALE` stored could not be read back: `/db/SSCL`, `SECT-SCALE`, `SCLF`, `STIF`, `SSFC`, `SSSF`, `SSCF`,
  `SECTSF`, `SCLFAC`, `SSF`, `SCALE`, `STFS`, `SSTF`, `SECT-STIFF`, `SSCALE` are all 404; `GET /db/SECT/<id>` shows no
  scale. The results matched OpenSees to within the scale's size, so it is unresolved, not disproved.
- `IMPORTMXT` with `--replace` over a 15,000-node model (a second import into the same window) worked three times in a row.

## Export (2026-12-11)
`POST /doc/EXPORTMXT {"Argument": "<path>.mgtx"}` writes the open model as MGT text (the counterpart of IMPORTMXT).
`POST /doc/SAVEAS {"Argument": "<path>"}` saves the **binary** `.mgbx` whatever extension the path has.

## MGT rows for a staged slab-on-girder model (LRMC span model, 2026-12-14)
Probed one block at a time (`/doc/NEW` + `IMPORTMXT`, counting the tables after each); writer `First-Balfour-LMRC/tools/nx_span.py`.
- ✅ `*SECT-GENERAL` — a general (polygon) value section: `SECT= iSEC, VALUE, NAME, CC, 0,0,0,0,0,0, YES, NO, GEN, YES, YES`,
  then `[STIFF1]` `A, Asy, Asz, Ixx, Iyy, Izz`, `[STIFF2]` `Cyp, Cym, Czp, Czm, Qyb, Qzb, PERI_OUT, PERI_IN, Cy, Cz`, `[STIFF3]`
  `Y1..Y4, Z1..Z4`, and `OPOLY=x1, y1, …` (coordinates from the bottom-left, continued on indented lines). Learnt by `PUT`ting the
  sections and `EXPORTMXT`.
- ❌ `*SECTION` rows of type `VALUE` (shape GEN, SB or H; `bBU` NO, YES or 0): the import answers "complete" and stores **nothing**
  (no node, no material). Use `*SECT-GENERAL`.
- ✅ `*THICKNESS` with an offset: `4, VALUE, 1, YES, 0.235, 0, YES, 1, 0.2425` (offset by value).
- ✅ `*GROUP` `NAME, , 1to5 9, 0` (no nodes); `*BNDR-GROUP` `NAME, 0`; `*LOAD-GROUP` `NAME`.
- ✅ `*RIGIDLINK` `master, 111111, slave slave …, GROUP`; `*ELASTICLINK` as in LINK.md; `*CONSTRAINT` `node, 1110000, GROUP`.
- ✅ `*STLDCASE` type `CS`; `*SELFWEIGHT` `0, 0, -1, LOADGROUP`; `*CONLOAD` `node, FX, FY, FZ, MX, MY, MZ, GROUP` (group empty in a
  static case); `*ELTEMPER` `elem, temp, GROUP` (empty group in a static case: `elem, -23.2, `).
- ❌ `*PRESSURE` with 15 fields: "Unknown Error", nothing stored. ✅ 16 fields:
  `elem, PRES, PLATE, FACE, LZ, 0, 0, 0, NO, -6.0, 0, 0, 0, 0, GROUP, 0`.
- ❌ `*STAGE` in the text: "[Error] Errors detected in Construction Stage Data.(Item:Load Incremental Steps for Material
  Nonlinear Analysis)", nothing stored. ✅ Stages by `/db/STAG` and `/db/STCT` after the import (STAGE.md); boundary groups
  activated after the first stage with `"POS": "DEFORMED"` (stored as given).
- ✅ `TRUSS` elements: `iEL, TRUSS, iMAT, iPRO, n1, n2, 0, 0`; `STEEL` user material `3, STEEL, A36, 0, 0, , C, NO, 0.02, 2, 2e+08, 0.3, 1.2e-05, 0, 0`.
- ❌ An element with the same node twice (two arm positions that round to one node) rejects the whole import with the element
  number. ❌ A support on a node that is a **slave of a rigid link**: the import and the stages store, then `/doc/ANAL` answers
  "[Error] Boundary Condition has not been defined." ✅ Support on a node of its own, joined by a short stiff beam.
- Reading: reactions of a combination of `CS` terms (`"CS-SUM(CB)"` = 1.0 × `Summation`) equal the self-weight plus every
  stage load; `TRUSSFORCE` reads the knee braces by combination.
