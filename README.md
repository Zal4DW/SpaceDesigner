# SpaceDesigner

An end-to-end interior space planning pipeline, built to follow the Tanfield F3 method (version 1.2, in `projects/tanfield-f3/source/method-1.2.md`). Tanfield F3 is the first worked example. Every site detail lives in the project folder, so a new building is a new folder, not new code.

The method's own split is kept: judgement (the brief, the layout intent, which edges are glazing) sits in JSON files a person reviews; repeatable work (unit conversion, polygon operations, CAD writing, checks, viewer data) is deterministic Python.

![Option A plan](projects/tanfield-f3/outputs/OPTION_A_R01/OPTION_A_R01_plan.png)

## What it does

| Stage (method section 10) | Module | Output |
|---|---|---|
| Brief and area schedule | `brief.py` | schedule totals in sq ft and m² |
| Freeze and check the base | `base.py` | read-only `*_BASE_R01.dxf`, `base/checks.json` with hash, audit, units, boundary and area |
| Interpretation | `shell.py` | `shell.json`: boundary and columns read from the frozen DXF, edges classified as wall, external glazing or atrium glazing |
| Fit-out option | `option.py`, `furniture.py` | rooms, partitions, doors and furniture with stable IDs |
| CAD and object register | `cad.py` | `OPTION_A_R01.dxf` (base layers locked, proposals on `A-ROOM`, `A-PARTITION`, `A-GLAZING`, `A-DOOR`, `I-FURNITURE`, `I-JOINERY`, `A-CLEARANCE`, `A-NOTES`, every entity tagged with its ID as XDATA), `objects.json` with IFC classes, `layers.csv` |
| Checks | `checks.py` | `checks.json`: containment, overlaps, columns, exit clearance, door swings, capacity, area schedule, route from the entrance, and "hiding proposals restores the base" |
| Preview and viewer | `plan.py`, `viewer_data.py` | A3 plan PNG and PDF, `viewer/data/*.json` for the walkthrough |

The viewer in `viewer/` is the method 1.2 shell explorer, unchanged apart from a fit-out layer (`design.js`): a Fit-out toggle, five design viewpoints, collision with partitions and furniture, and rooms on the floor plan. WebGL and the Canvas fallback both render it.

## Run it, step by step

1. Use Python 3.12 or later and install the package with its dependencies:

   ```bash
   python -m venv .venv && source .venv/bin/activate
   pip install -e . pytest
   ```

2. Build the Tanfield project. This freezes the base, derives the shell, builds Option A, runs every check and writes the outputs:

   ```bash
   python -m spaceplanner build projects/tanfield-f3
   ```

   A base check failure stops the run with exit code 2. A failed option check gives exit code 1 and lists what failed.

3. Read `projects/tanfield-f3/outputs/OPTION_A_R01/checks.json` and the plan PNG beside it.

4. Walk through the result:

   ```bash
   python3 -m http.server 8765 --bind 127.0.0.1 --directory viewer
   ```

   Open http://127.0.0.1:8765/?view=design-entry. Add `?design=0` to start with the empty shell.

5. Run the tests: `python -m pytest`.

## Start a new project

Copy the shape of `projects/tanfield-f3/` (the tests also build a small synthetic project from scratch in `tests/conftest.py`):

| File | Holds |
|---|---|
| `project.json` | the design basis, the base drawing's source path, SHA-256, revision, issue status and layer names, and the plan-to-viewer transform (`geometry.originMm`, or the PDF point contract, or the boundary centre by default) |
| `brief.json` | headcount, work points and required rooms |
| `areas.csv` | activities with initial and generous sq ft allowances |
| `interpretation.json` | edge runs (glazing), openings and exits, and columns (or `"detectColumns": true` to take circles on the column layer) |
| `options/option-*.json` | zones as `rect`, `polygon` or a `band` along a classified edge, each with kits and a placement strategy (`centre`, `wall`, `rows`, `grid`), plus viewpoints |

The base DXF must be 1:1 in millimetres with one closed boundary polyline. Never stretch it to match an advertised area; issue a new revision instead.

## Limits

- Concept design only. The route check is a navigation aid on a 150 mm grid, not a fire, building regulations or accessibility assessment.
- Furniture uses generic sizes with `GEN-` product codes until products are chosen from the fit-out catalogues.
- No DWG or IFC file is written yet. `objects.json` carries IFC classes and relationships ready for that exchange.
- The Tanfield shell in the viewer still uses the coordinates the method 1.2 build had an AI select from the PDF, in parallel with the DXF. `shell.json` is now derived from the base, and the tests check that the two agree within the recesses the viewer bridges (1.27 m), but the viewer does not yet build the shell from it. Viewpoints for a new site are written in the option spec; proposing them automatically per room is a next step.
