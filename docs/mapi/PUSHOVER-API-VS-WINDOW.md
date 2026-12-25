# PUSHOVER — where the API does not work and the MIDAS window is needed

Found on the Palanca pushover model (2026-12-25). Read this before driving the analysis program for a pushover.
The scripts named here (`gui.py`, `run_po.py`, `build_pmm.py`) and the error log `MODELLING_ERRORS.md` are in the Palanca project folder,
`EXTERNAL PROJ/Palanca/05_Analysis/midas/` (`run2014/tables/` and `pushover/`).

## Rules for the window
- Use window messages and `PrintWindow` only (`run2014/tables/gui.py`). Desktop-control and accessibility
  screenshot tools have closed the program.
- Send nothing while the solver runs: check `tasklist` for `FES.exe` first. Never end `FES.exe`.
- `gui.py close` only hides some result windows; a hidden window of the same title stays. Pass the visible handle.
- A 404 `client does not exist` from the API means the program is gone. Open the model file again; a fresh
  instance connects by itself.
- Analyse last: any `PUT` clears the results.

## Works by API
| Task | Endpoint |
|---|---|
| Pushover load cases (steps, target, control node, P-Delta, load pattern) | `PUT /db/POLC` |
| Pushover global control (iterations, norm, gravity case) | `PUT /db/POGD` |
| Fibre materials and fibre sections | `PUT /db/FIMP`, `/db/FIBR` |
| Column and beam bars | `PUT /db/REBC`, `/db/REBB` |
| Linear analysis before the pushover | `POST /doc/ANAL` |
| Whole model as text, both ways | `POST /doc/EXPORTMXT`, `/doc/IMPORTMXT` (into `POST /doc/NEW`) |
| Save a copy | `POST /doc/SAVEAS` |
| Hinge assignments, read | `GET /db/PHGE` |

## Does not work by API: what to do instead
| Task | What the API does | Use instead |
|---|---|---|
| Define a hinge type (lumped, P-M-M, fibre) | No endpoint: `PHGP`, `POHP`, `PHTP`, `HTYP` and similar answer 404 | Text import of `*HINGE-TYPE` (`pushover/build_pmm.py`), or the dialog, command 36360 |
| Yield surface record of a P-M-M hinge | Text import rejects a short record ("Unknown Error", empty model) | Make one hinge in the dialog (36360, Add, P-M-M, My and Mz as FEMA, OK), export the text and copy its record (`pushover/pmm_ys_auto.txt`) |
| Assign fibre hinges to columns | `PUT /db/PHGE` with a fibre type closes the program | Text import of `*HINGE-ASSIGN`, or the dialog, command 36362 |
| Run the pushover | No endpoint | `POST /doc/ANAL`, then command 36372 by window message (`pushover/run_po.py`); the record is `<model>.XPUH` |
| Pushover curve | No table: every `/post/TABLE` type tried answers "error creating utbl" | Window, command 36390: choose the case (combo 6481), Base Shear vs Displacement (6461), White (6359), Draw (6504, twice with a wait). Text Output (6327) writes `<model>.txt` beside the model |
| Hinge status of a pushover | `POST /view/RESULTGRAPHIC` with case type `PO` closes the program | Read `<model>.PLDFX1` beside the model: a text record of the plastic deformation of every hinge (element, step, component, end). `pushover/hinge_status.py` classifies it against the IO / LS / CP limits |
| Fibre section results | No endpoint | Window, command 37580. Results exist only for the fibres listed in `*FIBER-DIVISION` line 2 (`bMONITOR`, eight fibre numbers): all zero there gives "Zero" in the window |
| Picture of a dialog (hinge data, curve, fibre division) | `/view/CAPTURE` takes the model view only | `gui.py <pid> shot <hwnd> <file>` |
| Static seismic and wind data | `/db/SEIS`, `/db/WIND` reject every write | Story loads by `/db/CNLD` (see `docs/mapi/SEISMIC-WIND.md`) |

## Command numbers (window message `WM_COMMAND` to the main window)
| Number | Opens |
|---|---|
| 36360 | Define pushover hinge type and properties |
| 36361 | Pushover load cases |
| 36362 | Assign pushover hinges |
| 36363 | Pushover global control |
| 36372 | Perform pushover analysis |
| 36390 | Pushover curve |
| 37580 | Pushover analysis result of fibre sections |
| 37578 | Define inelastic material properties |
| 36374, 36393 | Time dependent material (not pushover: do not use) |

Numbers 36373 to 36389 and 36391 to 36394, other than the two above, opened nothing.

## Traps
- **Case names and results can be in different orders.** In a run of several cases the curve window showed one case's curve under another case's name, and the solver record numbers the cases without names. Run one case per model when the direction matters.
- Negative pushes: a positive target displacement pushes the same way whatever the sign of the mode scale factor. Give the negative case a negative `MASTERMAXDISP`.
- The curve window and its text output have data only for cases that ran to the last step.
- After a run in which a case ends diverged the program can freeze while it loads the results: run only the cases wanted.
- ASCE 41-17 post-processing (idealized curve, target displacement) is done outside the program: `pushover/po_target.py` on the curve text output and the period from the `.XOUT` file.
