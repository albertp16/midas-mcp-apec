# JB Dumaguete — Abi's comments on the permit set of 2026-12-11 (working note)

Source: `Downloads/JB DUMAGUETE SIBULAN_CD_ST_PERMIT_20261211_COMMENTS.pdf` (10 sheets, 22 annotations by
`abimanalansan`) and her e-mail: *"May I request for all sizes to be revisited. This is only a 2sty structure
and I don't think W18x143 or W18x86 should be used. Please optimize."* User, 2026-12-13: *"let's rework Abi's
comment on the framing. the approach is PBD"*, with the Mind vault as the reference.

## The comments, by sheet
| Sheet (PDF page) | Comment |
|---|---|
| e-mail | Revisit all sizes; W18x143 and W18x86 should not be used in a 2-storey structure; optimize |
| ST-01 (3) | Fix the retaining-wall outlines |
| ST-02 (5) | Specify the tie-beam sizes (TB schedule has marks only); draw to scale so the tie beam develops into the pedestal; replace all "PC" by "PED" (PC is the planted column); specify base-plate detail tagging; revisit sizes |
| ST-02A (6) | Use PED as tagging instead of PC |
| ST-03 (7) | Two missing dimensions (canopy) |
| ST-04 (8) | **Provide stiffener beams: commercial deck length is 6 m at most** (bay between grids 6 and 8, C to H: W18x143 girders, W18x35 beams); section along grid C: **missing deck, members, parapet wall**; "fix" at the GROUND FLOOR FFL / NGL labels |
| ST-05 (9) | "Isn't this connected at the side only? Please verify elevation" (one roof member) |

## Where the heavy sizes are (12-11 set = REV-J3 of 2026-12-05)
- Columns (41 storeys): W18x143 on 17, W18x86 on 11, W18x60 on 13. In the MGT of 12-10 the heavy column is `W18x158_col`.
- Beams: W12x16 (92 spans), W18x35 (17), W18x60 (13), W12x22 (12), W16x26 (12), **W18x86 (6), W18x143 (4), W18x234 (2), W18x175 (1)**.
- Levels on the 12-11 section along grid C: second floor FFL +4450, roof level +7000, apex +8000, top of canopy +3450,
  bottom of footing -1500, from NGL 0. The REV-J3 model has 3.95 and 7.95 from the ground floor.
  **The model built in this repo (3.45 / 5.45, permit set of 12-03) is not the model behind the 12-11 set.**

## Why they are heavy (REV-J3 BIM reference, `Downloads/JB_Dumaguete_Sibulan_R2C_REV-J3_..._2026-12-05.pdf`, sheet 1)
- One W18 family and **no built-up sections**, to cut section types: Albert's r2c columns (W21x55, W21x93, W21x101,
  W24x103, BU635x250) and girders (BU650x250, BU675x200) all became W18 shapes. 41 of 41 column storeys and 159 of 159
  spans differ from r2c.
- **Drift governs:** 0.0184 on a fixed base, **0.0244 on the REV-J3 foundation**, limit 0.025 (NSCP 2015 Sec. 208.6.5.1,
  0.7 R delta_S / h). C18, C19, C22 went W18x86 > W18x143 "for the drift"; the Y5 beam W18x60 > W18x86.
- **Planted columns at W18 depth:** the XF carrier of P02 is W18x175, "the lightest W18 that passes" (11.80 m, pinned);
  W18x234 and W18x143 carry the others.
- Checks behind it: Python check of the REV-J3 MGTs (NSCP 2015 / AISC 360-16 / 341-10), max H1 0.99, lowest strong
  column / weak beam ratio 1.33; "not yet run in MIDAS". Steel 63.91 t.
- Models: `Downloads/JB_SIBULAN_DUMAGUETE_20261210.mgt` (2702 nodes, 785 beams, 2018 plates: frame + foundation),
  `..._RIGIDLINK.mgt`, `... (1).mgt`. Cases DL, SDL, WALL, WALLM, LL, LLS, LR, EXPE..EYNE, notional NXD.., FDN, SOIL.

## What the Mind vault says about PBD here (all notes `draft`)
- NSCP 2015 sizes a new building by force and drift: delta_M = 0.7 R delta_S, 0.025 h for T < 0.7 s
  (`NSCP2015-208.6.4` - Vol.1 Sec. 208.6.4.2, 208.6.5.1).
- The code's nonlinear route is the time history: delta_M may come from it (Sec. 208.5.3.6.3, with an independent
  review, p.2-218). A pushover enters only as an alternative under Sec. 208.4.8.4 / 101.4 with the review of Sec. 104.5
  (pp.2-210-2-211, 1-2, 1-8). Answers `2026-10-21 NSCP 2015 PBD hazard level`, `2026-11-01 ASCE 41 hinges in a new-building pushover`.
- Two levels: the NSCP DBE stays mandatory; MCE = 1.5 x DBE is an APEC assumption (Gap #71). Acceptance by
  ASCE 41-17 at the target displacement (Sec. 7.4.3 pp.73-75, Sec. 7.5.3.2.2 p.79): LS at the DBE, CP at the MCE.
- Lesson *Pushover cannot size a new building under NSCP 2015* (Valmores, 2026-10-18): for 0.3 < T <= 1.0 s the
  nonlinear drift tends to come out 1.4 to 1.7 times delta_M, so a nonlinear analysis raises a drift-governed
  member, it does not trim it. "Look first at what actually governs, and at the code's own levers: Sec. 208.6.5.2
  for drift, beam depth, member layout." Sec. 208.6.5.1 lets drift exceed the limit if the elements that affect
  life safety are shown to tolerate it; a pushover can support that showing.
- MIDAS: `Midas Gen - Pushover (NSP) workflow` - FEMA-type hinges with the ASCE 41 values typed in; delta_t, the
  idealization and mu_max are computed outside MIDAS.

## Proposed rework (not started; waiting on the section-family decision)
1. Import the REV-J3 MGT into MIDAS as a new file (`/doc/NEW`, `/doc/IMPORTMXT`, save as: `docs/mapi/IMPORT.md`), not
   over `dumagette.mgbx` or `dumagette without canopy.mgbx`; reproduce the REV-J3 drift and utilisation.
2. Trial schemes: (a) W18 family kept, re-optimised; (b) depth freed for the frame columns and girders; (c) stiffer
   foundation ties; (d) the carriers of the planted columns. Compare steel weight, drift, strong column / weak beam.
3. Pushover in MIDAS with ASCE 41-17 steel hinges, both directions and senses, DBE and MCE; acceptance LS / CP.
4. Framing reply to Abi: the sizes, and the ST-04 / ST-05 items (deck sheet lengths and stiffener beams, the missing
   members on the section, the roof member's elevation).

## Rework started 2026-12-13 (user: "Yes, go deeper"; "fix this in rigid link")
Files in `JFC PROJECT/JB Dumagette/Midas/rework/`; scripts in `scripts/rework/` (run with the scripts folder on `PYTHONPATH`).

- **Base model:** `JB_SIBULAN_DUMAGUETE_20261210_RIGIDLINK.mgt` imported by `/doc/NEW` + `/doc/IMPORTMXT` + `/doc/SAVEAS`
  (2,702 nodes, 435 beams, 2,018 plates, 25 rigid links, 211 steel combinations, native UBC-1997 static seismic).
  **Rigid links instead of the 350 "RZ PED FOOTPRINT" spoke beams** (one link per pedestal, DOF 111111); the unused
  section 27 deleted. Drift identical to the spoke-beam model to 4 decimals.
  `JB Dumaguete REV-J3 baseline - rigid link.mgbx`.
- **Steel is A36** in the model and on the general notes (JFC manual): the planted-column carriers are at 0.94-1.00 in
  flexure under gravity (1.2D + 1.6L), the heavy columns at 0.38 (drift sets them).
- **In-place section swap works:** `PUT /db/SECT` with `"DATATYPE": 1, "SECT_I": {"DB_NAME": "AISC10(US)", "SECT_NAME": "W24X94"}`.
- **Screens** (`screen.py`, `scwb.py`): AISC 360 LRFD H1 with Cb = 1 and fillet-less properties on the 111 strength
  combinations (`name(CBS)` in `/post/TABLE`), reproduces REV-J3 (W18x175 1.00, W18x234 0.95, W18x143 0.94); strong
  column / weak beam with Ry = 1.5, column tops exempt. **Not the code check.**

| | REV-J3 baseline | Trial A | **Trial B** |
|---|---|---|---|
| Columns | W18x158, W18x86, W18x60 | W24x94, W24x76, W18x60 | **W24x103 (two-storey lines), W24x94 (single-storey), W24x76, W18x60** |
| Carrier girders | W18x143, W18x175, W18x234 | W27x114, W27x146, W27x178 | **W27x114, W27x146, W27x178** |
| W18x71 beams | W18x71 | W24x68 | **W18x71 (unchanged)** |
| Steel | 68.55 t | 57.83 t | **58.83 t (-14 %)** |
| Drift X, 0.7 R dS / h (limit 0.025) | 0.0227 | 0.0209 | **0.0223** |
| Drift Y | 0.0179 | 0.0163 | **0.0163** |
| Lowest column / beam ratio, two-storey joints | 1.30 | 0.95 (fails) | **1.17** |
| Worst H1 on a changed section | - | 0.98 | **0.91** |

**Trial C = Trial B with the carriers held to W24** (user, 2026-12-13: "Hold to W24"): W24x117 (was W18x143),
W24x146 (was W18x175), W24x192 (was W18x234); columns as Trial B. Steel **59.22 t (-13.6 %)**; drift X 0.0223 (ground
storey), 0.0215 (upper storey), Y 0.0163, limit 0.025; changed members H1 0.93 / 0.94 / 0.92 on the carriers, 0.60 /
0.52 / 0.70 on the W24x103 / W24x94 / W24x76 columns; lowest two-storey column / beam ratio 1.17. Carrier depth
617-648 mm against 495-536 mm in REV-J3. File: **`JB Dumaguete rework C.mgbx` (open in MIDAS)**.

**Scheme D = Trial C + the stiffener beam of Abi's ST-04 comment** (user, 2026-12-13: red line on the plan, "add"):
W12x16 along X on the grid-7 line (y = 12.431 m) from the beam on x = 7.70 to the edge beam on x = 16.00, second
floor, four pinned segments (elements 2811-2814) between the five north-south beams it meets; each of those split at
the new joint (new nodes 2703-2707, new halves 2806-2810) with its releases, unbraced length, line loads and design
member carried over (`scripts/rework/add_stiffener_beam.py`). Steel 59.42 t (-13.3 %); drift, H1 and column / beam
ratio as Trial C; column axial sums unchanged except DL + 1.95 kN (the beam's own weight). **The floor load in that
bay is one-way along X onto the north-south W18x35 beams, so the new beam carries its own weight only** - it ties
the W18x35 at mid-span. If the deck is turned to span north-south there (6 m sheets lapping on this beam), the floor
panels, this beam and the W18x35 all change. File: **`JB Dumaguete rework D.mgbx`**.

Trial B file: `JB Dumaguete rework B.mgbx`. Unchanged members read as in REV-J3 (W18x71 1.08 and W12x16
1.02 on the Cb = 1 screen, both also over 1.0 on the baseline).

**Still to do:** MIDAS's own steel code check on Trial B; deflection; the pushover (LS at the DBE, CP at the MCE) -
the PBD check has not been run; the ST-04 deck-length / stiffener-beam item; foundation recheck on the new reactions.

## Scheme D, corrected (2026-12-14)

- **Stiffness factor on the new column section.** Section 13 (W24x103 columns, added in Trial B through the API) had
  no stiffness scale factor; every other steel section has 0.8 on area and inertia. Set to 0.8
  (`scripts/rework/fix_secf.py`), re-analysed, saved. Drift X 0.0223 (ground storey), **0.0218** (upper storey, was
  0.0215); Y 0.0152 / 0.0166; Rayleigh period 0.66 s (X), 0.55 s (Y); lowest two-storey column / beam ratio 1.17.
- **Element 2425 is a tie beam, not steel.** (6.1, 8.4) to (16, 8.4) at -0.60, 9.9 m: W12x22 with the concrete
  material in the REV-J3 file, so 0.32 t of "steel" in every total above. It is TB04 of the REV-J3 schedule
  (C10 - C11, 300 x 700), and its weight in case `FDN` is 4.956 kN/m = 0.30 x 0.70 x 23.6. On 2026-12-14 it reads
  TB-1 300 x 500 in the model (not changed by the scripts here); **it should be TB-2 300 x 700 (section 32)**.
  Steel without it: REV-J3 68.23 t, scheme D **59.10 t (-13.4 %)**.
- With element 2425 out of the way the W12x22 row of the Cb = 1 screen shows its real worst member: **1.07** at
  element 2482, (7.39, 0.1) to (8.67, 0.1), second floor, combination sU017. Unchanged members over 1.0 on that
  screen: W18x71 1.08, W12x22 1.07, W12x16 1.02.

## D+A Engineers' JB Binmaley schedule, and their sizes on this frame (2026-12-13)

User: "check D+A design schedule", then "let simulate D+A section". Source: `ST_JB-BINMALEY_04-01-2026.pdf`
(D+A Engineers, permit set, 9 sheets).

- **Their building:** 31.35 x 11.41 m, **32 ground-storey columns** (15 W8x40 on 350 x 350 x 20 plates, 17 W6x25) on
  bays of 2.9 to 5.6 m; second-floor beams W21x44 (the heaviest, 8 tags), W14x26, W12x22, W10x22, W8x21; roof W12x16
  and W12x26; storey 4.0 m; footings 1.50 to 2.25 m square, 300 thick, 125 kPa at 1.5 m. Their set is not consistent
  on the upper-storey columns: W6x25 in the ST-04 legend, W12x50 on the ST-05 section. No seismic criteria on the
  sheets.
- **Ours:** 21 ground column lines on 16 x 25.8 m, carrier girders up to 9.9 m, frame beams up to 8.4 m.
- **What-if** (`scripts/rework/sim_da.py`, file `JB Dumaguete - D+A sections (what-if).mgbx`): ground-storey columns
  W8x40, upper-storey W12x50, carriers and frame beams W21x44, secondaries W14x26, on our grid and loads. Steel
  37.05 t. Drift X 0.107 on the code-period force; Rayleigh period 1.27 s (X), 1.14 s (Y), so the drift force may be
  taken at 0.57 / 0.63 of it: **0.061 (X), 0.046 (Y) against 0.020** (the limit for T >= 0.7 s). Cb = 1 screen:
  W21x44 carrier 5.53, W8x40 columns 2.08, W12x50 columns 1.39, W14x26 1.66. **10 of the 11 two-storey joints fail
  the column / beam ratio (0.30 to 0.67).** The upper-storey column section of that copy has no 0.8 stiffness factor
  (see above), so its drift is slightly low.
- **Reading:** their sizes go with their column grid. On ours they are 2.3 to 3 times over on drift and 5 times over
  on the carriers. Sizes like theirs need more columns and shorter spans, which is an architectural change. This says
  nothing about their Binmaley design, which was not analysed.

## Foundation model review (2026-12-14)

User: "review the foundation model /code-mind check the knowledge". Filed in the Mind vault:
`02_Topics/Answers/2026-12-14 JB Dumaguete foundation in Midas - footing plates on vertical springs, review.md`
(clauses and pages there). Scripts: `foundation_survey.py`, `soil_pressure.py`, `soil_uplift.py`,
`sensitivity.py`, `ped_fixed.py`.

**As modelled:** 21 footings as 2,018 plates, all 400 thick, 130.0 m2, underside -2.30; one vertical linear spring a
node (2,453), 9,864 kN/m3; every footing node fixed in X and Y; pedestals PC-1 600 x 800 (0.70 Ig) with My and Mz
released at the footing top (-1.90); 35 tie-beam spans at -0.60 (0.35 Ig); concrete density 0 with the footing,
pedestal and tie-beam weight in case `FDN` (1,949.5 kN) and the soil in `SOIL` (2,609.4 kN), both buoyant below -1.30.

1. **Founding level.** The model is 2.0 m below the finished grade (-0.30): underside -2.30. The report is 2.0 m below
   the natural ground, which is 1.41 m (1.2 to 1.6) below the floor: -3.41. JFC minimum 1.5 m below the natural ground
   (-2.91). At -2.30 the footings are 0.9 m into the natural ground, where BH-1 gives 72 kPa at 1.0 m and 96 kPa at
   1.5 m against the 123 kPa adopted from 2.0 m down. Gravity pressure in the model: 115 to 122 kPa.
2. **Water.** BH-1: 1.0 m below the existing ground = -2.41, below the model's footings; the model has it at -1.30.
   Dry weights add 8.7 kPa (121.6 -> about 130 kPa).
3. **Combinations.** NSCP 2015 p. 2-11 as printed: basic 203-8 to 203-12, no increase; alternate 203-13 to 203-18,
   one-third more with W or E. Node pressure / highest footing average, kPa:

   | Set | Combination | Limit | Worst node | Highest footing average |
   |---|---|---|---|---|
   | Basic | 203-9 D + L | 123 | 121.6 | 118.3 |
   | Basic | 203-12 D + E/1.4 | 123 | **135.6** (3.60 x 3.50 at (1.10, 5.78)) | 110.5 |
   | Alternate | 203-16 D + L + Lr | 123 | **126.0** (2.00 at (9.10, 17.85); three more 123.4 - 124.3) | 121.5 |
   | Alternate | 203-13 | 164 | 139.5 | 125.5 |
   | Alternate | 203-18 D + L + E/1.4 | 164 | 147.0 | 130.6 |
   | Alternate | 203-15 0.6D + E/1.4 | 164 | 94.8 (lowest 4.3, no uplift) | 72.5 |

   203-16 and 203-18 are not in the model (superposed from the load cases).
4. **Springs in tension:** none in the service combinations; 11 of 111 strength combinations (up to 27 % of a base,
   2 kN); 52 of 64 overstrength combinations, two footings lifting off entirely (148 and 104 kN held down).
5. **Tie beams:** TB04 (C10 - C11) and TB07 (C15 - C16), 9.90 m, 300 x 700, are under the 450 mm smallest side of
   NSCP 2015 418.13.3.2 (clear span / 20, need not exceed 450). The other 33 pass.
6. **Sliding** cannot show in the model (fixities). By hand, Table 304-1 clay: 7 kPa x 130.0 m2 = 910 kN against
   794.3 / 1.4 = 567 kN, 1.6 without passive pressure.

**Bounding runs** (what-if copies; scheme D reopened after each):

| Run | Largest drift X | Rayleigh T, X |
|---|---|---|
| Scheme D | 0.0223 | 0.662 s |
| Springs x 0.5 | 0.0245 | 0.696 s |
| Springs x 2 | 0.0211 | 0.642 s |
| Pedestals fixed to the footings | 0.0217 | - |
| Steel stiffness factors 1.0 instead of 0.8 | 0.0197 | 0.625 s |

- Files: `JB Dumaguete rework D - sensitivity (what-if).mgbx` (left with the springs as modelled and the steel
  factors at 1.0) and `JB Dumaguete rework D - pedestals fixed to footings (what-if).mgbx`.
- Pedestals fixed: worst pressures 124.6 (203-12), 136.5 (203-13), 144.6 kPa (203-18); one node at -6.3 kPa under
  0.6D + E/1.4. The pinned-at-the-footing assumption changes little.
- The drift limit drops to 0.020 at T = 0.7 s; the softer-spring case is at 0.696 s.
- The 0.8 on the steel is the direct-analysis stiffness, defined for required strengths (NSCP 2015 App. A-7); the
  AISC 360-16 commentary excludes drift and period from it. Unreduced, the drift is 12 % lower.

**Not done:** the model was not lowered to the natural-ground datum; no footing reinforcement or shear check; the
response-spectrum drift was not read.

## Scheme E: lighter, on D+A's pattern, checked in MIDAS NX (2026-12-14)

User: "run check midas nx with lighter section and pattern d+a sections". File `Midas/rework/JB Dumaguete rework E.mgbx`
(a copy of scheme D; scheme D is unchanged). The check is MIDAS's own steel code check, run through the API
(`POST /post/STEELCODECHECK`, `docs/mapi/DESIGN.md`): AISC(14th)-LRFD10, the 111 strength and 100 service
combinations of `LCOM-STEEL`, 206 design members.

**How it was sized** (`scripts/rework/size_E.py`, then by hand; `scheme_E_assign.json` is the scheme as built):

1. Every beam member of scheme D gets the lightest shape of its ladder whose predicted MIDAS ratio is 0.92 or less,
   deflection 0.95 or less. Prediction = MIDAS's ratio of the present shape x (outside screen of the new shape /
   of the present one) on the same forces. D+A's shapes first: W21x44 for girders, W12x22, W12x16.
   Result 54.76 t, every member passing, but drift X 0.0244 and T 0.68 s (limit 0.025, dropping to 0.020 at 0.7 s).
2. Six X-direction frame beams W21x44 / W18x35 to W24x55 (55 lb/ft, Ix 1350 in4 against 984 for the W18x60 of scheme D):
   drift X 0.0217, T 0.65 s.
3. Three Y-frame column lines W24x103 to W24x76 ((6.1, 16.4), (6.1, 21.15), (16, 21.15)); the Y drift had room.
4. The roof member over the slenderness limit (element 2797, 6.77 m, L/ry 342) W12x16 to W10x22.
5. Tried and dropped: W24x55 on two more roof beams (no change in the governing drift) and W24x68 on the two south
   roof frame beams (0.0217 to 0.0213 for 0.28 t).

**Changes from scheme D** (members, length, weight):

| Scheme D | Scheme E | Members | m | kg | MIDAS ratio in E |
|---|---|---|---|---|---|
| W24x192 | W24x146 | 1 | 3.9 | -270 | 0.87 |
| W24x117 | W24x84 | 1 | 8.4 | -413 | 0.87 |
| W24x117 | W21x44 | 2 | 5.4 | -592 | 0.00 - 0.18 |
| W18x71 | W24x55 | 2 | 12.4 | -294 | 0.61 |
| W18x71 | W21x55 | 1 | 7.7 | -183 | 0.71 |
| W18x71 | W21x44 | 1 | 7.4 | -297 | 0.29 |
| W18x71 | W18x60 | 2 | 6.9 | -113 | 0.56 - 0.58 |
| W18x60 | W24x55 | 3 | 18.1 | -135 | 0.46 - 0.69 |
| W18x60 | W21x55 | 1 | 5.8 | -43 | 0.95 |
| W18x60 | W21x44 | 7 | 42.9 | -1022 | 0.25 - 0.87 |
| W18x35 | W24x55 | 1 | 8.4 | +250 | 0.46 |
| W18x35 | W16x26 | 4 | 18.7 | -251 | 0.42 - 0.78 |
| W18x35 | W12x22 | 1 | 4.6 | -90 | 0.65 |
| W18x35 | W12x16 | 2 | 3.6 | -103 | 0.25 - 0.26 |
| W16x26 | W12x22 | 2 | 4.8 | -28 | 0.51 - 0.70 |
| W12x16 | W10x22 | 1 | 6.8 | +60 | 0.06 |
| W24x103 column | W24x76 column | 6 | 25.6 | -1031 | 0.12 - 0.72 |
| | | 38 | | **-4.55 t** | |

Unchanged: the three carrier girders (W24x192 9.90 m, W24x146 11.80 m, W24x117 9.90 m), W12x16 (95 members), the
other columns (W24x94, W24x76, W18x60, and W24x103 on four lines).

**Results**

| | REV-J3 | Scheme D | Scheme E | D+A's sizes |
|---|---|---|---|---|
| Steel, t | 68.23 | 59.10 | **54.54** (-7.7 % on D, -20.1 % on REV-J3) | 37.05 |
| MIDAS check: members over 1.0 in strength | - | 0 of 206 | **0 of 206** | 58 of 206 |
| Highest MIDAS ratio | - | 0.996 (W12x16) | 0.996 (W12x16) | 5.26 (W21x44 carrier) |
| Members over 0.90 / median ratio | - | 15 / 0.48 | 15 / 0.50 | - |
| Slenderness flags | - | 1 (element 2797, 1.15) | 0 | 1 |
| Deflection flags | - | 2 columns | 2 columns | 50 |
| Drift X, GF / upper (limit 0.025) | - | 0.0223 / 0.0218 | 0.0212 / 0.0219 | 0.061 |
| Drift Y, GF / upper | - | 0.0152 / 0.0166 | 0.0158 / 0.0177 | 0.046 |
| Rayleigh T, X / Y (s) | - | 0.662 / 0.550 | 0.65 / 0.56 | 1.27 / 1.14 |
| Column / beam ratio, lowest (two-storey joints) | - | 1.17 | 1.16 at (0.1, 6.65) | 10 of 11 fail |
| Soil springs x 0.5: drift X / T | - | 0.0245 / 0.696 | 0.0237 / 0.68 | - |

MIDAS check of scheme E by section (ratio / slenderness / deflection over allowable, worst member):

| Section | Members | Ratio | Slenderness | Deflection |
|---|---|---|---|---|
| W10x22 | 1 | 0.06 | 0.67 | 0.03 |
| W12x16 | 95 | 1.00 | 0.71 | 0.83 |
| W12x22 | 15 | 0.87 | 0.72 | 0.66 |
| W16x26 | 15 | 0.96 | 0.54 | 0.92 |
| W18x35 | 11 | 0.97 | 0.50 | 0.79 |
| W18x60 | 3 | 0.67 | 0.18 | 0.15 |
| W18x71 | 2 | 0.87 | 0.32 | 0.31 |
| W21x44 | 10 | 0.87 | 0.42 | 0.47 |
| W21x55 | 2 | 0.95 | 0.31 | 0.07 |
| W24x55 | 6 | 0.69 | 0.29 | 0.13 |
| W24x84 | 1 | 0.87 | 0.15 | 0.55 |
| W24x117 | 1 | 0.92 | 0.11 | 0.72 |
| W24x146 | 2 | 0.87 | 0.18 | 0.73 |
| W24x192 | 1 | 0.89 | 0.10 | 0.72 |
| W18x60 column | 11 | 0.81 | 0.53 | 0.94 |
| W24x76 column | 19 | 0.72 | 0.47 | **1.07** |
| W24x94 column | 3 | 0.50 | 0.45 | 0.83 |
| W24x103 column | 8 | 0.50 | 0.45 | 1.00 |

**To read with it**

- **The two deflection flags** are the planted upper-storey columns at (14.5, 4.3) and (6.1, 4.88), elements 2701
  and 2702: 14.2 and 14.0 mm against 13.3 mm. MIDAS compares the relative displacement of the column ends with
  height / 300 under the service combinations; `sS014` (D + 0.714 EXPE + 0.214 EYPE) governs. Scheme D has the same
  two (13.8, 13.6 mm). It is MIDAS's default sway allowance on an allowable-stress seismic combination, not the NSCP
  drift check, which passes at 0.0219. The roof twists: the X stiffness of the upper storey is in the north frames.
- **Unbraced length.** 99 of the 165 beam members have no unbraced length assigned (`/db/LENG`); MIDAS then takes each
  element's own length, so a beam is taken as braced by every beam framing into it. With the whole member length
  and Cb = 1 the outside screen gives W21x55 1.30 (M74, 7.70 m), W21x44 1.22 (M50) and 1.11 (M40), W18x71 1.06 (M31,
  same shape as scheme D). The narrow-flange shapes of this scheme (W21x44 ry 32 mm, W24x55 34 mm, against 43 mm for
  the W18x60 / W18x71 they replace) lean on that bracing more than scheme D does.
- **Beam bracing of the special moment frame**, NSCP 2015 §522.8 (vault note `NSCP2015-522`, draft, verify: both
  flanges, Lb <= 0.06 ry E / Fy as printed, p. 5-171 to 5-174): W21x44 1.55 m, W24x55 1.65 m, W21x55 2.13 m, against
  2.06 m for W18x60 (A36).
  Not checked by MIDAS's member check; several frame beams of schemes D and E have longer unbraced elements.
- **Shape count:** 14 beam shapes and 4 column shapes against 9 and 4 in scheme D.
- The carrier girders and the columns cannot follow D+A's schedule: on D+A's own sizes MIDAS gives 58 members over
  1.0 (the W21x44 carriers 5.26, 3.65, 3.48, 3.01; 22 of the 25 W8x40 column elements, up to 2.06).
- The D+A copy carries one section without the 0.8 stiffness factor (its drift is slightly low); its strength check
  is not affected by much.

**Files:** `JB Dumaguete rework E.mgbx` (analysed, saved, open in MIDAS at the end);
`JB Dumaguete rework E - soil springs x0.5 (what-if).mgbx`. Scripts: `size_E.py`, `apply_assign.py`, `midas_scc.py`,
`bound_E.py`.

**Not done:** deflection under live load alone, connection and panel-zone checks, the pushover (LS at the design
earthquake, CP at the maximum considered one), the response-spectrum drift.

## Scheme F: the carrier girders lowered (2026-12-14)

User, after "does scheme E address Abi's comment on the sections": "yes, lower that section". File
`Midas/rework/JB Dumaguete rework F.mgbx` (a copy of scheme E; scheme E is unchanged). Plan: `docs/rework_F_plan2F.png`.

**What makes the carriers heavy** (`scripts/rework/carrier_map.py`, 1.2D + 1.6L):

- **Not the planted columns.** Their axial load is 49, 66, 7 kN compression and 22 kN tension: the roof is light. The
  earlier note here that the carriers "carry the planted columns" was wrong on the cause.
- The second floor over a ground floor with no columns between x = 6.1 and x = 16, y = 0.1 to 16.1:
  - y = 4.3: one girder from x = 2.15 to 16.00, **13.85 m**, resting 0.58 m south of the columns at (2.15, 4.88) and
    (16, 4.88). 1,171 kN on it.
  - x = 14.5 (the upper storey's east line, 1.5 m inside the ground-floor columns on x = 16): **11.80 m** from the
    y = 4.3 girder to the y = 16.1 girder, taking the y = 8.4 girder's end reaction (258 kN) at 4.1 m.
  - **The 1.5 m piece from (14.5, 8.4) to the column at (16, 8.4) is pinned at both ends, so it carries nothing**
    (MIDAS ratio 0.00; it was a W18x143 in REV-J3). The y = 8.4 girder therefore hangs on the x = 14.5 carrier, which
    passes its load to the y = 4.3 and y = 16.1 girders, 1.5 m from the columns it could have reached directly.

**The change** (`scheme_F.py`; no column added, no member moved): the y = 8.4 girder runs through the joint at
(14.5, 8.4) to the column at (16, 8.4), 9.9 m, pinned at the two columns; the x = 14.5 member becomes two simple
spans (4.1 m and 7.7 m) framing into it. In the model: the release at the J end of element 2562 and at the I end of
2563 removed, releases added at the J end of 2535 and the I end of 2574; design member 12 = 2558 to 2563, member 47 =
2535, new member 75 = 2574 + 2809.

| Line | Scheme E | Scheme F | MIDAS ratio / deflection in F |
|---|---|---|---|
| y = 4.3, x 6.1 to 16 (9.9 m of the 13.85 m girder) | W24x192 | **W24x162** | 0.90 / 0.70 |
| y = 4.3, x 2.15 to 6.1 (3.95 m) | W24x146 | **W24x131** | 0.86 / 0.17 |
| x = 14.5, y 4.3 to 16.1 | W24x146, 11.8 m | **W12x22 (4.1 m) + W21x44 (7.7 m)** | 0.71 / 0.47 and 0.65 / 0.48 |
| y = 16.1, x 6.1 to 16 (9.9 m) | W24x117 | **W24x104** | 0.90 / 0.70 |
| y = 8.4, x 6.1 to 16 | W24x84 (8.4 m) + W21x44 piece | **W24x117, 9.9 m** | 0.88 / 0.68 |
| Carrier steel | 9.1 t | **7.0 t** (REV-J3 12.9 t) | |

| | Scheme D | Scheme E | **Scheme F** |
|---|---|---|---|
| Steel, t | 59.10 | 54.54 | **52.47** (-23.1 % on REV-J3's 68.23) |
| MIDAS check: members over 1.0 | 0 of 206 | 0 of 206 | **0 of 206** (highest 0.996, W12x16) |
| Slenderness / deflection flags | 1 / 2 | 0 / 2 | 0 / 3 (columns, see below) |
| Drift X, GF / upper (limit 0.025) | 0.0223 / 0.0218 | 0.0212 / 0.0219 | 0.0210 / 0.0219 |
| Drift Y | 0.0152 / 0.0166 | 0.0158 / 0.0177 | 0.0157 / 0.0176 |
| Rayleigh T, X / Y (s) | 0.662 / 0.550 | 0.65 / 0.56 | 0.65 / 0.56 |
| Lowest column / beam ratio | 1.17 | 1.16 | 1.16 |

- **Columns on x = 16:** (16, 8.4) W24x76 0.72 -> 0.80 (the girder now lands on it: 452 kN at 1.2D + 1.6L);
  (16, 4.88) W18x60 0.81 -> 0.72; (16, 16.1) 0.61.
- **Footings** (`soil_pressure.py F`): the footing under (16, 8.4) is 2.90 x 2.90 and reads 97.9 kPa peak, 92.2 average
  under D + L (limit 123). Highest gravity pressure 120.8 kPa (121.6 in scheme D). The footing under (0.1, 6.65) and
  (2.15, 4.88) peaks at 140.4 kPa in 203-12 (135.6 in scheme D, limit 123) and 153.2 in 203-18 (147.0, limit 164):
  the exceedance of the foundation review, 3.5 % higher. No spring in tension in the service combinations.
- **Deflection flags:** the same two planted columns (14.3 and 14.0 mm against 13.3) and (0.1, 6.65) upper storey at
  13.3 / 13.3; MIDAS's height / 300 sway allowance under `sS014`, as in scheme E.
- The unbraced-length and beam-bracing notes of scheme E apply unchanged.

**What is left over 143 lb/ft:** the W24x162 (9.9 m) and, under it, the W24x131 (3.95 m): the 13.85 m girder on y = 4.3.
Nothing in the present layout shortens it.

**What-if, a ground-floor column under that girder at grid x = 6.1** (`whatif_column.py`, a vertical prop at the
second-floor node (6.1, 4.3), 0.58 m south of the planted column at (6.1, 4.88); the column's shortening and its
footing are not modelled, so an upper bound; outside screen only, MIDAS's check not run on it):

- Girder moments drop from 1,596 to 749 kN.m (hogging at the prop) and 597 (span): **W24x94 on both pieces** (screen
  0.81 and 0.90; W24x84 0.92 on the long piece).
- The column would carry 674 kN at 1.2D + 1.6L, 502 kN under D + L: a footing of about 4.1 m2 at 123 kPa.
- About -1.2 t of girder against roughly +0.4 t of column: about 51.7 t, and **nothing above W24x117 in the building**.
- File `JB Dumaguete rework F - column under (6.1, 4.3) (what-if).mgbx`. It needs the architect: the column stands
  inside the ground floor, on the x = 6.1 column line.

**Files:** `JB Dumaguete rework F.mgbx` (analysed, saved, open in MIDAS at the end). Scripts: `carrier_map.py`,
`scheme_F.py`, `scheme_F_assign.json` (through `apply_assign.py`), `whatif_column.py`.

## Scheme G: a second sizing pass on scheme F (2026-12-14)

User, 2026-12-14: "lower the section more". Scheme F with every member that still had room taken one step down, in a
copy (`JB Dumaguete rework G.mgbx`); scheme F is untouched. Framing and releases as scheme F.

**Method.** `size_pass2.py F`: per design member, the next lighter shape whose predicted MIDAS ratio (MIDAS ratio of
scheme F x outside screen of the new shape / of the present one, same forces) is at most 0.92 and deflection at most
0.95. Moment-connected beams along X were left alone: the X drift has no room. Columns: the lines whose web is along Y
(they bend about the strong axis in the Y frames, where drift had room: 0.0176 against 0.025) went one weight down;
the X-frame columns stay.

**Changes, scheme F -> G (25 members, -1.70 t):**

| From | To | Members | Length (m) | kg | MIDAS ratio now (max) |
|---|---|---|---|---|---|
| W24x76 column | W24x68 column | 10 | 43.3 | -515 | 0.78 |
| W18x60 column | W18x50 column | 7 | 30.8 | -458 | 0.82 |
| W21x44 | W16x26 | 2 | 12.3 | -331 | 0.85 |
| W18x71 | W21x44 | 1 | 4.8 | -192 | 0.68 |
| W12x22 | W12x16 | 2 | 7.6 | -67 | 0.69 |
| W21x44 | W18x35 | 1 | 4.8 | -64 | 0.90 |
| W18x60 | W18x50 | 1 | 3.5 | -52 | 0.77 |
| W16x26 | W12x22 | 1 | 3.3 | -20 | 0.49 |

**Tried and put back (error -> working):**

1. Roof frame beams along X, M50 and M58, W21x44 -> W16x26 (-0.42 t): upper-storey X drift 0.0219 -> 0.0229. Put back.
   (In scheme E a heavier shape on the same two beams did not change the drift; a lighter one does.)
2. All 15 Y-frame W24x76 lines to W24x68: column / beam ratio at (0.1, 12.43) fell to 1.19, column (16, 8.4) rose to
   0.91, and MIDAS flagged 6 columns on the height / 300 sway allowance (east face 13.7 mm against 13.3). Columns at
   (0.1, 12.43), (16, 21.15) and the ground storey of (16, 8.4) put back to W24x76: 3 flags, ratio 1.36.
3. Frame beam M49 on the east line W21x44 -> W18x35: the W21x55 beside it (M32) went to 0.999. Put back.
4. Roof frame beams M65 (W21x44 -> W16x26) and E2760 (W16x26 -> W12x22) on the west line: W21x55 0.99 and W16x26 0.98
   next to them. Put back: 0.96 and 0.96.
5. East-face frame beam M74, W21x55 -> W21x50: not taken (it frames the girder at (16, 8.4); kept for the flange).

**Result** (`extract.py G`, `rayleigh.py G`, `scwb.py G`, `midas_scc.py G`, `soil_pressure.py G`, `bound_soft.py`):

| | Scheme E | Scheme F | Scheme G |
|---|---|---|---|
| Steel (t) | 54.54 | 52.47 | **50.77** |
| Against REV-J3 (68.23 t) | -20.1 % | -23.1 % | **-25.6 %** |
| MIDAS check, members over 1.0 | 0 of 206 | 0 of 206 | **0 of 206** |
| Highest ratio / over 0.90 / median | 0.996 / 15 / 0.50 | 0.996 / 15 / 0.49 | 0.996 / 16 / 0.51 |
| Slenderness flags | 0 | 0 | 0 |
| Deflection flags | 2 | 3 | 3 |
| Drift X, GF / upper (limit 0.025) | 0.0212 / 0.0219 | 0.0210 / 0.0219 | 0.0211 / 0.0220 |
| Drift Y | 0.0158 / 0.0177 | 0.0157 / 0.0176 | 0.0165 / 0.0188 |
| Rayleigh T, X / Y (s) | 0.65 / 0.56 | 0.65 / 0.56 | 0.65 / 0.57 |
| Lowest column / beam ratio | 1.16 | 1.16 | 1.16 at (0.1, 6.65); next 1.22 at (6.1, 21.15) |
| Soil springs x 0.5: drift X, T | 0.0237, 0.68 s | not run | 0.0238, 0.68 s |

- **Deflection flags** (MIDAS's height / 300 sway allowance under `sS014`): the two planted columns (14.5, 4.3) 14.4 mm
  and (6.1, 4.88) 14.2 mm, and (0.1, 6.65) upper storey 13.5 mm, against 13.3.
- **Members above 0.95 in MIDAS's check: 8** (W12x16 0.996 x 2, as since scheme D; W18x35 0.97; W16x26 0.96 x 4;
  W21x55 0.96). Little room is left in the beams of this layout; the trials above show where the next step goes over.
- **Footings:** highest gravity pressure 121.0 kPa (limit 123). The footing under (0.1, 6.65) and (2.15, 4.88) peaks at
  141.9 kPa in 203-12 (scheme F 140.4, scheme D 135.6, limit 123), 146.6 in 203-13 and 154.9 in 203-18 (limit 164);
  203-16 reads 124.1 at F09 (126.0 in scheme D). No spring in tension in the service combinations (lowest 3.8 kPa).
- **Sections in use: 21** (15 beam shapes, 6 column shapes; scheme F has 14 + 4): W18x50 (beam and column) and the
  W24x68 column are new; W18x60 and W18x71 beams are down to 2 and 1 members. More shapes to buy and detail than F.
- **Flange slenderness bf / 2tf of the new shapes:** W24x68 7.67, W18x50 6.58 (W21x44 7.22, W16x26 7.97, W21x55 7.87
  already in use). The seismic compactness limit is not in the hub's notes (AISC 341-16 has no clause notes yet):
  still to check.
- **Not changed:** the carriers (W24x162, W24x131, W24x117, W24x104). The W24x162 and W24x131 on y = 4.3 are still the
  only members above 143 lb/ft, and only the ground-floor column of the scheme F what-if lowers them.
- The unbraced-length note of scheme E applies unchanged: MIDAS checks a member with no `LENG` record on its element
  length.

**Files:** `JB Dumaguete rework G.mgbx` (analysed, saved, open in MIDAS at the end);
`JB Dumaguete rework G - soil springs x0.5 (what-if).mgbx`. Scripts: `size_pass2.py`, `bound_soft.py`,
`scheme_G_assign.json` (through `apply_assign.py`, on a copy of scheme F).

## Pushover or time history for the check of scheme G (2026-12-14)

User, 2026-12-14: "base on the result pushover or THA is better?" Eigenvalue analysis added in a copy
(`JB Dumaguete rework G - higher-mode test (what-if).mgbx`; scheme G itself has no eigenvalue case), `higher_modes.py G`:

| Mode | T (s) | X mass % | Y mass % | Rotation mass % |
|---|---|---|---|---|
| 1 | 0.649 | 92.3 | 1.0 | 0.8 |
| 2 | 0.575 | 1.5 | 90.6 | 1.0 |
| 3 | 0.422 | 1.1 | 2.0 | 90.8 |
| 4 | 0.298 | 2.8 | 1.4 | 5.3 |
| 5 | 0.179 | 0.7 | 3.2 | 0.4 |
| 6 | 0.154 | 0.2 | 0.0 | 0.1 |

- The eigen periods confirm the Rayleigh ones (0.65 / 0.57 s). All six modes sit on the plateau of the NSCP spectrum
  (0.143 to 0.716 s), so each mode's base shear is in proportion to its mass.
- **ASCE 41-17 Sec. 7.3.2.1 higher-mode test** (storey shear with the modes for 90 % of the mass against the first
  mode alone, limit 1.30; here all six modes, CQC 5 %, NSCP DBE spectrum): X 1.008 (ground storey) and 1.025 (upper
  storey); Y 1.008 and 1.037. Higher modes are not significant: the pushover alone is permitted on this test.
- The other test of Sec. 7.3.2.1, strength ratio against its maximum, needs the pushover curve itself.
- Storey masses 393.0 (2F) and 47.4 (roof) kN.s2/m: the roof is 11 % of the mass.
- Conclusion given to the user: pushover first (both directions and senses, DBE and MCE); time history only if the
  strength-ratio test fails or the reviewer asks for the NSCP Sec. 208.5.3.6.3 route.

## Scheme H: pedestals and footing beams reduced (2026-12-14)

User, 2026-12-14: "reduced the size of the pedastal and footing beam". Scheme G with a new pedestal and footing (tie)
beam schedule, in a copy (`JB Dumaguete rework H.mgbx`); the steel is scheme G's, and scheme G is untouched.

**What governs each** (`fdn_forces.py G`, 111 concrete strength combinations):

- **Pedestals** (25, all 600 x 800): strength is far from governing (Pu at most 1,042 kN, moment 130 kN.m, shear
  216 kN). The size is set by the steel column standing on it and by the footing-beam bars passing through it.
- **Footing beams** (35 spans at -0.60, 0.35 Ig): they are what fixes the column bases, because the pedestals are pinned
  at the footing top. On strength alone they could be 250 x 400 to 350 x 650 (-39 % concrete, `fdn_size.py G`); with
  those sizes the ground-storey drift is 0.0261 and the period 0.71 s (the limit drops to 0.020 at 0.70 s). **They are
  sized by stiffness, not strength.**

**Trials (error -> working), drift X ground / upper storey, Rayleigh period X / Y:**

| Trial | Change | Drift X | T X / Y (s) | Reading |
|---|---|---|---|---|
| G | - | 0.0211 / 0.0220 | 0.646 / 0.573 | reference |
| H1 | strength-minimum beams, pedestals reduced | 0.0261 / 0.0231 | 0.71 / 0.67 | fails |
| H2 | pedestals reduced only | 0.0212 / 0.0221 | 0.65 / 0.58 | the pedestal reduction costs nothing |
| H3 | H1 with the 9 X-frame beams kept | 0.0227 / 0.0221 | 0.66 / 0.67 | Y too soft |
| H4 | every frame beam 300 wide at its present depth | 0.0235 / 0.0223 | 0.68 / 0.60 | X too soft |
| H5 | X-frame beams 300 x 750 (equal stiffness) | 0.0224 / 0.0222 | 0.66 / 0.60 | springs x 0.5: 0.0250, 0.70 s, on the limit |
| H6 | X-frame beams 300 x 800, the short ones 300 x 700 | 0.0214 / 0.0219 | 0.645 / 0.597 | holds, but two beams at span / depth 3.6 and 3.8 |
| **H** | the short X beams and two stubs 450 x 550; six sizes | **0.0218 / 0.0221** | **0.649 / 0.595** | adopted |

**Schedule of scheme H:**

| Member | Scheme G | Scheme H | Count |
|---|---|---|---|
| Pedestal under a W24 column | 600 x 800 | **500 x 800** (800 along the column depth) | 17 |
| Pedestal under a W18 column | 600 x 800 | **500 x 650** | 8 |
| Footing beam, Y direction | 400 x 700 | **300 x 700** | 11 spans |
| Footing beam, X-frame lines | 400 x 700 | **300 x 800** | 6 |
| Footing beam, x = 0.1 and 6.1 from y = 6.65 / 8.4 to 12.43 | 500 x 800 | **300 x 800** | 2 |
| Footing beam, 6.9 m and 7.7 m spans | 400 x 700 | **350 x 750** | 2 |
| Footing beam, short spans (1.75 to 3.15 m) | 500 x 550 | **450 x 550** | 4 |
| Footing beam, the two 9.9 m ties | 300 x 500, 300 x 700 | **450 x 550** | 2 |
| Footing beam, light Y-direction | 300 x 500 | **300 x 400** | 3 |
| Footing beam, light X-direction | 300 x 500 | 300 x 500 (kept) | 5 |

Concrete: pedestals 15.6 -> 12.2 m3 (-22 %, 1.3 m above the footing); footing beams 39.0 -> 33.8 m3 (-13 %); together
54.6 -> 46.0 m3 (-16 %). Six beam sizes (five in scheme G).

- **Why the X-frame beams are deeper, not shallower:** their stiffness has to be held, so the saving is in the width
  (400 -> 300) and the depth goes up 100 mm. 300 x 800 has 12 % more stiffness than 400 x 700 on 14 % less concrete.
- **The two 9.9 m ties go up, not down:** NSCP 2015 Sec. 418.13.3.2 (p. 4-127; vault note `NSCP2015-418.13`, draft)
  asks a smallest side of clear span / 20, 450 mm at most. They were 300 wide (item 5 of the foundation review).
  The 6.9 m and 7.7 m spans need 305 and 345: hence 350.

**Checks on scheme H:**

| | Scheme G | Scheme H |
|---|---|---|
| Drift X, ground / upper (limit 0.025) | 0.0211 / 0.0220 | 0.0218 / 0.0221 |
| Drift Y | 0.0165 / 0.0188 | 0.0175 / 0.0192 |
| Rayleigh T, X / Y (s) | 0.646 / 0.573 | 0.649 / 0.595 |
| Soil springs x 0.5: drift X, T | 0.0238, 0.681 s | 0.0244, 0.686 s |
| MIDAS steel check, members over 1.0 | 0 of 206 | 0 of 206 (highest 0.996; the same 3 sway flags) |
| Lowest column / beam ratio | 1.16 | 1.16 |
| Soil pressure, D + L (limit 123 kPa) | 121.0 | 119.3 |
| Soil pressure, 203-12 / 203-18 | 141.9 / 154.9 | 138.1 / 150.9 |
| Lowest node pressure (no tension) | 3.8 kPa | 2.4 kPa |

- **Footing beams, outside screen** (`fdn_size.py H`, f'c 20.7, fy 414, d = h - 75): all 35 pass. Steel ratio at most
  0.0061 (limit taken 0.010; 11 of them are at the minimum 0.0034), shear stress at most 1.24 MPa on the full section
  (2.27 with stirrups), capacity shear from the probable moments at most 1.36 MPa (3.00).
- **Pedestals, outside screen** (`ped_screen.py H`, 1 % steel, the two moment ratios added): axial at most 0.23,
  moment at most 0.54 (the 650 x 500 under the W18x60 at (6.1, 25.8)), shear stress 0.95 MPa (above the 0.77 of the
  concrete alone, so ties carry part).
- **Bars through a 500 pedestal:** 25 mm at most (20 bar diameters, Sec. 418.8.2.3); a hooked 25 mm bar needs 421 mm
  (Sec. 418.8.5.1), 425 available. Vault note `NSCP2015-418.8`, draft.
- **Span / depth under 4** (Sec. 418.6.2.1) on five short stubs of 0.75 to 2.05 m, as in scheme G.
- **Not checked:** the pedestal sizes against the base-plate detail (not in the files here: 500 x 800 leaves about 90 mm
  beyond a W24's depth at each end and 135 mm beyond its flange tips); no reinforcement design; MIDAS's concrete design
  was not run; the pedestal weights in case `FDN` are still those of 600 x 800 (3 to 6 kN high on each), the beam
  weights follow the new sizes (case `FDN` 1,812.9 kN).

**Files:** `JB Dumaguete rework H.mgbx` (analysed, saved, open in MIDAS at the end);
`JB Dumaguete rework H - soil springs x0.5 (what-if).mgbx`. Scripts: `fdn_forces.py`, `fdn_size.py`, `apply_fdn.py`,
`ped_screen.py`, `scheme_H_assign.json`.

## Fixed supports at level 0, and scheme I: five beam shapes (2026-12-14)

User, 2026-12-14: "save new model ( remove the foundation and replace with fixed support) at level 0", "these section
should be lower" (W24x117, W24x103_col, W24x162, W24x131, W24x104 marked in the section list), "and section are too
many", "make the beam section reduced to 5 only".

**Two new models, both without the foundation** (25 fixed supports `1111110` at z = 0; 226 nodes, 359 steel elements;
load cases `FDN`, `SOIL`, `WALLG` gone from the model and from all 697 combinations; stories 1F 0.00, 2F 3.95, Roof 7.95):

- `JB Dumaguete rework H - fixed supports at level 0.mgbx`: the steel of scheme H unchanged (21 sections).
- `JB Dumaguete rework I - fixed supports at level 0.mgbx`: scheme I, 8 sections.

**Scheme I sizes** (A36, W24 cap, framing and end connections as scheme H):

| | Shape | Where | Length or count |
|---|---|---|---|
| Beam | W12x16 | secondary beams | 286.8 m |
| Beam | W16x26 | heavier secondary beams, light frame beams | 165.1 m |
| Beam | W18x46 | frame beams and girders up to 7.7 m | 139.5 m |
| Beam | W24x62 | grid A, y 2.02 to 12.43 (second floor); the two south roof frame beams (grids 10 and 11) | 24.8 m |
| Beam | W24x162 | the four carrier girders: grid 11 B to G (13.85 m), grid 8 C to G, grid 6 C to G | 33.6 m |
| Column | W24x76 | every W24 column but C09 | 28 storeys |
| Column | W24x84 | C09 at (0.1, 6.65), both storeys | 2 storeys |
| Column | W18x50 | every W18 column | 11 storeys |

**What came down and what did not.** Columns, by storey: W24x103 -> W24x76 (6) and W24x84 (2, C09); W24x94 -> W24x76 (3);
W18x60 -> W18x50 (4); W24x68 -> W24x76 (10, these go up, to have one W24 column shape). The carrier girders did not come down: W24x162 on the 13.85 m girder is set by gravity (1.2D + 1.6L, MIDAS
ratio 0.90, W24x146 predicted 1.01), and with five shapes the other three carriers (W24x131,
W24x117, W24x104) join it at W24x162 instead of getting a shape of their own. A sixth shape, W24x117 on the grid 8 and
grid 6 girders, would save about 1.3 t (predicted ratios 0.88 and 0.80; not run). Lower than W24x162 on grid 11 needs a
ground-floor column at C / 11, composite design of the girder, or a higher steel grade.

**Checks** (limit on drift 0.025 with T < 0.70 s; MIDAS steel check = `/post/STEELCODECHECK`):

| | H on footings | H, fixed at 0 | **I, fixed at 0** | I on the footings (what-if) |
|---|---|---|---|---|
| Steel (t) | 50.77 | 49.13 | **49.98** | 51.50 |
| Sections in the model | 21 steel | 21 | **8** | - |
| Drift X, ground / upper | 0.0218 / 0.0221 | 0.0096 / 0.0189 | **0.0136 / 0.0232** | 0.0272 / 0.0267 |
| Drift Y, ground / upper | 0.0175 / 0.0192 | 0.0099 / 0.0158 | **0.0103 / 0.0156** | 0.0183 / 0.0191 |
| Rayleigh T, X / Y (s) | 0.649 / 0.595 | 0.40 / 0.41 | **0.48 / 0.41** | 0.73 / 0.60 |
| MIDAS steel check, over 1.0 | 0 of 206 | 0 of 206 | **0 of 206 (highest 0.92)** | 2 of 206 (1.03) |
| MIDAS sway flags (h / 300) | 3 | 0 | **5 (15.0 against 13.3 mm)** | 20 |
| Static base shear (kN) | 780.3 | 770.5 | **772.7** | - |

- **Scheme I passes only on fixed supports.** On the footings as modelled (soil springs) its X drift is 0.027 against
  0.025 and the X period passes 0.70 s, where the limit drops to 0.020. Fixed at the steel bases (z = -0.60), the
  scheme H steel already drifts half as much at the ground storey as on the footings (0.0117 against 0.0218): the
  footing rotation is half of that storey's drift.
- Scheme I weighs 0.85 t more than the scheme H steel on the same supports: five beam shapes cost 2.1 t of beam
  (31.05 -> 33.17 t), the columns give back 1.3 t.
- **Column / beam ratio at C09**, grid A / 9: 0.81 with both beams on grid A at expected strength (1.1 Ry Mp). The south
  one is a 4.63 m cantilever (tip pinned to a W12x16) that sway cannot hinge; counted at its largest moment, 464 kN.m,
  the ratio is 1.12. All other joints 1.17 or more. With both beams at full strength the joint needs W24x103.
- The 5 sway flags are MIDAS's own h / 300 on the upper columns at the south end, not the code drift. That end of the
  roof is carried in X by two planted columns (bases pinned in the model) and their roof beams, pinned at the far end.
- Reactions = applied (DL 1,558.0, SDL 1,554.5, WALL 861.7, LL 1,724.5, LLS 385.8, LR 254.3 kN); no warnings in the `.XOUT`.
- MIDAS regenerated the stories (see `docs/mapi/STORY.md`): the second floor's accidental eccentricity in X is now
  0.835 m (5 % of 16.7 m, the members at x = -0.70 counted), was 0.795.
- apec-mcp-verify on scheme I: G1, G2, B1, S1, M1, D1 pass. B2 fails on 4 joints where every member is pinned (nodes
  2541, 2649, 2654, 2684) and S2 on the material reading 0 unit weight. Neither is from this step: the same releases are in the scheme F data
  (the joints hold through the torsion of the beams; the analysis gives no warning), and the material is the database
  A36 (`P_TYPE 1`, no `DEN` field for the checker to read; MIDAS does weigh it, the DL reaction follows the tonnage).
- **Not done:** no foundation in these two models, so no soil pressure or footing-beam check goes with scheme I; base
  plates and anchor rods for fixed bases not designed; pushover not run.

**BIM reference:** `docs/bim_reference/JB_Dumaguete_Sibulan_REV-K_BIM_REFERENCE_STEEL_2026-12-14.pdf`, 4 sheets
(changes, second-floor plan, roof plan, schedule of the spans that change), REV-J3 shape > new shape and nothing else
(user: "not more details note, just direction section changes"). "REV-K" is a label chosen here. The "from" side is the
REV-J3 reference PDF of 2026-12-05 as issued, which differs from the MIDAS model of 2026-12-10 on 19 column storeys and
11 beam spans. All 359 elements checked against the model. Three edge members at x = -0.70 are in the model and not in
the REV-J3 list ("not listed").

**How the foundation came off** (`strip_foundation.py`, `fixed_base.py`): rigid links, plates, pedestals and footing
beams deleted one `DELETE` at a time, then the 2,480 nodes left below level 0 (they take their springs, supports and
nodal loads with them), about 40 minutes in all; bases moved from -0.60 to 0, fixed; combinations rewritten.

**Files** (`Midas/rework/`): the two models above; `JB Dumaguete rework I - sizes on the footings (what-if).mgbx`.
Scripts in `scripts/rework/`: `strip_foundation.py`, `fixed_base.py`, `size_pal.py` (lightest set of N shapes),
`apply_shapes.py`, `trial.py`, `anal.py`, `scc_watch.py`, `check_all.sh`, `whatif_on_foundation.py`,
`scheme_I_assign.json`; `scripts/rework/bimref/` (REV-J3 lists, `snap.py`, `data.py`, `make_bimref.py`).

## Scheme J: ground-floor column at C / 11, carrier girders W24x117 (2026-12-14)

User, 2026-12-14: "Yes, add column" (to: a ground-floor column at grid C / 11 so the W24x162 girders can come down).
File `JB Dumaguete rework J - fixed supports at level 0.mgbx`, a copy of scheme I; scheme I is left as it was.

**The column** (`add_column.py`): W18x50, a shape already in the list, from a new fixed support at (6.10, 4.30, 0) to the
second-floor node where the two pieces of the grid 11 girder meet (element 2815, base node 2708). Web along grid 11
(`ANGLE 0`). The girder runs over it: the column top is released in bending. It stands 0.58 m south of the planted roof
column at (6.10, 4.88), not under it.

**What it does to the girders** (MIDAS ratios with W24x162 still in, then the lightest shape that passes at 0.95):

| Girder | Before | With the column | Passes at |
|---|---|---|---|
| Grid 11, B to C (3.95 m) | 0.90 as part of the 13.85 m span | 0.35 (-607 kN.m over the column) | W24x68 |
| Grid 11, C to G (9.90 m) | 0.90 | 0.34 (+624 kN.m) | W24x68 |
| Grid 8, C to G (9.90 m) | not affected by the column | 0.63 (1,084 kN.m) | W24x117 (0.90; W24x104 1.01) |
| Grid 6, C to G (9.90 m) | not affected by the column | 0.58 (995 kN.m) | W24x104 (0.94) |

The column only relieves grid 11. With five beam shapes the heavy one is now set by the grid 8 girder: **W24x117 on all
four carriers** (W24x162 is gone). The grid 11 girder itself would pass at W24x68, as a sixth shape (about -1.0 t more).

**Scheme J sizes:** beams W12x16, W16x26, W18x46, W24x62, W24x117; columns W24x76, W24x84 (C09), W18x50 (12 storeys
with the new one). 8 sections. **48.02 t** (scheme I 49.98: girders -2.25 t, column +0.29 t).

**Checks** (fixed supports at level 0):

| | Scheme I | **Scheme J** |
|---|---|---|
| Drift X, ground / upper (limit 0.025) | 0.0136 / 0.0232 | **0.0129 / 0.0229** |
| Drift Y, ground / upper | 0.0103 / 0.0156 | **0.0102 / 0.0155** |
| Rayleigh T, X / Y (s) | 0.48 / 0.41 | **0.47 / 0.41** |
| MIDAS steel check, over 1.0 | 0 of 206 (highest 0.92) | **0 of 207 (highest 0.92; W24x117 0.89; new column 0.76)** |
| MIDAS sway flags (h / 300) | 5 | **3** (14.8, 14.6, 13.9 against 13.3 mm) |
| Lowest column / beam ratio | 0.81 at C09 (1.12 with the cantilever at its moment) | the same |
| Static base shear (kN) | 772.7 | **768.8** |

- Reactions = applied: DL 1,537.7, SDL 1,554.5, WALL 861.7, LL 1,724.5, LLS 385.8, LR 254.3 kN. No warnings in the `.XOUT`.
- **New column, base reactions:** DL 120.3, SDL 99.7, WALL 84.6, LL 174.4 kN: 479 kN under D + L, 645 kN under
  1.2D + 1.6L. Under the X earthquake case its fixed base takes 20.6 kN and 86.9 kN.m (it bends as a cantilever with the
  storey drift). A footing of about 3.9 m2 at 123 kPa: **not designed, and not in any model.**
- apec-mcp-verify: as scheme I (G1, G2, B1, S1, M1, D1 pass; B2 on the same four pinned joints; S2 on the database A36).
- **Not done:** scheme J on the footings model (scheme I failed X drift there, and J has the same frame stiffness);
  the footing and base plate of the new column; the architect's acceptance of a column inside the ground floor.
- MIDAS asked for the story data again after the one new node; regenerated, same values (`docs/mapi/STORY.md`).

**BIM reference:** `docs/bim_reference/JB_Dumaguete_Sibulan_REV-L_BIM_REFERENCE_STEEL_2026-12-14.pdf` (the new column in
green on sheet 2). REV-K is scheme I, without the column.

**Files:** `scripts/rework/add_column.py`, `dlg.py`, `scheme_J_assign.json`, `groups_J.json` (member groups with the new
column), `check_all.sh <tag> J`; `scripts/rework/bimref/framing_changes_J.json`, `snap_scheme_J.json`.

## Scheme K: chevron braces inside the walls, small columns (2026-12-16)

User, 2026-12-16: "add brace without affect the architectural to reduce the section"; "client want to maintain the smaller
section similar to reference plan" (City di Mare set, `ST_JB-CITY DI MARE V2_05-14-2026.pdf`); "bracing make it consistent to
chevoron". File `JB Dumaguete rework K - fixed supports at level 0.mgbx`, a copy of scheme J; scheme J is left as it was.

**Braces: six chevrons (inverted V), 12 legs, ASTM A500 Gr. B, in walls that are solid on the 12-01 plans:**

| Line | Bay (m) | Storey | Section | Apex |
|---|---|---|---|---|
| C (x 6.10) | y 8.40 to 12.43 | ground and upper | HSS100x100x8 | y 10.42 |
| C (x 6.10) | y 12.43 to 16.40 | ground | HSS100x100x8 | y 14.45 |
| A (x 0.10) | y 12.43 to 16.40 | ground | HSS100x100x8 | y 14.42 |
| G (x 16.00) | y 21.15 to 25.80 | ground | HSS100x100x8 | y 23.44 |
| 1 (y 25.80) | x 1.70 to 6.10 | ground | HSS100x100x9 | x 3.96 |

A, C and the rear wall were also checked on the LEFT and REAR elevations. **There is no right-side elevation in the set:
the bay on G is confirmed from the plans only.** There is no solid wall along X near the front. The only
one on the upper storey is the 6.9 m rear bay (x 9.10 to 16.00): not braced, the frames pass drift there without it.

**Sizes:** the 30 column storeys in W24x76 / W24x84 are gone: the 42 storeys are **W12x50 (24, depth along Y) or W18x50 (18, depth along X)**; beams
keep the five shapes W12x16, W16x26, W18x46, W24x62, W24x117. W12x50 is the City di Mare column. Orientation unchanged.

| Steel (t) | Scheme J | **Scheme K** |
|---|---|---|
| Columns | 17.11 | **12.40** |
| Beams | 30.91 | **34.14** |
| Braces | - | **1.27** |
| Total | 48.02 | **47.81** |

The columns lose 4.7 t (28 %), but the 25 m of beam over the chevrons go from 1.17 to 4.36 t, so **the total is about the same**.

**Why those beams are W24x117:** NSCP 2015 526.4.1 makes the beam over an inverted V carry gravity without the brace plus
the unbalanced force when one leg yields (Ry Fy Ag) and the other has buckled (0.3 Pn): 933 to 1,055 kN at midspan here.
The reference detail (HSS250x100x9 under a light beam) does not meet this on our arithmetic, its tube is above the
seismic width limit (b/t 26.9 against 16.1), and it would ask about 2,000 kN.m of the beam.

**What cannot follow the reference:** the 9.9 m carriers stay W24x117 (City di Mare's longest beam is about 6.7 m).

**Earthquake system (changes the supervised combinations, to be confirmed by the engineer):**
- Along Y the chevrons are the system (SCBF building frame): **R 6.0**. Along X, dual SMRF + SCBF: **R 7.0**.
- The static cases stay at R 8 (`/db/SEIS` is not writable), so the E terms of `LCOM-GEN`, `LCOM-STEEL` and `LCOM-CONC` are
  multiplied by 8/7 for X and 8/6 for Y (`combo_R.py`, `combo_XY.py`). Design base shear 770.3 x 8/7 = 880 kN in X,
  x 8/6 = 1,027 kN in Y.
- Dual condition of 208.4.6.4 checked on a copy without braces: the frames alone under 25 % of the X base shear, no member
  over 1.0 (columns 0.76 at most).
- With R 6.0 in both directions five members were over (1.01 to 1.13, front columns and one W12x16).

**End connections changed from scheme J:** moment to pinned on the second floor at A / y 12.43 (both sides), A / 16.40 (south),
A / 21.15 (south), C / 8.40 (south), C / 16.40 (north), G / 21.15 (south side only), (9.10, 17.85) and (9.10, 25.80) (west side), and
the roof span on C from 8.40 to 12.43 at both ends. Pinned to moment: the beam on C is continuous over (6.10, 4.88); the foot of
the planted column (14.50, 4.30) is fixed to the girder about its strong axis.

**Checks** (fixed supports at level 0):

| | Scheme J | **Scheme K** |
|---|---|---|
| Drift X, ground / upper (limit 0.025) | 0.0129 / 0.0229 | **0.0186 / 0.0234** |
| Drift Y, ground / upper | 0.0102 / 0.0155 | **0.0057 / 0.0093** |
| Rayleigh T, X / Y (s) | 0.47 / 0.41 | **0.48 / 0.30** |
| MIDAS steel check, over 1.0 | 0 of 207 (highest 0.92) | **0 of 218 (highest 0.98, W18x50 at (10.54, 0.10))** |
| Braces, compression | - | **0.85 by hand, 0.80 in MIDAS** |
| Brace KL/r (limit 100) and b/t (limit 16.1) | - | **94 and 10.4** |
| Beams over the chevrons, 526.4.1 | - | **0.94 at most** |
| Columns, axial with overstrength (521.3) | - | **0.58 at most** |
| Redundancy factor | - | **1.0** |
| MIDAS sway flags (h / 300) | 3 | **13** (default sway allowance, not the NSCP drift check) |

- KL is the clear length: centre to centre less 1.05 m for the gussets (0.60 m at the foot, 0.45 m at the apex). On the full
  length KL/r is 118 to 123 and fails. **The gussets must be detailed to give that length.**
- Column / beam ratio: 1.21 or more at the moment-frame joints. Below 1 at C09 and (6.10, 21.15) (cantilever beams) and at
  (16.00, 21.15) (beam over the chevron): joints along Y, where the braces are the system.
- Reactions = applied: DL 1,537.6, SDL 1,554.5, WALL 861.7, LL 1,724.5, LLS 385.8, LR 254.3 kN; static base shear 770.3 kN at
  R 8. No warnings in the `.XOUT`.
- apec-mcp-verify: G1, G2, B1, S1, M1, D1 pass. B2 on three joints where every member is pinned; S2 on the two database steels
  (unit weight 0 in the record).

**Uplift at the braced bases (foundation not designed for it):**

| Base | Lowest reaction, strength level (kN) | With overstrength (kN) | Footing in the REV-J3 model (m2) |
|---|---|---|---|
| (1.70, 25.80) | -339 | -980 | 5.29 |
| (6.10, 25.80) | -321 | -950 | 4.00 |
| (16.00, 25.80) | -253 | -638 | 4.00 |
| (16.00, 21.15) | -217 | -577 | 5.29 |
| (6.10, 8.40) | -175 | -533 | 8.41 |
| (0.10, 16.40) | -165 | -445 | 6.30 |
| (0.10, 12.43) | -140 | -400 | 4.00 |

By hand, 0.9 x (footing 0.4 m thick + 1.6 m of soil at 18 kN/m3) gives about 138 kN on 4.0 m2 and 183 kN on 5.29 m2: **the four
rear bases are short** and need larger or tied footings, anchor rods for tension, or both.

**Not done:** scheme K on the footings model; gussets, base plates and anchor rods; the roof and floor collectors into the braced
lines (MIDAS has rigid diaphragms); the architect's acceptance of the braces and of the C / 11 column; sleeves through the braced walls.
The W24x117 flange is 325 mm wide over a 200 mm wall.

**Trials that failed:** braces on the ground floor only (upper drift X 0.037, Y 0.029); all columns W12x50 (X 0.029); HSS125x125x9 (beam
Zx up to 497 in3); cross braces (dropped by the user); one chevron on C (the G brace 1.05 and its beam short).

**Errors found on the way:**
- `PUT /db/BMLD` merges by item `ID`: the split beams kept an old third item, 18.7 kN too much wall load. Found because the WALL
  reaction (880.4) did not match scheme J (861.7). Fixed in the model and in `add_brace.py` (`DELETE` first); all checks repeated.
- Releases written after a split went on the first half only: hinge at the brace apex and a fixed far end. The config now names
  both halves.

**BIM reference:** `docs/bim_reference/JB_Dumaguete_Sibulan_REV-M_BIM_REFERENCE_STEEL_2026-12-16.pdf` (braces in green on sheets 2
to 4).

**Files:** `scripts/rework/add_brace.py` with `scheme_K_braces.json`, `coltry.py` with `scheme_K_assign.json`, `combo_R.py 6 6` then
`combo_XY.py 6 7 6`, `brace_forces.py`, `brace_check.py`, `react_K.py`, `whatif_frames.py`, `ub_check.py`, `col_ub.py`, `run_var.sh`,
`story.sh`, `groups_K.json`, `braces_K.json`; `scripts/rework/bimref/framing_changes_K.json`, `snap_scheme_K.json`. The clear lengths of
the braces are `LENG` records (`LY` = `LZ` = L - 1.05), written by hand.
