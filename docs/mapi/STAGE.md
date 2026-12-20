# Construction stages — `/db/STAG`, `/db/STCT`, `/db/BNGR`, `/db/LDGR` (Gen NX, probed 2026-12-11)

Gen NX exposes the construction-stage analysis through the API. Mapped on the live build for the LRMC M2 model
(`First-Balfour-LMRC/tools/m2_cs.py`): one model, the stages S2 → S3 → S4 activating element groups, the stage dead
loads as `CS` load cases in load groups, the S4 loads as ordinary static (post-stage) cases.

## What exists

| Collection | GET on an empty model | Meaning |
|---|---|---|
| `/db/STAG` | `{"message": ""}` | construction stages |
| `/db/STCT` | `{"message": ""}` | construction-stage analysis control |
| `/db/BNGR` | `{"message": ""}` | boundary groups |
| `/db/LDGR` | `{"message": ""}` | load groups |
| `/db/GRUP` | element/node groups (already used by `/view/CAPTURE`) | structure groups: `NAME`, `P_TYPE`, `N_LIST`, `E_LIST` |
| `/db/ACTL` | `{"message": ""}` | (exists; not probed) |
| `SGRP`, `BGRP`, `LGRP`, `CSAC`, `CSCT`, `STGR`, `CSAN`, `CSTG`, `CTRL`, `SACT`, `MSTG`, `CSLC` | **404** | not in this build |

## Schemas (error → working)

### `/db/BNGR`, `/db/LDGR`
`PUT {"Assign": {"1": {"NAME": "SUPPORTS"}}}` → stored; BNGR reads back with `"AUTOTYPE": 0`. Supports and rigid links
join a boundary group through their own records: `/db/CONS` items `{"ID", "GROUP_NAME", "CONSTRAINT"}`, `/db/RIGD`
items `{"ID", "GROUP_NAME", "DOF", "S_NODE"}`; nodal loads through `/db/CNLD` items `{"ID", "LCNAME", "GROUP_NAME", FX…MZ}`.
In the MGT text the same is the trailing `GROUP` column of `*CONSTRAINT`, `*RIGIDLINK` and `*CONLOAD` rows, with the
groups declared in `*BNDR-GROUP` (`NAME, AUTOTYPE`) and `*LOAD-GROUP` (`NAME`) blocks.

### `/db/STLD` type `CS`
`PUT {"Assign": {"99": {"NAME": "DC-SLAB", "TYPE": "CS", "DESC": "…"}}}` → stored as a construction-stage load case.

### `/db/STAG`
| PUT body | Result |
|---|---|
| `{}` or `{"NAME": "CS1"}` | HTTP 200 `{"error": {"message": "Wrong Field"}}` — nothing stored |
| `{"NAME": "CS1", "DURATION": 0}` | ✅ stored; reads back with `NO`, `bSV_RSLT false`, `bSV_STEP false`, `bLOAD_STEP false`, `ADD_STEP []` |
| + `"ACT_ELEM": [{"GRUP_NAME": "GIRDERS", "AGE": 0}, …]` | ✅ structure groups activated (names from `/db/GRUP`) |
| + `"ACT_BNGR": [{"BNGR_NAME": "SUPPORTS", "POS": "ORIGINAL"}]` | ✅ boundary groups activated |
| + `"ACT_LOAD": [{"LOAD_NAME": "LG-S2", "DAY": "FIRST"}]` | ✅ load groups activated |
| `"bSV_RSLT": true` | the stage's results are saved (needed to read them back) |

Keys from the manual (`[STAG] Define Construction Stage`): `DACT_ELEM [{GRUP_NAME, REDIST}]`, `DACT_BNGR [names]`,
`DACT_LOAD [{LOAD_NAME, DAY}]`, `ADD_STEP`, `bLOAD_STEP`, `INCRE_STEP`.

### `/db/STCT`
| PUT body | Result |
|---|---|
| `{}` | 200 `{"error": {"message": "Not Found Key"}}` |
| `{"bLAST_FINAL": true, "iINC_NLA": 0, "iNLA_TYPE": 1}` | ✅ stored (linear, accumulative, the last stage final); reads back with `CPFC "INTERNAL"`, `bEXT_REPL`, `bCALC_CSP`, `bITD`, `GROUP ""`, `bINC_TDE false` — **but the Gen NX window shows `[Error] DTO_STCT.1.FINAL_STAGE Invalid name.`**: pass `"FINAL_STAGE": "<last stage name>"` as well |

Other keys (manual `[STCT]`): `vEREC` / `EREC` / `vLCNAME` (erection-load cases, i.e. which cases count as "Erection Load"
rather than "Dead Load" in the CS results), `iLSTEP`, `iMAXITER`, `bINC_PDL`, `bINC_TDE`, `bSAVE_OCS`, `bCONV`/`bTRUSS`/`bBEAM`.

### `/db/LCOM-GEN` with a construction-stage term
`vCOMB` term `{"ANAL": "CS", "LCNAME": "Summation", "FACTOR": 1.25}` → ✅ stored; `"Dead Load"` ✅; `"Erection Load"` →
`{"error": {"message": "Unknown Error"}}` (no erection loads defined). Mixed with `ST` terms in the same combination.

## Text export
- `POST /doc/EXPORTMXT {"Argument": "<path>.mgtx"}` → ✅ writes the open model as MGT text (2 MB for 13k nodes); useful to
  learn the row forms Gen NX writes for a feature set up in the UI.
- `POST /doc/SAVEAS {"Argument": "<path>"}` → ✅ but writes the **binary** `.mgbx` whatever the extension (a `.mgtx` path got
  an `MGNX` binary).

## Reading the stage results (2026-12-11, LRMC M2, E–E)
- The analysis ran (`/doc/ANAL`, solver 13 s for 15k nodes) and a general combination with a `CS` term reads back as
  `"<NAME>(CB)"` in `/post/TABLE` (`TRUSSFORCE`, `HEAD ["Index", "Elem", "Load", "Force-I", "Force-J"]`): the knee
  brace of the end-block bracket gave −146.0 kN under EE1-VD-PX (1.25 × CS Summation + the S4 static terms) against
  −71.0 kN for a helper combination `CS-SUM` = 1.0 × `Summation` alone.
- ❌ The stage results by name answer `{"message": ""}` whatever the spelling: `LOAD_CASE_NAMES ["Summation(CS)"]`,
  `["Dead Load(CS)"]`, `["DC-SLAB(CS)"]`, `["DC-SLAB(ST)"]`, with `STAGE_STEP` `"S4-FINAL:001(last)"`, `"…(first)"`,
  `"S4-FINAL:001"`, `"S4-FINAL"`, `"1:001(last)"`, `"CS1:001(last)"`, `"Last Stage"` or none. **Working:** read the
  construction-stage part through general combinations of `CS` terms, which evaluate at the final stage; a static
  (post-stage) case reads as usual, e.g. `"DC-FINISH(ST)"`.
- **Splitting the stage sum by stage.** `STCT` takes an erection-load list:
  `"vEREC": [{"LTYPECC": "EL-S3", "EREC": "DC", "vLCNAME": ["DC-PARAPET"]}]` → ✅ stored and read back (the meaning of
  `LTYPECC` is not known; the record is accepted as given). With it the `CS` term `"Dead Load"` is the stage sum **without**
  the erection-load cases (the S2 case alone: 25.1 kN on the end-block brace against 71.0 for `"Summation"`), so the
  S3 part is `Summation − Dead Load`. The term `"Erection Load"` is still refused (`"Unknown Error"`), erection loads set
  or not, and one refused combination rejects the whole `LCOM-GEN` batch: PUT the combinations one by one.
- **Used for design (LRMC span model, 2026-12-14):** `vEREC` with the post-tensioning case alone, then the factored
  combinations take `{"ANAL": "CS", "LCNAME": "Dead Load"}` (the stage sum without the PT) and the service ones
  `"Summation"`. Checked on a rebuilt, analysed model: reactions = applied for every case, the members activated after
  the PT stage unchanged (brace forces equal to the run with PT), the girder shear at the bearing 1,411.5 kN against
  802.3 with 1.25 x PT in the combination.
- The `.XOUT` of the stage analysis lists `CONSTRUCTION STEP NO : n / 3  STAGE NO : n  STEP NO : 1` per stage (the file
  is written only when the model has a path: `SAVEAS` first, then `ANAL`; after `IMPORTMXT` the model is untitled).
- Adding combinations after the analysis does not clear the results (as for the Dumaguete model).

## Counts after a staged analysis list only the final stage's active members (LRMC casting run, 2026-12-14)
A model of 3,082 nodes and 3,335 elements analysed with the final stage at S2 (the new slab, base and stem never
activated): `GET /db/NODE` and `GET /db/ELEM` then answer **2,352** and **2,279**, the nodes and elements active in the
final stage. Do not identify an analysed staged model by its node count; compare a node's coordinates
(`GET /db/NODE/<id>`). Before the analysis the counts are the full model's. Writing the final stage by
`/db/STCT` `{"bLAST_FINAL": true, "FINAL_STAGE": "S2-CASTING"}` with only stages S1 and S2 defined works; the static cases
then act on the S2 structure, and loads must sit on nodes active there.

## A stage that only adds loads (LRMC post-tensioning, 2026-12-14)
`/db/STAG` with only `NAME`, `DURATION`, `bSV_RSLT` and `ACT_LOAD` (no `ACT_ELEM`, no `ACT_BNGR` keys) stores and
analyses: used for S0-DECK (the wet deck as loads on the bare girders between S0-GIRDER and the composite deck stage).
Leave an empty activation list out rather than sending `[]`.
