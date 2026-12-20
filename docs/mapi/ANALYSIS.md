# ANALYSIS & RESULTS — `/doc/ANAL`, `/post/TABLE`

## Run analysis
```http
POST /doc/ANAL
```
```json
{}
```
Success body: `{"message": "MIDAS GEN NX command complete"}`.
A failure returns an error envelope (`{"error":{"message": "..."}}`) or an app-level
`{"message":"error status"}` — treat a body whose only key is `message` with an error word
as failure.

Writes the text output log to the model's `.XOUT` (e.g.
`…/Midas/dumagette.XOUT`) with: total weight & C.G., equation stats, **eigenvalue results**
(`MODAL PARTICIPATION MASSES (PERCENT)` — the `SUM` columns feed verify D2), and timing.
The `.XOUT` is the fastest way to read modal mass and spot the eigenvalue convergence
warning.

## Read results
```http
POST /post/TABLE
```
Reactions (sum FZ of a case = that case's total vertical load):
```json
{ "Argument": {
  "TABLE_NAME": "Reaction(Global)", "TABLE_TYPE": "REACTIONG",
  "UNIT": {"FORCE":"kN","DIST":"m"},
  "STYLES": {"FORMAT":"Fixed","PLACE":2},
  "COMPONENTS": ["Node","Load","FX","FY","FZ","MX","MY","MZ","Mb"],
  "NODE_ELEMS": {"KEYS": [<base node ids>]},
  "LOAD_CASE_NAMES": ["DL(ST)"]
} }
```
- Load-case naming for static: `"<Name>(ST)"`.
- Displacements (verified):
```json
{ "Argument": { "TABLE_NAME": "Displacement(Global)", "TABLE_TYPE": "DISPLACEMENTG",
  "UNIT": {"FORCE":"kN","DIST":"mm"}, "STYLES": {"FORMAT":"Fixed","PLACE":4},
  "COMPONENTS": ["Node","Load","DX","DY","DZ","RX","RY","RZ"],
  "NODE_ELEMS": {"KEYS": [9902]}, "LOAD_CASE_NAMES": ["TBETA(ST)"] } }
```
  → `{"Displacement(Global)":{"HEAD":[...],"DATA":[["1","9902","TBETA","1.0419",...]]}}`
- Beam forces: `"BEAMFORCE"`.

## Error → working
- ✅ `POST /doc/ANAL {}` works.
- ❌ `TABLE_TYPE "VIBRATIONMODE"` → `"error creating utbl"`. Prefer reading modal mass from
  the `.XOUT`, or verify via `apec-mcp-verify` D2.

## Gotchas
- **Re-pull the `apec-mcp-verify` snapshot after every model change** (`pull_snapshot
  source="midas"`) — it is cached; checks run against the snapshot, not live MIDAS.
- Editing the model clears results; re-run `/doc/ANAL` before reading results again.

## More tables that work (2026-12-04)
| `TABLE_TYPE` | Arguments | Returns |
|---|---|---|
| `REACTIONG` with `"LOAD_CASE_NAMES": ["RSX(RS)"]` | base node keys | response-spectrum reactions; Σ FX = base shear |
| `BEAMFORCE` + `"PARTS": ["PartI","PartJ"]` | element keys | `Shear-z` at both ends: the difference is the distributed load an element carries |
| `STORY_MASS` | none (`LOAD_CASE_NAMES` ignored) | story, level, X/Y mass (kN·s²/m), rotational mass, centre of mass. Nodes off the story levels (canopy) are **not** counted |
| `EIGENVALUEMODE` (no other argument) | — | `SUB_TABLES`: periods, modal participation masses (%) and (mass) — what `apec-mcp-verify` reads |

Not found: `STORYSHEAR`, `STORY_SHEAR`, `STORYDRIFT`, `STORYMASS`, `MODALMASS` → "error creating utbl".
The JSON manual lists the story tables under "Story Result Table".

## Results disappear — two causes
1. **A model `PUT` after the analysis** (even `/db/SPLC` with the same values) clears the results:
   the verify snapshot then shows `modes: 0`, and M2 / D2 turn *unverifiable*. Do every edit first,
   analyze last, and make scripts skip no-op writes.
2. **A `"pre"` view capture** leaves MIDAS in pre-processing mode: tables answer
   `error creating utbl (ex PostMode …)` though the results are still there. One capture with
   `SET_MODE "post"` brings them back (`docs/mapi/VIEW.md`).

## Member forces for design (JB Sta. Cruz, 2026-12-10)
- `BEAMFORCE` gives five points per element: parts `I[<node>]`, `1/4`, `2/4`, `3/4`, `J[<node>]`; HEAD
  `Index, Elem, Load, Part, Axial, Shear-y, Shear-z, Torsion, Moment-y, Moment-z`. Axial is tension-positive; a positive
  beam Moment-y is sagging.
- Case names: static `DL(ST)`, spectrum `RX(RS)`, a concrete design combination `U01(CBC)`. `U01(CB)`,
  `U01(CBC:max)`, `U01(CBC:min)` and the bare name all return `{"message": ""}` (nothing).
- A combination with spectrum terms (`U12(CBC)`) comes back as ONE set of unsigned values (D + |E|): the D - |E| side
  is not there. For design, pull the basic cases and combine them yourself with +/- on the spectrum terms
  (`JB STA CRUZ DAVAO/03_Structural/midas_model/pull_design_forces.py`).
- Columns of a vertical element: at `ANGLE` 0 the section's H (local z) lies along global X, at 90 along global Y.
- Design inputs exist as collections (GET works, empty until set): `DCON`, `DSTL`, `DCTL`, `MATD` (concrete
  design strengths, rebar code), `REBC`, `REBR`, `KFAC`, `LENG`, `ULCT`. Their write schemas and how to start the RC
  design run through the API are not yet known.

## Beam stresses and GEN combinations (LRMC M1, 2026-12-11)
- `TABLE_TYPE "BEAMSTRESS"`, `TABLE_NAME "Beam Stress"` works. HEAD: `Index, Elem, Load, Part, Axial, Shear-y, Shear-z,
  Bend(+y), Bend(-y), Bend(+z), Bend(-z), Cb(min/max), Cb1(-y+z), Cb2(+y+z), Cb3(+y-z), Cb4(-y-z)`; stress in
  FORCE/DIST² (kN, m → kPa), compression negative; `Cb1..Cb4` the combined axial + bending stress at the four section
  corners (+z the top for a horizontal beam). Without `COMPONENTS` it returns the same columns. `"PARTS": ["PartI","PartJ"]`
  limits it to the two ends. `BEAMSTRESS7DOF` returns `{"message": ""}` (no warping).
- A general (`KIND "GEN"`) combination reads back as `"<NAME>(CB)"` in `LOAD_CASE_NAMES`, e.g. `EE1-VD-PX(CB)`;
  static cases `"<NAME>(ST)"`.
- Beam `Torsion`, `Shear-z` and `Moment-y` of an imported shell + beam model agreed with the same model in OpenSees
  (elasticBeamColumn, rigid links, ShellMITC4) within 2–8 % on the governing cases; midas gives the internal force, so
  torsion and shear carry the opposite sign to OpenSees `localForce` (the end force). `EXTERNAL PROJ/LMRC/
  First-Balfour-LMRC/tools/m1_midas.py`.

## Connection drops (2026-12-11)

- A network outage while a script runs shows as `URLError getaddrinfo failed` on every call. Once the network is
  back, `GET /db/NODE` answers **404 `{"error":{"message":"client does not exist"}}`** although Gen NX is still
  running: its API client has dropped off the relay and does not reconnect by itself. Working: close Gen NX and
  start it again (`Start-Process GenNX.exe`); the API answers about 10 s after the start (first
  "The project is not opened" on every call, and it stays so: a freshly started Gen NX has no project open and
  `IMPORTMXT` answers the same). **`POST /doc/NEW {}`** opens a new empty project (`{"message":"MIDAS GEN NX command
  complete"}`; `GET /db/UNIT` then answers the record), after which the import works. Push the model again — the
  open, analysed model is lost with the restart.
- `http.client.RemoteDisconnected` on one call is the same outage starting; retry after the network is back.

### Long analyses through the relay (2026-12-11, LRMC M3)
- `POST /doc/ANAL` on a 16k-node model with 140 compression-only links came back after ~5 min as **HTTP 502
  `502 Proxy Error … Error reading from remote server`** (an HTML page, not JSON): the relay gave up, Gen NX kept
  analysing. Every call meanwhile times out (`GET /db/UNIT` included). Poll `GET /db/UNIT` every 20 s until it
  answers 200 (`tools/m3_local.py wait_api`): here after ~12 min from the request; the results were there.
- Compression-only / tension-only elastic links make every static case iterative: budget several times the
  linear run time. The `/post/TABLE` reads after it are normal speed.
- "Plate Stress(Local)" (`PLATESTRESSL`) is the plate stress table: HEAD `Elem, Load, Node, Part, Sig-xx, Sig-yy,
  Sig-xy, Sig-Max, Sig-Min, Angle, Sig-EFF, Max-Shear` repeated for the two faces (Top / Bot). "Plate Stress" /
  `PLATESTRESS` → "error creating utbl". "Displacement(Global)" / `DISPLACEMENTG` works (`DX…RZ`); plain
  "Displacement" does not.
- **Gen NX crashed during a 39-min solve (2026-12-11, 20:51; Windows Error Reporting: `GenNX.exe 25.11.6.1001`, faulting module
  `cpprest141_2_10.dll`, exception `0x80000003`)**: the REST layer, not the solver. The solve (25k nodes, 1,741 elastic links,
  1,540 of them compression-only, 24 static cases + 3 construction stages) was being polled with `GET /db/UNIT` every 20 s at
  60 s timeouts — about a hundred requests left dangling on a server that answers nothing while it solves. An earlier 12-min
  solve polled the same way survived. After the crash the API answered at once from a **fresh instance with an empty
  project** (all `/db/*` collections `{"message": ""}`, no results): the model and the results were gone. Now: after the
  `/doc/ANAL` 502, stay silent for the expected solve time (`--settle`), then one 15 s request a minute; and carry only
  the load cases the read combinations need (every compression-only link makes each case iterative).

### Gen NX crash after an accessibility read of its window (LRMC M3, 2026-12-11)
`GenNX.exe 25.11.6.1001` died with `0xc0000005` (ntdll) then `0xc000041d` about 15 minutes after the desktop tool had read
its Analysis Message window (app_screenshot, scroll, zoom), during plain `GET /db/CNLD` (13,932 records) and `GET /db/ELEM`
(25,778) — the same exception codes as the two import crashes of 2026-12-10 after such reads. Every call then answers
HTTP 404 `{"error":{"message":"client does not exist"}}` and `tasklist` shows no GenNX. **Never read the Gen NX window with
accessibility tools while MAPI is in use.** The solver's messages are in the project's `.XOUT` (next to the `.mgbx`): the
per-case `ITERATION NO. / DISPLACEMENT ERROR NORM / CONVERGENCE TOLERANCE` lines and any `WARNING`. Recovery:
`Start-Process GenNX.exe '"<project>.mgbx"'` (the last auto-save, here 4 minutes old), the API reconnects by itself.

### One Gen NX instance only (2026-12-14)
- The MAPI link dropped (`client does not exist`) about 10 minutes after two dialogs of the running instance had been
  read and clicked through the desktop tool. A second instance started on a copy of the file took the link at once
  (`Start-Process GenNX.exe '"<file>.mgbx"'`; check which one answers: `POST /doc/SAVE`, then look at which file's
  time changed).
- **Two instances share one licence session.** When the first was closed, the second showed "[Error] Failed to
  disconnect the work session ..." and lost the link too. Close the dead instance first, then start the new one.
- `POST /post/STEELCODECHECK` stalled twice (no answer in 4 minutes, no dialog, API alive afterwards) when it came
  straight after the large `/post/TABLE` reads; run again by itself it answered in 5 to 60 s (`scripts/rework/scc_watch.py`).
