# RESPONSE SPECTRUM — `/db/SPFC` (functions) + `/db/SPLC` (load cases)

Both write through the API first try. Script: `scripts/seismic_loads.py` (functions + cases),
`scripts/rs_scale.py` (scale to the static base shear).

## 1. Function, user type — `/db/SPFC`
```json
{ "Assign": { "1": {
  "NAME": "NSCP2015-DBE", "iTYPE": 1, "iMETHOD": 0, "SCALE": 1, "GRAV": 9.806, "DRATIO": 0.05,
  "DESC": "NSCP 2015 Fig.208-3: Ca=0.572, Cv=1.024", "STR": { "SPEC_CODE": "USER" },
  "aFUNC": [ { "PERIOD": 0, "VALUE": 0.572 }, { "PERIOD": 0.1432, "VALUE": 1.43 }, { "PERIOD": 1.0, "VALUE": 1.024 } ]
} } }
```
- `iTYPE` 1 normalized acceleration (g; needs `GRAV`) · 2 acceleration · 3 velocity · 4 displacement.
- `iMETHOD` 0 scale factor · 1 maximum value. `aFUNC` = `[{PERIOD s, VALUE}]`.
- NSCP 2015 Fig. 208-3: `Sa = Ca + 1.5·Ca·T/T0` (T < T0) · `2.5·Ca` (T0–Ts) · `Cv/T` (T > Ts);
  `Ts = Cv/(2.5·Ca)`, `T0 = 0.2·Ts`. JB Dumaguete: T0 0.143 s, Ts 0.716 s, plateau 1.43 g.
- **MCE** (report Section "MCE Response Spectrum"): same table × 1.5 as its own function
  `NSCP2015-MCE` (plateau 2.145 g).

## 2. Load case — `/db/SPLC`
```json
{ "Assign": { "1": {
  "NAME": "RSX", "DIR": "XY", "ANGLE": 0, "SCALE": 0.125, "PMFT": 1, "bDAMP": false,
  "INTERP": "LINEAR", "DESC": "", "COMTYPE": "CQC", "bADDSIGN": true, "iSIGNTYPE": 0,
  "bMODE": false, "aFUNCNAME": ["NSCP2015-DBE"]
} } }
```
- `DIR "XY"` + `ANGLE` 0 = along X, 90 = along Y. `SCALE`, `PMFT`, `aFUNCNAME` are required.
- `bMODE false` = all modes (no `aUSEMODE` list). `COMTYPE` `SRSS | CQC | ABS`.
- Accidental eccentricity fields exist (`bACCECC`, `ACCECC_PERCENT`, …) — not used here.
- Results: reactions with load case name **`"RSX(RS)"`** in `/post/TABLE` (`REACTIONG`).
  Σ FX over the bases = the response-spectrum base shear (signs added by `bADDSIGN`).
- In a combination the term is `{"ANAL":"RS","LCNAME":"RSX","FACTOR":1.0}`.

## Scaling to the static base shear (NSCP 2015 Sec. 208.5.3.5.4)
1. Write RSX/RSY with `SCALE = I/R` (0.125), analyze.
2. `rs_scale.py`: `SCALE_new = SCALE × V_static / V_rs`, PUT, analyze again.
JB Dumaguete (walls included): 729.4 / 716.4 kN at I/R → scales 0.1314 (X), 0.1337 (Y) →
766.5 kN both. MCE cases stay elastic (scale 1.0): 8753 / 8597 kN.

## Gotchas
- **A `PUT /db/SPLC` clears the analysis results** even with unchanged values (the snapshot then
  shows `modes: 0`, M2/D2 unverifiable). `rs_scale.py` writes only when the ratio is off by > 0.2 %.
- `apec-mcp-verify` types every SPLC case as **E** and wants `1.2D ± E + f1·L` and `0.9D ± E` for
  each. Give RSX/RSY those combinations. The MCE cases are performance-evaluation cases
  (`1.0D + 0.25L ± E_MCE`, not strength): L1 reports them missing — expected, 8 findings.
- The code-library functions (`SPEC_CODE` `"IBC2012"`, `"UBC97"`, …) have their own schemas in
  the JSON manual ("Response Spectrum Functions - US / Other Countries"); the user type is enough.
