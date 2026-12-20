# midas-mcp-apec

![MIDAS Gen NX](https://img.shields.io/badge/MIDAS-Gen%20NX-0B5CAD)
![MCP](https://img.shields.io/badge/MCP-apec--mcp--verify-6E56CF)
![Python](https://img.shields.io/badge/Python-3.12%2B-3776AB?logo=python&logoColor=white)
![Code](https://img.shields.io/badge/Code-NSCP%202015-2E7D32)
![Units](https://img.shields.io/badge/Units-kN%20%C2%B7%20m-546E7A)
![Use](https://img.shields.io/badge/Use-APEC%20internal-B71C1C)

Build, load and check MIDAS Gen NX structural models through the MIDAS Open API (MAPI), with Claude.
Maintained by Albert Pamonag Engineering Consultancy (APEC).

## What is here

| Path | Contents |
|---|---|
| `CLAUDE.md` | Working guide for Claude: API rules, build order, current project, fix history |
| `APEC_STANDARD.md` | Supervised engineering defaults. Change only on the engineer's instruction |
| `docs/mapi/` | One file per API entity: request bodies, with the failed and the working forms |
| `docs/bim_reference/` | Steel BIM references, JB Dumaguete |
| `scripts/` | Extract geometry, build the model, apply loads, check results |
| `scripts/permit/` | Read framing from the permit PDF |
| `scripts/rework/` | Scheme studies and member checks, JB Dumaguete |
| `test_mcp.py` | Starts the MCP server, lists its tools and pings MIDAS |

The MCP server, `apec-mcp-verify`, is installed separately and is **read-only**: it checks a model and
cannot change one. Models are built by the Python scripts.

## Setup

Needs Windows, MIDAS Gen NX open and connected to the API, Python 3.12 or later, and `apec-mcp-verify`.

```powershell
git clone https://github.com/albertp16/midas-mcp-apec.git
cd midas-mcp-apec
py -m pip install -r requirements.txt
copy .mcp.json.example .mcp.json
```

Put your MAPI key and the path to `apec-mcp-verify.exe` in `.mcp.json`, then test:

```powershell
py test_mcp.py
```

`scripts/midas.py`, `discover_ep.py` and `probe_schema.py` read `.mcp.json` from
`C:\Users\alber\Desktop\midas-mcp-apec`. Change that path on any other computer.

## Build a model

> **Warning:** the build scripts delete and rebuild data in **whichever model is open** in MIDAS, and they
> do not check which one it is. Save a copy and check the MIDAS window title first.
> `discover_ep.py` also overwrites and deletes story 1.

Run from `scripts/`, with the geometry file copied to `model_v5.json`:

```powershell
cd scripts
copy model_dumaguete.json model_v5.json
py build_core.py
py build_loads.py
py floor_loads.py
py seismic_loads.py
py member_assign.py
py build_combos3.py
```

Then run the analysis in MIDAS, `py rs_scale.py`, the analysis again, and `py check_loads.py`.
These scripts carry JB Dumaguete's loads and seismic values: review them before using them on another project.

## Check a model

In Claude, pull a snapshot from MIDAS, then run the checks. Pull again after every model change, because the
snapshot is cached.

| Checks | Subject |
|---|---|
| G1, G2 | Free and duplicate nodes |
| B1, B2 | Supports and releases |
| S1, S2 | Sections and materials |
| M1, M2 | Mass source and seismic weight |
| L1, L2 | Load combinations and factors (D, L and E only) |
| D1, D2 | Diaphragms and modal mass |

The checks support the engineer's review. They do not replace it.

## Known gaps

- The MCP server has no tools for creating or changing a model.
- The `rework` check scripts need some member-group and release files that are not in the repo.
- Files hold client project data. Keep this repository **private**.

## API key

The key belongs only in `.mcp.json`, which git ignores. If it is ever committed, revoke it in MIDAS:
deleting the file does not remove it from the git history.
