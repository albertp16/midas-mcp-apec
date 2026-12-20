# VIEW CAPTURE — `POST /view/CAPTURE`

Writes a picture of the model view to disk — report figures straight from MIDAS, without touching
the screen. Script: `scripts/capture_views.py` (plans with loads, isometric).

## Working request
```json
{ "Argument": {
  "SET_MODE": "pre", "SET_HIDDEN": false,
  "EXPORT_PATH": "C:\\...\\captures\\floor-2f.png", "WIDTH": 2400, "HEIGHT": 3000,
  "ACTIVE": { "ACTIVE_MODE": "Active", "N_LIST": [/* nodes */], "E_LIST": [/* elements */] },
  "ANGLE": { "HORIZONTAL": 0, "VERTICAL": 90 },
  "DISPLAY": { "LOAD": { "CASE_SELECTION": { "TYPE": "ST", "NAME": "SDL" },
                         "LOAD_VALUE": { "FORMAT": "Fixed", "PLACE": 2 },
                         "BEAM_LOAD": true, "NODAL_LOAD": true } },
  "ZOOM_LEVEL": 145,
  "BGCOLOR_TOP": { "R": 255, "G": 255, "B": 255 }, "BGCOLOR_BOTTOM": { "R": 255, "G": 255, "B": 255 }
} }
```
- `ANGLE` 0 / 90 = plan (X right, Y up); 30 / 25 = isometric. `SET_HIDDEN true` = section shapes.
- `DISPLAY.LOAD` switches: `NODAL_LOAD`, `BEAM_LOAD`, `FLOOR_LOAD` (the converted beam loads),
  `FLOOR_LOAD_NAME` (panel outline, `(id)-TYPE(One)` label and one-way span arrows), `FLOOR_LOAD_AREA`.
  Other groups: `NODE`, `ELEMENT`, `PROPERTY`, `BOUNDARY` (JSON manual, "Display").
- Success: `{"message":"MIDAS GEN NX command complete"}` and the file exists.

## Error → working
| Attempt | Result |
|---|---|
| `ZOOM_LEVEL`, `BGCOLOR_*` **inside** `DISPLAY` (as the manual's example shows) | ❌ ignored: grey background, zoom fit |
| `ZOOM_LEVEL`, `BGCOLOR_*` at the **top level** of `Argument` | ✅ |
| `ZOOM_LEVEL 190` | ❌ far too close — the scale is exponential, **+10 ≈ ×1.22** (100 = fit) |
| `ZOOM_LEVEL 140–145` for a plan in a portrait frame | ✅ fills the frame |
| Floor loads with `LOAD_VALUE` + `FLOOR_LOAD` (79 strips) | ❌ end labels of adjoining segments overprint ("-1.97" on "-1.76") |
| `FLOOR_LOAD_NAME` only, no `LOAD_VALUE`, 2400 × 3000 px | ✅ legible: one label per panel |
| `FLOOR_LOAD_NAME` with `CASE_SELECTION` = SDL | ❌ the `S2-STOR` panels are not drawn (LLS shows only them; DL shows all) — display only, the loads are applied |
| `FLOOR_LOAD_NAME` with **no** `CASE_SELECTION` | ✅ all panels |
| `/db/CO_F` colours per floor load type, then `FLOOR_LOAD_AREA` | ❌ the capture keeps one fill colour |
| Tables right after a `"pre"` capture | ❌ `error creating utbl (ex PostMode …)` — MIDAS is left in pre mode |
| One last capture with `SET_MODE "post"` | ✅ back in post mode, results intact (`restore()`) |

## Gotchas
- **Label text is a fixed pixel size.** Choose `WIDTH` for the printed width, about 125 px per cm:
  2400 px for a full-width plan, 1300 px for a half-width one. Bigger pictures print smaller labels.
- Overprinted labels can read as a different number. Before using a picture with values, check
  the loads behind it (`GET /db/BMLD`): that is how the smeared parapet loads were caught.
- A capture changes what the open MIDAS window shows (active set, angle, display). `restore()`
  puts back the whole model in an isometric view.
- `/view/CAPTURE` cannot capture dialogs (RS function plots etc.); "Dialog Capture" covers fibre
  sections only.

## Do not use `open_application` to raise MIDAS
The desktop tool's "open application" **started a second and a third Gen NX** (empty Start Page)
instead of raising the running one. The API stays bound to the first instance; the extras were
closed. To bring the model window forward, activate the existing window by its process.

## Beam diagrams in a capture — `POST /view/RESULTGRAPHIC` then `CAPTURE` in `post` mode (LRMC M1, 2026-12-11)
The MIDAS support pages that document this endpoint refuse automated fetches (403), so the schema below
was mapped against the live build: **a known key with a wrong value type answers `"second query is
wrong"`, an unknown key is accepted silently** (`"FOO": 1` → `command complete`) — send wrong types
to find the keys, never trust a 200 alone. Script: `First-Balfour-LMRC/tools/m1_capture.py`.

```json
{ "Argument": { "CURRENT_MODE": "Beam Diagrams",
                "LOAD_CASE_COMB": { "TYPE": "CB", "NAME": "EE1-VD-PX" },
                "COMPONENTS": { "COMP": "My" } } }
```
then `POST /view/CAPTURE` with `"SET_MODE": "post"`, the `ACTIVE` set of the members wanted and
`"DISPLAY": {}` — the capture draws the diagram that the last `RESULTGRAPHIC` set up (a `pre`
capture draws the model only). The diagram is auto-scaled, filled, without values or legend.

| Attempt | Result |
|---|---|
| `GET /view/RESULTGRAPHIC` | ❌ `"error status"` — POST only |
| `LOAD_CASE_COMBINATION` / `LOAD_CASE` `{TYPE, NAME}` | ❌ `"Empty Load Case Type"` |
| `LOAD_CASE_COMB: {"TYPE": "CB", "NAME": ...}` (`"ST"` for a case) | ✅ |
| `COMPONENT: "Torsion"` (singular), `OPT_DISPLAY_OPTIONS`, `PART`, `SCALE` at top level | accepted, **ignored** (unknown keys) |
| `COMPONENTS: "Torsion"`, `["Torsion"]` | ❌ wrong type — it is an object |
| `COMPONENTS: {"COMP": "Torsion" / "Moment-y" / "Axial"}` | ❌ `"second query is wrong"` |
| `COMPONENTS: {"COMP": "Mx"}` (`Fx Fy Fz Mx My Mz`; Mx = torsion) | ✅ |
| G4 **with the brackets and diaphragms** in `ACTIVE`: `Mx` and `Fz` drew nothing, `My` drew | ❌ the auto-scale follows the active set — **activate the member alone** for its Mx / Fz diagram ✅ |
| `COMPONENTS: {"PART": "PartI" / "I" / "Max" / "All" ...}` | ❌ `"It's failed, Get Part From String"` — key exists, value grammar unknown |
| `TYPE_OF_DISPLAY: {CONTOUR, VALUES, LEGEND, UNDEFORMED, DEFORM, MIRRORED, CUTTING_DIAGRAM}` | each must be an **object** (`true`/`false` rejected); inner keys see below |
| `DISPLAY_OPTIONS: {"FILL": "Solid", "SCALE": 3.0}` | ✅ diagram three times taller (auto-scale × SCALE); `FILL` strings all pass, effect not checked |
| `TYPE_OF_DISPLAY: {"VALUES": {"OPT_CHECK": true}, "LEGEND": {"OPT_CHECK": true}}` | draws the MIDAS legend panel (program name, CBMAX, element ids of MAX/MIN, unit, date) in the picture and **no legible value labels** — not for a report figure |
| An elevation of one beam: `ANGLE {"HORIZONTAL": 90, "VERTICAL": 0}` | ✅ looks along −X (+Y to the left); a 27 m beam fills 1324 of 2400 px at `ZOOM_LEVEL` 110 |
| `OPTIONS: {"VALUES": {…}}` | an object key exists here too |

Every capture with an `ACTIVE` list leaves a `GRUP` entry `TEMP_DATA : Active n` behind — filter
them when reading the element groups.

### Results screens in the house style (legend panel, contour) — more of `/view/RESULTGRAPHIC`
| Key | Finding |
|---|---|
| `CURRENT_MODE` | `"Beam Diagrams"`, `"Beam Stresses"`, `"Beam Forces/Moments"`, `"Displacement Contour"`, `"Deformed Shape"`, `"Plate Forces/Moments"`, `"Reaction Forces/Moments"`, `"Truss Forces"` are modes; `"Beam Stresses(PSC)"` → `"Invalid Current Mode"`; any other string → `"second query is wrong"` |
| `"Can not find load case."` for a valid name | the model is **empty** (someone closed it in the UI) — `GET /db/NODE` answers `{"message": ""}`; re-import |
| `COMPONENTS.COMP` in `Beam Stresses` | `Combined`, `Sax`, `Sby`, `Sbz` (the GUI's Cb1…Cb4 names are rejected) |
| `TYPE_OF_DISPLAY.LEGEND: {"OPT_CHECK": true, "POSITION": "Right"}` | ✅ the post-processor legend panel (program name, mode, component, colour scale, CBMAX, MAX/MIN element ids, UNIT, DATE, view direction) at the right, as a GUI screen; `"Left"` also works but leaves a **black band** beside the panel; `Top`/`Bottom`/numbers rejected |
| `TYPE_OF_DISPLAY.CONTOUR: {"OPT_CHECK": true}` | ✅ the diagram coloured by value with the colour scale in the legend |
| `Beam Stresses` + `SET_HIDDEN false` | the stress is a thin coloured line along the member — illegible; capture with `SET_HIDDEN true` for a coloured section |
| `Beam Stresses` `COMP "Combined"` legend | ❌ its maximum (5.37e4 kN/m² on G4) is **10× the Beam Stress table's `Cb(min/max)`** (5.28e3) — unexplained; `Sbz` matches the table's `Bend(+z)` exactly → use `Sbz` |
| `Beam Stresses` + `SET_HIDDEN true` | ✅ the section shape coloured by the stress, the end blocks included |
| `Beam Stresses` `COMP "Combined"` on the LRMC span model (2026-12-14) | ✅ **equals the Beam Stress table's `Cb(min/max)`**, the corner of Cb1…Cb4 with the largest magnitude (Type V part −9.32 / −6.58 MPa in both, CS-SUM, E–E): use it for a fibre-stress screen. Leave short disturbed members out of `ACTIVE` (the dapped nibs gave −15.0 MPa and set the scale) |

**A results screen right after a model-view capture draws no diagram.** A `"pre"` capture (a model view) leaves midas in
pre mode; `POST /view/RESULTGRAPHIC` then answers 200 `command complete` but the following `"post"` capture shows only the
wireframe (D1–D1 screens, 2026-12-11). Working: a throw-away `"post"` capture first (the `restore()` of `m1_capture.py`),
then RESULTGRAPHIC, then the `"post"` capture. Also: the model-view zoom that fits one section does not fit another
(D1–D1 at the E–E zoom touched the frame top and bottom) — the capture tool now lowers `ZOOM_LEVEL` by 12 % and
recaptures while the drawn content touches the frame.

**`EXPORT_PATH` comes back in lower case.** `POST /view/CAPTURE` with `EXPORT_PATH ...\lrmc_m1_D1-D2_g4.png` wrote
`lrmc_m1_d1-d2_g4.png` (2026-12-11); Windows does not care, a case-sensitive build (Overleaf) does. Rename the file to the
intended name after the capture (`m1_capture.py` does, through a temporary name).

**`CURRENT_MODE "Truss Forces"` takes no `COMPONENTS`** (2026-12-11): with `{"COMP": "Fx"}` (or `Axial`, `Force`, `N`,
`FX`, `Sx`, `""`, …) it answers `"second query is wrong"`; without the `COMPONENTS` key, or with `COMPONENTS: {}`, →
✅ `"command complete"` (the truss result is the axial force alone). `"Truss Stresses"` + `COMP Sx`/`Sax` → ❌ (its
component is not mapped). A capture after a refused `RESULTGRAPHIC` drew the bare model, and the `"post"` capture
after two such refusals **hung Gen NX** (no API answer for 10 minutes; restarted, the open model lost: re-import) —
`m1_capture.py` now skips the capture when the display call answers an error.

**A capture can repeat the previous active set** (2026-12-11, LRMC M2, D1–D1): right after `IMPORTMXT` + `ANAL` in a freshly
started Gen NX, the first model-view capture with a new `ACTIVE` list came out byte-identical to the picture of the
previous (smaller) active set; the same call a few minutes later drew the right set. Compare the files (md5) when two
views of one session should differ, and recapture.
- 2026-12-11: the first model-view capture of a process after another process's post-mode captures drew the previous active set (a whole deck slice instead of one bracket, byte-identical files for two different ACTIVE sets). `m1_capture.py` now captures every model view twice and keeps the second.
- 2026-12-11 (LRMC M6, D1–D1): a `RESULTGRAPHIC` + post-mode `CAPTURE` right after a hidden-line model capture of a small active set answered nothing (read timeout after 120 s) and Gen NX stayed hung: every later call, even `GET /db/UNIT`, timed out while the process lived. Restart Gen NX (`/doc/NEW`, push again) and capture again; the same sequence had worked for E–E a few minutes earlier.
- 2026-12-14 (LRMC span model, `First-Balfour-LMRC/tools/nx_results.py`): **a throw-away `"post"` capture of the same
  `ACTIVE` set right before `RESULTGRAPHIC` gives each screen its own legend scale**, also after a model reopen in the same
  process: braces −60.1…−132.7 kN, arms −12.0 kNm, G4 torsion ±490 kNm and G4 stresses, D1–D1 and E–E, every legend equal
  to the table extremes. The scale carry-over of the next entry came from skipping that capture between results screens.
- 2026-12-11 (LRMC M6): **the legend scale of a beam-diagram capture is the one of the previous display in that Gen NX process**: the arms alone (±33 kNm) came out on the deck model's ±1,600 kNm scale after a full-frame display earlier in the same process, even across an `IMPORTMXT` of another model. A fresh process (restart, `/doc/NEW`, push, display, capture) gives the active set's own scale.
- 2026-12-11 (LRMC M3): a plate-stress diagram through `RESULTGRAPHIC` (`"Plate Stresses"`, component `"Sig-EFF"`, the
  beam-diagram argument otherwise) is refused with `{"error":{"message":"MIDAS GEN NX second query is wrong"}}`; the
  capture tool skips the view. The plate stresses were read from the `Plate Stress(Local)` table instead
  (`docs/mapi/ANALYSIS.md`); the plate-stress display's argument is still unknown.

### Nodal loads of a case in a model view — `DISPLAY.LOAD` (LRMC loading-data sheets, 2026-12-11)
`"DISPLAY": {"LOAD": {"CASE_SELECTION": {"TYPE": "ST", "NAME": "DC-SLAB"}, "NODAL_LOAD": true}}` in a `"pre"` capture draws
the case's nodal loads on the active set. `TYPE` is `"ST"` for **every** static case, a construction-stage case (`STLD`
type `CS`) included: `"CS"` or `"C"` answers 200 `{"error":{"message":"MIDAS GEN NXCan not find load case."}}` and writes
no file (the same message a valid name gets from an empty model). Script: `First-Balfour-LMRC/tools/m1_capture.py --task loads`.
- 2026-12-12 (LRMC M7): **plate moments are accepted but drawn empty.** `RESULTGRAPHIC` with `CURRENT_MODE "Plate Forces/Moments"`,
  `COMPONENTS {"COMP": "Mxx"}` answers `command complete`; the `"post"` capture shows the legend (`PLATE FORCE`, `MOMENT-Mxx`,
  `MAX : None`, all zeros) and the bare mesh. The same with `CB` and `ST`, hidden line on and off. The values are in
  `/post/TABLE` `"Plate Force(Unit Length:Local)"` / `PLATEFORCEUL` (HEAD … Fxx Fyy Fxy … Mxx Myy Mxy … Vxx Vyy; `Cent` + nodes).
  What draws: beam diagrams. A joint modelled with short stiff beams across its width shows its forces as their `My` / `Fz`.
- The legend panel touches the frame top and bottom, so a "does the content touch the frame" test must leave it out
  (about 10 % of a 1600 px frame, 18 % of 1000 px), or the zoom is lowered for nothing.

### Rigid links in a model view — `DISPLAY.BOUNDARY.RIGID_LINK` (LRMC span model, 2026-12-14)
`"DISPLAY": {"BOUNDARY": {"RIGID_LINK": true}}` in a `"pre"` capture draws each rigid link of the active set as a green line
from the master node (a hexagon) to its slaves; it shows over the section shapes too (`SET_HIDDEN true`). Keys found by
sending a string (a known key answers `"second query is wrong"`, an unknown one `command complete`):

| `DISPLAY.BOUNDARY` key | Result |
|---|---|
| `BOUNDARY: 1` | ❌ wrong type: `BOUNDARY` is an object |
| `RIGID_LINK`, `ELASTIC_LINK`, `SUPPORT` | known keys |
| `RIGIDLINK`, `RIGID`, `RIGID_LINKS`, `ELASTICLINK`, `SUPPORTS`, `BEAM_END_RELEASE` | unknown (accepted, ignored) |
| `RIGID_LINK: {"OPT_CHECK": true}` | ❌ `"second query is wrong"` |
| `RIGID_LINK: true` | ✅ |

Script: `First-Balfour-LMRC/tools/nx_capture.py --views links_section,links_3d`.
