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

Any other site is built from its own `shell.json` and `site.json` (`viewer/site.js`): walls, glazing, doors and columns from the shell, viewpoints proposed from the shell (`views.py`), and, where the project supplies them, an exterior panorama and a finish profile drawn from the brochure photographs. With no site named, the explorer shows Tanfield F3 exactly as supplied.

Every site, Tanfield included, also starts at a standard **Main entrance** viewpoint: standing 1.2 m outside the main entrance (the first opening typed `entrance`, else `entrance-and-exit`, in the entry and egress data), with the door swung open, looking into the space. The build writes it to `views.json` beside `shell.json`; the viewer adds a short lobby outside the door so you can walk straight in, but not wander off elsewhere outside the demise.

## Projects

| Project | Source | Status |
|---|---|---|
| `tanfield-f3` | Tanfield, Edinburgh, Suite F3: method 1.2 base DXF | Accepted for design exercise, assumed plan match |
| `nottingham-chapel-quarter` | Chapel Quarter, Nottingham, 5th Floor West (505.97 m², 5,446 sq ft): vector floor plan in the JLL letting brochure | Provisional concept: base extracted and scaled from the brochure |

Chapel Quarter proves the pipeline is not tied to Tanfield. Its base was extracted from the brochure by `python -m spaceplanner extract`: the scale (337.0 mm per PDF point, about 1:955) comes from the published areas of three demises on the same plan, which agree within 0.5%. The boundary measures 503.9 m² against 505.97 m² published. The plan was oriented by matching the OpenStreetMap outline of the building (the long window wall faces south-west over Maid Marian Way). Its panorama was generated with Google's Nano Banana 3 from that bearing and the brochure's fifth-floor photograph, as the method generated the Tanfield one; the viewer says so.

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

6. Build Chapel Quarter the same way, and open http://127.0.0.1:8765/?site=nottingham-chapel-quarter.

7. Make one self-contained copy of the explorer holding several sites, with a site picker in the header (the first opens by default):

   ```bash
   python -m spaceplanner bundle projects/nottingham-chapel-quarter projects/tanfield-f3 --out dist
   ```

## Start from a brochure PDF

When the brochure's floor plan is vector linework rather than a picture:

1. Install the optional extractor: `pip install -e .[extract]` (adds PyMuPDF).
2. Put the PDF in `projects/<name>/source/` and fill the `extraction` block of `project.json`: page, crop box, the fill colour of the demise, and at least two coloured demises with their published areas for calibration.
3. Run `python -m spaceplanner extract projects/<name>`. It writes a 1:1 mm DXF (linework, curves kept as splines so the entry and egress gate can measure door swings, demise outline, candidate square columns) and a report of the scale and each calibration residual. Check the residuals.
4. Review the column candidates against the plan and list the real ones in `interpretation.json`.
5. Freeze the base and build as for any project. Re-running the extractor writes a new file, so treat it as a new base revision.

For the walkthrough, add a `viewer` block to `project.json`: title, subtitle, place, about text, floor level, and optionally `context` (panorama image, start bearing, provenance note), `finishes` (floor, ceiling and frame profile from the photographs) and `photos` (brochure images shown in the information panel).

## Start a new project

Copy the shape of `projects/tanfield-f3/` (the tests also build a small synthetic project from scratch in `tests/conftest.py`):

| File | Holds |
|---|---|
| `project.json` | the design basis, the base drawing's source path, SHA-256, revision, issue status and layer names, and the plan-to-viewer transform (`geometry.originMm`, or the PDF point contract, or the boundary centre by default) |
| `brief.json` | headcount, work points and required rooms |
| `areas.csv` | activities with initial and generous sq ft allowances |
| `interpretation.json` | edge runs (glazing), openings, the egress rules and columns (or `"detectColumns": true` to take circles on the column layer) |

### Entry and egress

Flow and fire planning depend on knowing where people come in and get out, so this is a gate, not a note. Each entry in `openings` has an `id`, `type`, `name` and `evidence`, plus either `points` (the two door jambs on the boundary, in mm) or `label` with `widthMm` (placed on the nearest stretch of boundary). `type` is `entrance`, `fire-exit`, `entrance-and-exit` or `door` (a door of the space that is not an exit). Mark guesses with `widthAssumed` or `roleAssumed`; they pass but are reported as warnings.

Door swings are read from the base: any arc (or arc-shaped spline) of 80 to 100 degrees with a 600 to 1,400 mm leaf hinged near the boundary. An opening within `doorMatchMm` (1,500 mm) of a swing takes its leaf width, less 75 mm for the stop and open leaf, as its clear width. A second swing hinged about the two leaf widths away (within `doorPairToleranceMm`, 300 mm) makes a pair of leaves, and both count. A label-placed opening is moved onto its swing. Swings near the boundary that match no opening are listed for review.

The `egress` block chooses the rule profile for the jurisdiction and overrides any default:

```json
"egress": {"profile": "scotland-nondomestic", "labelLayer": "A-CORE-LABELS",
           "exitLabelPattern": "FIRE EXIT"}
```

Profiles live in `src/spaceplanner/rules/egress_profiles.json`, each with its source and the clause for every figure, checked against the official text on 19 December 2026:

| | `england-adb-vol2` (default) | `scotland-nondomestic` |
|---|---|---|
| Source | Approved Document B Volume 2, 2019 with amendments to 2026 | Technical Handbook 2022, Non-domestic, 2.9 |
| Occupancy | 6.0 m² per person (Table D1) | 6.0 m² per person (Table 2.10) |
| Exits | 1 up to 60 people, 2 up to 600, then 3 (Table 2.2) | the same (Tables 2.12, 2.13) |
| Width | per exit: 750 mm for 60, 850 for 110, 1,050 for 220, then 5 mm a person (Table 2.3) | 5.3 mm a person in total (2.9.8); doors at least 800 mm for up to 100 people served, 850 mm up to 225 |
| Widest exit | discounted where two exits are needed (2.21 to 2.22) | discounted (2.9.8) |
| Travel | 18 m one direction, 45 m more than one (Table 2.1) | 18 m and 45 m (Table 2.11), along the route (2.9.4) |
| Direct distance | two thirds of travel, layout unknown (Table 2.1 note 1) | not used |
| Alternatives | 45 degrees apart (2.10) | 45 degrees plus 2.5 degrees for each metre already travelled (2.9.9) |
| Route width | not checked here | 1,200 mm escape routes: travel is measured through 1,200 mm passages |

Other defaults: `minEntrances` 1, `minEgress` (from occupancy), `minClearWidthMm` 750 (exits only; an entrance that is not an exit gets a warning below it), `onBoundaryToleranceMm` 150, `leafToClearDeductionMm` 75 per leaf, `labelMatchMm` 2,500, `designOccupancy` (from area or headcount, whichever is higher), `gridMm` 200, `minPassageMm` 300 (gaps narrower than this, such as between a column and the glazing, are left out of the travel check).

The gate fails the build when any of these fail:

1. opening types are known, with enough entrances, and enough exits for the occupancy;
2. every exit is at least its minimum clear width for the people it serves (the share of the floor nearest to it), and exit capacity covers the occupancy with the widest exit discounted;
3. door jambs sit on the demise boundary;
4. every exit label in the base has an exit near it (when `labelLayer` is set);
5. on the empty floor, walking around columns: every point reaches an exit within the travel limit, and any area with one direction of escape only reaches a second direction within the one-direction limit, with the divergence the profile asks for;
6. direct distances, where the profile uses them.

The report is `outputs/entry_egress.json`. `outputs/entry_egress.dxf` adds layers `A-ENTRY-EGRESS` (doors, clear zones, hinges, IDs) and `A-EGRESS-TRAVEL` (one-direction points) to a copy of the base, and the shell plan shows travel contours. `outputs/release.json` lists every output with its SHA-256; builds are byte-for-byte repeatable.

The base DXF must be 1:1 in millimetres with one closed boundary polyline. Never stretch it to match an advertised area; issue a new revision instead.

### Storey heights

Every `interpretation.json` states the clear height (`heightMm`) and a `levels` block: slab to slab, slab, raised floor and door head, with `slabToSlabSource` saying where the slab to slab figure came from and `evidence` saying how:

* `brochure`: printed in the marketing material;
* `estimated`: measured from an exterior photograph, taking the worst (lowest) reading;
* `typical`: no evidence, so a typical UK office storey (3.8 m) is assumed.

The build checks the zones add up (slab + raised floor + clear height + ceiling zone = slab to slab, with at least 150 mm of ceiling zone) and stops if they do not. The viewer builds walls, columns, glazing and door heads from these figures. Tanfield: 2.7 m clear and 150 mm floor void from the brochure, 3.8 m slab to slab typical. Chapel Quarter: 3.5 m slab to slab estimated from the cover photograph (range 3.4 to 3.9 m), so 2.6 m clear as the worst case.

### Finish samples from the brochure

`viewer.finishes.samples` in `project.json` names a photograph and a pixel region for each surface (floor, wall, ceiling, skirting, column). The build cuts each region and records its colour; a chequered carpet gives two tones; a `grain` region gives a tiling swatch of the carpet fibre. Colours are white balanced against the sample marked `whiteReference` (the ceiling), because the photographs are exposed for the view, not the paint. Raw and corrected values are both written to `site.json`. The Existing finish then uses these instead of hand picked colours.

## Limits

- Concept design only. The gate is not a fire strategy or a building regulations or accessibility assessment. Onward escape beyond the suite doors (galleries, stairs) belongs to the base building and is not checked.
- Tanfield's main entrance is the central door on the curved atrium frontage (F3-EX-O04): entry is from the atrium, and the brochure's Suite 3 space plan puts the welcome area inside that door. Stair 4 is a fire exit, as the base labels it.
- The area check compares the schedule with the suite. It is not a test fit.
- Extracted bases are provisional until checked against a survey; ceiling height (2.7 m) and floor level are assumed. A generated panorama is an interpretation, registered by approximate bearing.
- The Tanfield viewer still uses the AI-selected PDF coordinates, in parallel with the DXF. `shell.json` is derived from the base, and the tests check that the two agree within the column recesses the viewer bridges (1.27 m), but the viewer does not yet build the shell from it.
