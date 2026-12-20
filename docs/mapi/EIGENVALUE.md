# EIGENVALUE ANALYSIS CONTROL — `/db/EIGV`

Modal (vibration) analysis control.

## Working request
```http
PUT /db/EIGV
```
```json
{ "Assign": { "1": {
  "TYPE": "EIGEN",
  "iFREQ": 30,
  "iITER": 20,
  "iDIM": 60,
  "TOL": 1e-10,
  "bMINMAX": false, "FRMIN": 0, "FRMAX": 0,
  "bSTRUM": false
} } }
```
- `TYPE "EIGEN"` — subspace iteration eigensolver.
- **`iFREQ`** — number of modes (frequencies) to extract.
- `iITER` — max subspace iterations (MIDAS caps the stored value at **20**).
- `iDIM` — subspace dimension (0 = auto = `MIN(2·Nf, Nf+8)`). Set explicitly to improve
  convergence.
- `TOL` — convergence tolerance.

## Error → working
- ✅ `{"TYPE":"EIGEN","iFREQ":12,...}` stored first try.
- ❌ `{"ANAL_TYPE":"EIGEN","NUM_MODE":12}` and `{"TYPE":"EIGEN","NUM_FREQ":12,"METHOD":"LANCZOS"}`
  → not stored.

## Error → working (results side — from the `.XOUT`)
1. ❌ **12 modes**: eigenvalue solver hit the iteration cap
   (`MAXIMUM NUMBER OF ITERATION REACHED`), and cumulative modal mass **X = 76.9%** (< 90%,
   verify **D2** fails). Y was already 99.7%.
2. ✅ **30 modes + `iDIM 40`**: X mass clears 90% → D2 passes.
3. ❌ **30 modes + `iDIM 40`** still printed `1 WARNING MESSAGES ARE FOUND` in the Analysis
   Message window: `MAXIMUM NUMBER OF ITERATION HAS BEEN REACHED … INCREASE THE SUBSPACE DIMENSION
   GREATER THAN MIN(2Nf, Nf+8)` — modes 25–30 were loose (tolerance up to 6e-6 vs 1e-10).
   Raising `iITER` is not possible: any value (10, 21 … 100) reads back as **20**, even though the
   PUT echo shows the value sent.
4. ✅ **`iDIM 60` (= 2·Nf)**: converges inside 20 iterations, no warning, D2 passes.
   **Rule: set `iDIM = 2 × iFREQ`.**

## Gotchas
- Without rigid floor diaphragms (`/db/STOR`), lateral mass spreads into many modes — reach
  90% by (a) **connecting the floor** (split beams at joints so the grid acts together — this
  alone took Y from 0.4% to 99.7%), and (b) **enough modes** (30 here).
- Modal results are in the MIDAS `.XOUT` output log: look for `MODAL PARTICIPATION MASSES
  (PERCENT)` (the `SUM` columns are what D2 checks).

## With P-Delta in the model: use Lanczos (2026-12-14, REV-J3 rework model)
- ❌ `TYPE "EIGEN"` (subspace; 12, 6 and 4 modes tried) on a model that has a `/db/PDEL` record: `POST /doc/ANAL`
  comes back in 2 s with only the usual plate / P-Delta warning, writes no `.XOUT`, and every table answers
  `"[E] Cannot generate table data as there is no analysis result."`
- ✅ `TYPE "LANCZOS"`, `iFREQ 6`, `iDIM 0`: analysis runs (20 s), 6 modes, X 98.6 % / Y 98.2 % of the mass.
- `TABLE_TYPE "EIGENVALUEMODE"` is also the **mode shape table**: `HEAD` Node, Mode, UX … RZ (mass-normalised:
  participation factor squared = modal mass), with `NODE_ELEMS.KEYS` and `STYLES` honoured; the periods, participation
  masses, participation factors and direction factors are in `SUB_TABLES`. With no eigenvalue case the answer is
  just `{"message": ...}`.
- Storey shears per mode follow from it without a response spectrum case: participation factor x Sa x (storey mass x
  mode shape at the centre of mass), `STORY_MASS` giving the masses and centres (`scripts/rework/higher_modes.py`).
