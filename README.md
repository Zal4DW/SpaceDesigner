# SpaceDesigner

An interior space pipeline built to follow the Tanfield F3 method (version 1.2, in `projects/tanfield-f3/source/method-1.2.md`). It takes a building's base drawing and brief and produces the empty shell: a checked, frozen base, a shell model derived from it, an area check against the brief and a mobile walkthrough. Tanfield F3 is the first worked example. Every site detail lives in the project folder, so a new building is a new folder, not new code.

The method's own split is kept: judgement (the brief, which edges are glazing, where the openings are) sits in JSON files a person reviews; repeatable work (unit conversion, base checks, shell derivation, plots, viewer data) is deterministic Python.

Fit-out layouts are out of scope for now. The brief is the empty shell.

![Tanfield F3 shell](projects/tanfield-f3/outputs/shell_plan.png)

## What it does

| Stage (method section 10) | Module | Output |
|---|---|---|
| Brief and area schedule | `brief.py` | `outputs/schedule.json`: schedule totals in sq ft and m², and headroom against the suite |
| Freeze and check the base | `base.py` | read-only `*_BASE_R01.dxf`, `base/checks.json` with hash, audit, units, boundary and area |
| Interpretation | `shell.py` | `outputs/shell.json`: boundary and columns read from the frozen DXF, edges classified as wall, external glazing or atrium glazing, openings and exit zones |
| Entry and egress gate | `egress.py` | `outputs/entry_egress.json` (the gate report) and `outputs/entry_egress.dxf` (a copy of the frozen base with entrances, exits, clear zones and IDs on layer `A-ENTRY-EGRESS`). A failed gate stops the build |
| Shell plan | `plan.py` | `outputs/shell_plan.png` and `.pdf` at 1:200 or smaller |
| Viewer data | `viewer_data.py` | `viewer/data/shell.json` in viewer coordinates |

The viewer in `viewer/` is the method 1.2 shell explorer exactly as supplied: the external view panorama, the brochure-based finishes, the floor plan and the walkthrough. The shell coordinates and viewpoints in it were selected by AI from the brochure PDF.

## Run it, step by step

1. Use Python 3.12 or later and install the package with its dependencies:

   ```bash
   python -m venv .venv && source .venv/bin/activate
   pip install -e . pytest
   ```

2. Build the Tanfield project. This freezes the base, checks it, derives the shell, runs the entry and egress gate and the area check, and writes the outputs:

   ```bash
   python -m spaceplanner build projects/tanfield-f3
   ```

   A failed base check or a failed entry and egress gate stops the run with exit code 2 and writes no shell. Gate warnings (assumed widths, positions or roles) are printed and kept in the report.

3. Read `projects/tanfield-f3/outputs/entry_egress.json`, `shell.json`, `schedule.json` and the shell plan beside them, and open `entry_egress.dxf` in CAD to review the marked doors.

4. Walk through the shell:

   ```bash
   python3 -m http.server 8765 --bind 127.0.0.1 --directory viewer
   ```

   Then open http://127.0.0.1:8765/.

5. Run the tests: `python -m pytest`.

## Start a new project

Copy the shape of `projects/tanfield-f3/` (the tests also build a small synthetic project from scratch in `tests/conftest.py`):

| File | Holds |
|---|---|
| `project.json` | the design basis, the base drawing's source path, SHA-256, revision, issue status and layer names, and the plan-to-viewer transform (`geometry.originMm`, or the PDF point contract, or the boundary centre by default) |
| `brief.json` | headcount, work points and required rooms |
| `areas.csv` | activities with initial and generous sq ft allowances |
| `interpretation.json` | edge runs (glazing), openings, the egress rules and columns (or `"detectColumns": true` to take circles on the column layer) |

### Entry and egress

Flow and fire planning depend on knowing where people come in and get out, so this is a gate, not a note. Each entry in `openings` has an `id`, `type`, `name` and `evidence`, plus either `points` (the two door jambs on the boundary, in mm) or `label` with `widthMm` (placed on the nearest stretch of boundary). `type` is `entrance`, `fire-exit` or `entrance-and-exit`. Mark guesses with `widthAssumed`, `positionAssumed` or `roleAssumed`; they pass but are reported.

The optional `egress` block sets the rules. Defaults: `{"minEntrances": 1, "minEgress": 2, "minClearWidthMm": 750, "onBoundaryToleranceMm": 150, "labelLayer": null, "exitLabelPattern": "FIRE EXIT", "labelMatchMm": 2500}`. Egress counts `fire-exit` and `entrance-and-exit`. The gate fails when there are too few entrances or egress doors, a door is narrower than the minimum, a jamb is off the boundary, or (with `labelLayer` set) an exit label in the base has no egress door near it.

The base DXF must be 1:1 in millimetres with one closed boundary polyline. Never stretch it to match an advertised area; issue a new revision instead.

## Limits

- Concept design only. Nothing here is a fire, building regulations or accessibility assessment. The gate does not check travel distances or exit separation.
- Tanfield's main entrance is assumed to be the central door on the curved atrium frontage (F3-EX-O04), not Stair 4, which the base labels as a fire exit. The two atrium door widths are assumed.
- The area check compares the schedule with the suite. It is not a test fit.
- The Tanfield viewer still uses the AI-selected PDF coordinates, in parallel with the DXF. `shell.json` is derived from the base, and the tests check that the two agree within the column recesses the viewer bridges (1.27 m), but the viewer does not yet build the shell from it.
