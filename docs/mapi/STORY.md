# STORY / RIGID DIAPHRAGM — `/db/STOR`

Building stories carry the **rigid floor diaphragm** that verify **D1** requires (and that
helps modal mass concentrate for **D2**).

**Status: solved (2026-12-04).** A story **cannot be created** through MAPI in this build, but
once it exists (created in the UI) a **full-record `PUT` updates it**, and stories **survive a
NODE/ELEM wipe-and-rebuild** (they are level-based, not node-based).

## Create (UI only)
`Structure → Story → Story Data → Auto Generate` (Gen NX 2026 groups stories under a *Module*,
here `Base`). In the auto-generate dialog move the non-floor levels (0.60 Y-support knuckle,
2.70 canopy) to *Unselected*, keep the real floors, Floor Diaphragm = *Consider*, OK, close the
Story Data dialog, then `GET /db/STOR` to confirm it committed. Result for JB Dumaguete:

| id | Story | Level (m) | Diaphragm |
|---|---|---|---|
| 1 | 1F | 0 | no |
| 2 | 2F | 3.45 | yes |
| 3 | Roof | 5.45 | yes |

## Read / update schema (read back from the UI-created stories)
```http
GET /db/STOR
PUT /db/STOR      # update only - send the FULL record
```
```json
{ "Assign": { "2": {
  "STORY_NAME": "2F", "STORY_LEVEL": 3.45, "bFLOOR_DIAPHRAGM": true,
  "WIND_FLOOR_WIDTH_X": 15.907, "WIND_FLOOR_WIDTH_Y": 21.585,
  "WIND_CENTER_X": 8.0425, "WIND_CENTER_Y": 12.95,
  "WIND_ECCENT_X": 2.38605, "WIND_ECCENT_Y": 3.852,
  "SEIS_ACC_ECCENT_X": 0.79535, "SEIS_ACC_ECCENT_Y": 1.284,
  "SEIS_INHERENT_ECCENT_X": 0, "SEIS_INHERENT_ECCENT_Y": 0,
  "SEIS_TORSIONAL_AMP_FACTOR_X": 1, "SEIS_TORSIONAL_AMP_FACTOR_Y": 1
} } }
```
All 15 fields must be present. Wind widths/centres and eccentricities are MIDAS-computed from
the model outline at creation — after a geometry change, regenerate in the UI rather than
hand-editing them.

## Error → working
| Attempt | Result |
|---|---|
| `PUT {"Assign":{"1":{}}}` (empty), or any partial record (`STORY_NAME`+`STORY_LEVEL`+`bFLOOR_DIAPHRAGM`, `NAME/LEVEL/HEIGHT`, `ITEMS:[…]`, `STORY_ITEMS`) | ❌ 200 + `{"error":{"message":"Wrong Field"}}`, nothing stored |
| `POST` same body | ❌ 201 + "Wrong Field" |
| `PUT {"Assign":{"2F":{…}}}` (keyed by name) | ❌ 200 `{"message":""}` — silent no-op |
| `PUT {"STOR":{…}}` (no `Assign`) | ❌ 400 "must have Assign object" |
| `POST /doc/STORYGEN \| GENSTORY \| AUTOSTORY` | ❌ 404 |
| UI: only touching *Structure Type* | ❌ flips `STYP.bALIGNBEAM` (display only), no story |
| UI: an earlier manual attempt that never committed (cause not identified) | ❌ `GET` still empty — always `GET /db/STOR` to confirm |
| UI: Auto Generate → keep real floors → OK → Close | ✅ 3 stories, D1 passes |
| `PUT` full 15-field record on an existing id | ✅ updates |

## Gotchas
- `build_loads.py` no longer probes `/db/STOR` (the old probes ended with `DELETE /db/STOR` on
  failure — that would wipe UI-created stories). It only prints the stories it finds.
- A planar rigid link in `/db/rigd` (DX, DY, RZ) also counts as a diaphragm for the checker, but
  D1 still needs stories.
- Field-name guesses that never worked (do not retry): `NAME`, `LEVEL`, `ELEV`, `iLEVEL`, `HEIGHT`,
  `FL_LEVEL`, `FL_HEIGHT`, `FLR_HEIGHT`, `bFDIAPHRAGM`, `bFDIA`, `bDIAPHRAGM`, `DIAPHRAGM`,
  `WINDX/WINDY`, `ECCX/ECCY`, `TONE_FLOOR`.

## "Check Changed Story Information" blocks the analysis (2026-12-14)

- After the model's levels change (here: every node at z = -2.1 and -1.9 deleted, then the bases moved from -0.6 to
  0), `POST /doc/ANAL` does not answer: Gen NX shows a modal dialog **"Check Changed Story Information"** ("Entered
  story data does not match to the current model", buttons Update Story Data / Continue / Cancel). Every API call
  times out behind it; the relay returns HTTP 502 after about 8 minutes.
- `PUT /db/STOR` with the right levels stores, and the dialog still comes: the "story changed" flag (`*STORY-CHANGED-INFO`
  in the MGT) is not cleared by the API. Closing the Story Data dialog without regenerating does not clear it either.
- **Working:** in the dialog, Update Story Data -> Auto Generate Story Data -> OK -> Close. The stories come back with
  the same names; the lowest one keeps "Do not consider" for the diaphragm. "Continue" runs that one analysis with the
  stored stories and leaves the flag set.
- Auto-generation recomputes the eccentricities from the plan as it is now (second floor: 0.835 m in X, was 0.795).
- To see the dialog without touching the window: enumerate the top-level windows of `GenNX.exe` and look for class
  `#32770` with a title (`scripts/rework/anal.py`). An untitled `#32770` during `/doc/ANAL` is the solver's own
  progress window; "Stop Steel Checking" is the code check's.
- **One new node is enough to bring the dialog back** (2026-12-14: a column base added at an existing level, z = 0).
  Changing sections does not.
- **Answering it without the desktop tool:** the dialog and the two behind it are plain Win32 dialogs with ordinary
  buttons. `scripts/rework/dlg.py` lists them and posts `BM_CLICK` to a button by its text:
  `dlg.py click "Check Changed Story Information" "Update Story Data ..."`, then
  `dlg.py click "Story Data" "Auto Generate Story Data..."`, `dlg.py click "Automatic Generation of Story Data" "OK"`
  (check first that the selected list holds the 3 levels: `LVM_GETITEMCOUNT` on list id 8186), and
  `dlg.py click "Story Data" "Close"`. The API answers again at once; then run `/doc/ANAL`. The MAPI link held.
