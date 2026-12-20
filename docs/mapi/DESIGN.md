# Design module through MAPI (Gen NX)

## Steel code check: `POST /post/STEELCODECHECK` (working, 2026-12-14)

MIDAS's own steel code check runs through the API on the analysed model, with the design code, combinations
and parameters already in it.

```
POST /post/STEELCODECHECK
{"Argument": {}}
```

Answer (about 85 s for 206 members, 111 strength + 100 service combinations; a repeat call on unchanged results
returns in about 5 s):

```json
{"vSECT": [{"SECT": 1, "RAT": 0.996, "SLN": 0.71, "DEF": -0.0259, "DEFA": 0.0312}, ...],
 "vELEM": [{"ELEM": 2586, "RAT": 0.92, "SLN": 0.11, "DEF": -0.0371, "DEFA": 0.0516}, ...]}
```

- `RAT` combined strength ratio, `SLN` slenderness ratio (KL/r over the limit), `DEF` / `DEFA` deflection and its
  allowable, in the model's length unit (m).
- `vELEM` has **one record per design member** (`/db/MEMB`), on one of its elements, and the ratio is the member's
  governing one, not that element's. An element in no member gets its own record. `vSECT` is the worst by section.

Error → working:

| Tried | Answer |
|---|---|
| `GET /post/STEELCODECHECK` | 404 |
| `POST /post/STEELCODECHECK` with `{}` | 200 `{"message": "error status"}` |
| `POST /design/STEELCODECHECK` | 200 `{"message": "error status"}` (not the route) |
| `POST /post/STEELCODECHECK` with `{"Argument": {}}` | the result |

Without analysis results the call answers `error status`; results are there after `/doc/OPEN` of a file saved
analysed. The check changes nothing in the model.

What the check reads (JB Dumaguete REV-J3 family):

- `/db/DSTL` → `{"1": {"DGNCODE": "AISC(14th)-LRFD10"}}`; combinations from `/db/LCOM-STEEL` (`ACTIVE` `STRENGTH` for
  the ratio, `SERVICE` for the deflection).
- `/db/LENG` → unbraced lengths by element: `{"LY": 0, "LZ": 0, "LB": 1.95, "bNOTUSE": false, "bAUTOCALC": false,
  "LT": 0}`. **An element with no `LENG` record is checked with its own element length as `Lb`.** Compared against
  an outside AISC 360 screen (Cb = 1) on the 22 multi-element members without a record where the two readings differ:
  20 agree with "element length" within 0.04, none with "member length", 2 with neither (MIDAS lower: M50, M71). So a
  girder split by the beams framing into it is taken as braced at every one of them. Where that is not so, give `LB`
  in `/db/LENG`. In scheme E 99 of the 165 beam members have no record.
- Beam deflection allowable: span / 192 here (`*DGN-SERV-PARAM` in the MGT). **Column "deflection"** is the relative
  lateral displacement of the column's two ends against height / 300, under the service combinations, the seismic
  ones included (`D + 0.714 EXPE + 0.214 EYPE` governed). It is a default sway allowance, not the NSCP drift check.
- `/db/KFAC`, `/db/ULCT`, `/db/MBTP` are empty in that model.

Script: `scripts/rework/midas_scc.py <tag>` (runs the check, prints the worst by section, the members over 1.0, the
slenderness and deflection flags; keeps the raw answer as `rework/scc_<tag>.json`).

Other routes the online manual lists, not tried: `/post/BEAMDESIGNFORCES`, `/post/COLUMNDESIGNFORCES`,
`/post/BRACEDESIGNFORCES`, "Steel Design Code", "RC Design Code".
Manual: <https://support.midasuser.com/hc/ko/articles/44662732910233-Steel-Code-Check>

## What answers under `/db` (probed 2026-12-11, LRMC M6)

`GET /db/<name>`:

| Name | Answer | Reading |
|---|---|---|
| `DSTL` | `200 {"message": ""}` when nothing is set | the steel design code (see above for a filled one) |
| `DCON` | `200 {"message": ""}` | the RC design code (Civil manual: `[DCON] RC Design Code`) |
| `KFAC` | `200 {"message": ""}` | exists: effective length factors (K) by member |
| `MEMB` | `200 {"message": ""}` | design members (see MEMBER.md) |
| `STLD-CODE`, `SDCD`, `DGNS`, `DGN`, `STEEL-DESIGN`, `DSGN`, `CODE`, `DCODE`, `STLDGN`, `SDGN`, `DGN-SECT`, `UNBL`, `LLEN` | `404` | not endpoints |

On 2026-12-11 no run command for a code check was known, and the working path was to read the member forces
(`/post/TABLE` BEAMFORCE / TRUSSFORCE) and check outside (LRMC `tools/m6_check.py`, AISC 360-16 LRFD). That still
serves as the independent check; the run command is the one above.
