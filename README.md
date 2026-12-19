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

The viewer in `viewer/` is the method 1.2 shell explorer with a fit-out layer (`design.js`): a Fit-out toggle, design viewpoints, collision with partitions and furniture, and rooms on the floor plan. WebGL and the Canvas fallback both render it.

With no site named, the viewer shows Tanfield F3 exactly as method 1.2 built it. Name a site (`?site=<slug>`, or the `spaceplanner-site` meta tag in a bundle) and it builds walls, glazing, doors and columns from that project's `shell.json` instead (`site.js`), with the header, about panel and sky backdrop taken from `site.json`.

## Projects

| Project | Source | Status |
|---|---|---|
| `tanfield-f3` | Tanfield, Edinburgh, third floor: method 1.2 base DXF | Accepted for design exercise, assumed plan match |
| `nottingham-chapel-quarter` | Chapel Quarter, Nottingham, 5th Floor West (505.97 m², 5,446 sq ft): vector floor plan in the JLL letting brochure | Provisional concept: base extracted and scaled from the brochure, not surveyed |

The Nottingham project was built to prove the pipeline is not tied to Tanfield. Its base drawing was extracted from the brochure PDF by `python -m spaceplanner extract`: the scale (337.0 mm per PDF point, about 1:955) comes from the published areas of three coloured demises on the same plan, which agree within 0.5%. The extracted boundary measures 503.9 m² against 505.97 m² published. The brochure itself is not committed, as this repository is public; `project.json` records its URL and SHA-256 so the extraction can be repeated.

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

6. Build the Nottingham project and walk through it the same way at http://127.0.0.1:8765/?site=nottingham-chapel-quarter.

7. Make a self-contained copy of the viewer for one project, ready to host or share:

   ```bash
   python -m spaceplanner bundle projects/nottingham-chapel-quarter --out dist/nottingham
   ```

## Start from a brochure PDF

When a site has only a marketing brochure, and its floor plan is vector linework rather than a picture:

1. Install the optional extractor: `pip install -e .[extract]` (adds PyMuPDF).
2. Put the PDF in `projects/<name>/source/` and fill the `extraction` block of `project.json`: page, crop box, the fill colour of the demise you want, and at least two coloured demises with their published areas for calibration.
3. Run `python -m spaceplanner extract projects/<name>`. It writes a 1:1 mm DXF (linework, the demise outline, candidate square columns) and a report of the scale and the residual of each calibration area. Check the residuals before going further.
4. Review the column candidates against the plan, then list the real ones in `interpretation.json`.
5. Freeze the base and carry on as for any project. Re-running the extractor writes a new file, so treat it as a new base revision.

## Start a new project

Copy the shape of `projects/tanfield-f3/` (the tests also build a small synthetic project from scratch in `tests/conftest.py`):

| File | Holds |
|---|---|
| `project.json` | the design basis, the base drawing's source path, SHA-256, revision, issue status and layer names, and the plan-to-viewer transform (`geometry.originMm`, or the PDF point contract, or the boundary centre by default) |
| `brief.json` | headcount, work points and required rooms |
| `areas.csv` | activities with initial and generous sq ft allowances |
| `interpretation.json` | edge runs (glazing), openings and exits, and columns (or `"detectColumns": true` to take circles on the column layer) |
| `options/option-*.json` | zones as `rect`, `polygon` or a `band` along a classified edge, each with kits and a placement strategy (`centre`, `wall`, `rows`, `grid`), plus viewpoints, or `"views": "auto"` to have them proposed |
| `viewer` block in `project.json` | optional: title, subtitle, area label, floor level and about text for the walkthrough |

Band rooms and their wall kits work in the frame of their edge, so a building set at an angle to the drawing needs no special handling. A room marked `"toWall": true` may run up to an irregular existing wall and is clipped to the demise.

The base DXF must be 1:1 in millimetres with one closed boundary polyline. Never stretch it to match an advertised area; issue a new revision instead.

## Limits

- Concept design only. The route check is a navigation aid on a 150 mm grid, not a fire, building regulations or accessibility assessment.
- Furniture uses generic sizes with `GEN-` product codes until products are chosen from the fit-out catalogues.
- No DWG or IFC file is written yet. `objects.json` carries IFC classes and relationships ready for that exchange.
- The Tanfield shell in the viewer still uses the coordinates the method 1.2 build had an AI select from the PDF, kept so the original walkthrough is unchanged. Other sites are built from `shell.json`.
- Automatic viewpoints score candidate positions by how far you can see, how much of the room is in frame and whether a window is in view. They are a starting point for a person to adjust, not a final choice.
- A brochure plan is a marketing drawing. Extracted bases are provisional until checked against a survey; ceiling height (2.7 m) and floor level are assumed.
- A site other than Tanfield has a plain sky and ground outside the glazing, not a photographic panorama.
