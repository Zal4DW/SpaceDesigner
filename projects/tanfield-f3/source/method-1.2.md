# From an office brief to an interactive shell

**Method 1.2 | Tanfield F3, Edinburgh | 18 December 2026**

Use this method to shortlist offices, recover a usable outline from published material, and build a phone-friendly walkthrough before designing the fit-out. The worked example ends with an empty, navigable shell, two finish modes and a reconstructed 360° exterior. A separate design stage would place the rooms and furniture.

[Open the explorer](https://tanfield-f3-shell-explorer.bubblychili17.chatgpt.site/) · [Treetops](https://tanfield-f3-shell-explorer.bubblychili17.chatgpt.site/?view=window) · [End bay](https://tanfield-f3-shell-explorer.bubblychili17.chatgpt.site/?view=bay) · [Run diagnostics](https://tanfield-f3-shell-explorer.bubblychili17.chatgpt.site/?debug=1)

**Tanfield F3 design basis, agreed 18 December 2026.** For this exercise, assume a site survey would match the supplied plan. Use the whole-suite DXF as the accepted geometric base for space planning, fit-out layers, design options and 3D development. Proceed without requesting or waiting for survey verification. This assumption applies to the geometry shown on the plan. Record any additional design assumptions separately.

**Scope.** No site survey was performed. The architect's original notes on figured dimensions, site checks and reproduction remain with the source. This exercise covers concept design only. Revisit the evidence requirements if the work moves to construction or formal measurement.

**Base plan rule.** Create, check and retain a 1:1 DXF of existing conditions before adding fit-out elements. Record the permitted use and accuracy of each revision. Reference that base for every new layer, design option and model. Section 5 explains the checks, revision controls and route to BIM.

## 1. Capture the brief before looking for buildings

Ask what decision the client wants to make, who will use the office at peak times, what needs privacy, which activities overlap, and what the landlord will hand over. Record requirements in the client's words. Distinguish confirmed facts, preferences and assumptions.

| Question | Tanfield case | What to confirm next time |
|---|---|---|
| Who and where? | Modern technology business, 20 employees, Edinburgh area | Peak attendance, growth, visitors and hybrid pattern |
| What must fit? | Two 8-person client rooms, one 12-person boardroom, shared and quiet areas, collaboration space, staff kitchen and dining | Whether all 28 meeting seats and work points will be occupied simultaneously |
| What should it feel like? | Spacious, with room for informal work | Adjacencies, confidentiality, acoustics and daylight |
| How will people arrive? | Parking requested, views preferred | Spaces allocated to the suite, accessible routes and public transport |
| What is the handover condition? | Client to undertake the interior fit-out | Exclude fitted-only and plug-and-play offers. Confirm what stays, including ceilings, services and raised floors |
| What evidence is essential? | Three candidate properties with downloadable outline plans and usable scale evidence | Drawing revision, model rights, dimensions, survey availability and site photographs |
| What is the first design output? | An empty, explorable first-floor shell on a phone | Target devices, intended audience, level of accuracy and basis of acceptance |

**Decision to record.** Get agreement on the whole suite or subdivision, the area allowance, and the features that must stay fixed. An agent's subdivision proposal can easily become an accidental wall in the model.

## 2. Turn activities into an area schedule

Use the [British Council for Offices recommendations](https://www.bco.org.uk/bco-announces-new-recommendations-for-greener-and-healthier-offices) for a density sense check, the [Government Workplace Design Guide](https://gpa.gov.uk/wp-content/uploads/2023/09/Government-Workplace-Design-Guide_V3.0.pdf) for settings and relationships, and [Oktra's space planning guide](https://www.oktra.co.uk/insights/office-space-planning/) for a practitioner perspective. Recheck editions for each commission.

BCO's 10 m² per person reference is for general workspace in speculative office design. Applying it to 20 people gives 200 m². The client brief had considerable additional space for visitors and shared activities. The schedule below is our design allowance. Check what each benchmark already includes before adding circulation, rooms or support. Avoid counting the same space twice.

| Activity | Initial sq ft | More generous sq ft |
|---|---:|---:|
| Work area | 1,600 | 1,800 |
| Two 8-person meeting rooms combined | 440 | 500 |
| 12-person boardroom | 320 | 380 |
| Collaboration | 400 | 650 |
| Quiet work | 260 | 400 |
| Kitchen, dining and social space | 600 | 900 |
| Reception and visitors | 180 | 300 |
| Storage, print, IT and support | 220 | 320 |
| Circulation and partitions | 750 | 1,000 |
| **Total** | **4,770** | **6,250** |
| **Approximate m²** | **443** | **581** |

Multiply sq ft by 0.09290304 for m². Preserve unrounded figures in calculations. The second brief increased the allowance by 1,480 sq ft. This changed the search from a possible 4,761 sq ft subdivision to the whole F3 suite. The marketed 7,062 sq ft provides 812 sq ft above the revised target, subject to an actual test fit.

## 3. Search for usable evidence as well as available space

Start with location, size and condition. Then search by building, postcode, suite, unusual area values, agent, drawing title and file type. Use the brochure's terminology in the next search. The following queries are reusable examples drawn from the case. The exact search history was only partially recoverable.

| Purpose | Example search |
|---|---|
| Discovery | `Edinburgh office to let 5500 7500 sq ft open plan Cat A parking floor plans` |
| Find space for a client-led fit-out | `"Edinburgh" "refurbished" "open plan" "floor plan" -serviced -coworking` |
| Cross-check a listing | `"Tanfield" "7,062" Edinburgh office first floor` |
| Find the technical sheet | `"Tanfield" "F3.2" "4,761" "F3.1" filetype:pdf` |
| Recover a drawing when a site changes | `"P2023-0757" "Tanfield" "proposed split"` |
| Find specifications and alternatives | `site:tanfield-edinburgh.com filetype:pdf "floor to ceiling"` and `"3 Lochside Avenue" "6,358" brochure` |
| Resolve orientation | `site:edinburgh.gov.uk "Tanfield House" "Water of Leith" site plan` |
| Find eye-level imagery | `site:geograph.org.uk/photo/ "Water of Leith" "Tanfield"` and `site:commons.wikimedia.org "Brandon Terrace" "Tanfield"` |
| Check interior and exterior details | `"1 Tanfield" Edinburgh office atrium virtual tour` and `"Howard Street" "Tanfield" entrance` |

1. Use [Rightmove Commercial](https://www.rightmove.co.uk/commercial-property-to-let.html), [Savills](https://search.savills.com/ie/en/property-detail/gb0410l235186), agents' particulars and dedicated building sites. Check the precise floor, landlord delivery condition, area basis, advertised date and parking allocation.
2. Follow **Brochure**, **Floor plans**, **Availability**, **Downloads** and tour links. A PDF can be hosted on a separate asset server. Search for its exact drawing number or distinctive strings if the landing page disappears.
3. Inspect the drawing itself. A brochure's coloured occupancy diagram, a proposed split, a measured survey and a shell plan answer different questions. Check dimensions, title block, page size, scale bar, north arrow, revision, floor, legend and reuse terms.
4. Save the original unmodified. Extract the relevant page separately, preserve the PDF page boxes, record file hashes and distinguish printed page numbers from PDF page indices. Keep a screenshot or extracted image for visual comparison.
5. Record each claim with source URL, page, date, revision, confidence and any contradiction. Deduplicate by building, floor and suite. Recheck current availability with the agent before a client decision.

### Edinburgh shortlist at the time of the exercise

| Building and suite | Area used | Evidence and decision |
|---|---:|---|
| [3 Lochside Avenue](https://3lochsideavenue.co.uk/), third floor, Suite 1 | 6,358 sq ft | The saved outline on printed page 12 and [listing](https://www.rightmove.co.uk/properties/754391962019232) support the original figure. A [different brochure](https://3lochsideavenue.co.uk/wp-content/uploads/2025/11/26059_3_Lochside_Avenue_Nov2025.pdf#page=13) lists 6,331 sq ft. Retain both figures and confirm the revision. |
| [Tanfield](https://tanfield-edinburgh.com/), first floor, whole F3 | 7,062 sq ft | Selected by the client. [Listing](https://www.rightmove.co.uk/properties/779051661341617), [building brochure](https://tanfield-edinburgh.com/wp-content/uploads/2024/10/Tanfield_Brochure-2024.pdf) and [architectural sheet](https://s3-eu-west-1.amazonaws.com/agents-society-assets-files/3055cdab61a1c820becbaddf2565361d-tanfield-f3-split-proposed-option-1.pdf) together supported the reconstruction. |
| [6 Lochside Avenue](https://6lochsideavenue.co.uk/), ground floor east | 5,720 sq ft | [Brochure, page 6](https://6lochsideavenue.co.uk/wp-content/uploads/2026/11/27404_6_LOCHSIDE_AVENUE_FINAL.pdf#page=6). Retained as an alternative, 530 sq ft below target. Would require a revised brief or test fit. |

These are historical comparisons. The two Lochside outlines did not receive the same scale validation as Tanfield. Earlier leads included 6 Redheughs and Vantage Point. Keep a rejection reason only where there is evidence for it.

## 4. Establish the source of truth for the shell

The selected drawing is Trident Building Consultancy's **Proposed split of F3 suite, Option 1**, first floor, February 2025, job P2023-0757. Its PDF title says “Existing”. The drawing content identifies the proposal. Interpret the red and blue boundaries before extracting black linework.

| Evidence | Value | How to use it |
|---|---:|---|
| Advertised whole suite | 7,062 sq ft | Retain as the marketing label |
| Building brochure, page 9 | 656 m² or 7,061 sq ft | Working area for initial space planning, subject to confirmation |
| Proposed F3.2 and F3.1 | 4,761 + 2,263 = 7,024 sq ft | Record the 38 sq ft difference from the listing. The source does not explain it |
| Reconstructed CAD boundary | 656.19 m², about 7,063 sq ft | Geometric cross-check for the combined suite |
| Simplified 3D floor face | 660.30 m² | Rendering only. It bridges small recesses and column returns. The 4.11 m² difference is about 0.63% of the CAD boundary |
| Brochure, page 5 | 2.7 m clear height and 150 mm access-floor void | Model 2.7 m from finished floor. Keep the floor void separate |

For other projects, establish the agreed design basis and prioritise authorised survey information and figured dimensions where available. A matching area alone cannot prove local dimensions or orientation. Record limitations before the client sees the first view.

## 5. Recover the outline and build a CAD reference

**Tools used.** Poppler for PDF metadata, text and page renders. PyMuPDF for paths and coordinates. Matplotlib and NumPy for linework inspection and the preview. ezdxf for the editable R2018 DXF and audit.

1. Run `pdfinfo`, `pdftotext -layout`, and `pdftoppm` on the original. Compare rendered and extracted content. Poppler reported a malformed stream in this Tanfield file. PyMuPDF still opened the sheet and exposed 4,586 drawing records. Preserve the original and inspect visually before trusting the extraction.
2. For vector plans, inspect `page.get_drawings()`. Plot strokes alone, then strokes with filled paths. Check rectangles, line weights, cubic paths, hatching, labels and overlays separately. This sheet was 1,191 × 842 PDF points, unrotated, nominally 1:200 at A3.
3. If the sheet is raster-only, make a separate calibrated tracing. Correct skew, use independent known dimensions on both axes, trace the perimeter, mark uncertain spans and overlay the result. If scale is unresolved, keep the model unscaled pending better evidence.
4. In this case the working crop was x 190 to 800 and y 190 to 710 points. The extraction kept black strokes preceding the coloured overlays. It ignored duplicate reversed lines, sub-0.1 mm fragments, hatching and presentation content. It retained true circles for circular column paths, open cubic splines for curves and straight segments for other edges.
5. Inspect the red and blue exterior runs. Remove their shared proposed division, bridge the former split and close the perimeter once. Keep the combined outline on its own layer. The script in Appendix A reproduces the exact path selection for this PDF only.
6. Open the resulting file again. Audit it, check unit metadata and extents, overlay it on the reference and compare at least two long spans in different directions where dimensions exist. Look closely at exit positions, stair returns, columns and the atrium curve.

### Coordinate contract

Use PDF points at 72 points per inch. For the nominal 1:200 example, one point represents 70.5556 model millimetres. The CAD origin is the lower left of the crop. The viewer recentres the geometry and uses metres. Both transforms below start with the same PDF point.

```text
s = 200 × 25.4 / 72
CAD X = (x - 190) × s                 CAD Y = (710 - y) × s
3D X  = (x - 500) × s / 1000          3D Z  = (y - 440) × s / 1000
3D Y  = height above finished floor in metres
```

Page up is a drawing direction. The compass bearing requires independent verification. A 124.68-point span converts to 8,796.87 mm. That checks the conversion arithmetic only.

| DXF layer | Contents |
|---|---|
| `A-EXIST-PRIMARY` | Principal retained strokes |
| `A-EXIST-FINE` | Fine reference detail |
| `S-COLUMNS` | Column outlines |
| `A-DEMISE-REF` | One closed, switchable boundary |
| `A-CORE-LABELS` | Core and exit annotations for reference |

**Replay result.** The clean rerun on 18 December produced 4,860 lines, 236 splines, four circles, seven text entities and one 68-vertex closed polyline. Total 5,108 entities. Audit returned zero errors and zero repairs. The outline spans approximately 36.82 × 28.16 m. The CAD model uses millimetres at 1:1. The A3 preview uses 1:200 and a 25 mm bar for 5 m when printed at actual size.

### 5.1 Establish the master base plan before adding anything

**Required output for every project.** Produce a dimensionally checked, editable DXF of the existing conditions at 1:1 in model space. Deliver it with the source register, control measurements, marked-up overlay, layer register and revision record. Keep it as a first-class project reference throughout the fit-out. A rendered floor polygon, PDF preview or screenshot cannot replace the base drawing.

For Tanfield, the source plan governs any discrepancy with the derived DXF. Correct transcription errors in a new revision. The simplified viewer footprint must never override the base plan. The reviewed DXF is the geometric reference for derivative plans, design options, quantities and the viewer, within its documented limits. Record which evidence governs each feature. Where the information conflicts, flag the affected feature and use the better evidence to issue a checked revision.

| Acceptance check | What to record or do |
|---|---|
| Scope and provenance | Identify building, floor, suite, whole or split, source author, drawing number, revision, date and permissions. Separate existing, proposed and uncertain linework. |
| Calibration | Confirm 1:1 model units, insertion point, orientation, handedness and level datum. For this exercise, compare the CAD geometry with the plan at its nominal 1:200 scale, checking two directions and fixed features. On projects requiring independent verification, check figured or surveyed spans and a separate control distance where available. Record source values, DXF values, differences and the agreed tolerance for the intended use. |
| Geometry | Overlay at fixed registration. Check corners and recesses, perimeter closure, crossings, duplicate entities, curves, openings, glazing, columns, structural grid, cores, risers and fixed service points. Mark missing evidence as unknown. |
| Independent review | Compare the boundary area and extents with the schedule using the same measurement basis. Reopen the file, audit it, inspect layers in the receiving application and record exceptions. A clean DXF audit establishes file integrity only. |
| Issue status | For Tanfield use **Accepted for design exercise, assumed plan match**. On other projects use **Provisional concept** where evidence is incomplete. Record the intended use, reviewer, date and evidence before marking a revision **Checked for [purpose]**. Reserve **Survey verified** for features checked against a suitable survey. |

If the Tanfield sheet omits a detail, record any working value as an assumption and keep it editable. Continue the exercise. Never stretch the drawing to force an advertised area or derive design coordinates from the simplified rendering.

**Tanfield starting point.** The existing DXF is the accepted base for this exercise. The local file has a closed 68-vertex boundary with no non-adjacent segment crossings, insertion point (0, 0, 0) and units of millimetres. Its five populated layers are currently unlocked. Retain that original unchanged. The following protection and extension procedure applies when preparing design work.

### 5.2 Protect the base and add layers by discipline

1. Archive the original evidence and freeze each checked DXF revision as a read-only file. Record its filename, revision, file hash, issue status, coordinates, exclusions and the person responsible. One possible name is `Tanfield_F3_BASE_R01.dxf`.
2. Start a separate working drawing per option. Where supported, reference the base externally at the original origin, unit scale and zero rotation. Otherwise make a controlled copy, lock the five existing layers listed above and select a new active layer. Keep the archived master untouched. A layer lock is an editing safeguard, not version control.
3. Add new objects only to named proposal layers. Keep survey observations, removals, proposed works, dimensions and annotations independently switchable. A removal is an overlay identifying an existing element by ID. Leave the original visible when that overlay is switched off.
4. Tie every option and derived dataset to the exact base revision. Preserve common coordinates across plans, schedules, layers, exports and 3D. For the Tanfield transform, convert millimetres directly using `X3D = (Xcad - 310 × s) / 1000` and `Z3D = (270 × s - Ycad) / 1000`, with `s = 5080 / 72`. Use finished-floor level for vertical placement.
5. Before issue, hide all proposal layers and compare the remaining geometry with the frozen base. Check for moved, added or deleted entities, changed units, displaced origins and renamed layers. Reopen the export and repeat the overlay. Check that additions avoid structural clashes, opening swings and required clearances.
6. Where survey evidence changes the base, create a new revision with a change log. Compare revisions, flag affected objects, update dependent overlays deliberately and repeat checks. Keep previous issues reproducible.

**Example layer register for future work.** Use the client's CAD convention where one exists. These are suggested new layers, separate from the existing five.

| Layer | Purpose | Example information |
|---|---|---|
| `A-SURVEY-CHECK` | Unresolved measurements and observations | Evidence, discrepancy, owner and status |
| `A-DEMO` | Proposed removals | Target existing ID and option |
| `A-ROOM` | Closed room polygons | Room ID, function, capacity and area basis |
| `A-PARTITION`, `A-DOOR`, `A-GLAZING` | Internal construction | Type, height, thickness, host and opening |
| `I-FURNITURE`, `I-JOINERY` | Desks, seating, fitted furniture | Product ID, quantity and clearance envelope |
| `I-FLOOR`, `I-CEILING`, `I-ACOUSTIC` | Finish zones and overhead treatments | Finish code, level, product and area |
| `E-LIGHTING`, `E-POWER`, `E-DATA`, `M-HVAC` | Coordinated services | Reference, mounting level and system |
| `A-DIMS`, `A-NOTES`, `A-CLEARANCE` | Documentation and spatial checks | Dimension source, note and clearance basis |

**Example.** To test a new eight-seat meeting room, place its closed boundary on `A-ROOM`, partition runs on `A-PARTITION`, door on `A-DOOR` and table and chairs on `I-FURNITURE`. Assign stable IDs. Link the door to its opening and host partition. Switching off the option should reveal the unchanged existing suite. Another option can use the same base without copying the first proposal.

### 5.3 Choose a CAD format and preserve BIM information

Keep **one geometric master** for each revision. DXF is the default for this automated workflow. Produce a compatible DWG if the receiving team requires it. If a consultant supplies an authoritative native DWG with intelligent objects, retain it intact and record the DXF as a derived working reference. Resolve updates through the designated master. Never maintain two independently edited master drawings.

| Deliverable | Role and limitations |
|---|---|
| DXF | Editable interchange geometry, layers, blocks, attributes and application-specific extended data (XDATA). A project ID on a drawing entity can link it to structured information. Check the receiving application retains it. |
| DWG | AutoCAD's native format. Specialist applications such as AutoCAD Architecture can store walls, doors and property sets. Other readers may need an object enabler or see only a proxy. Converting linework to DWG does not classify the geometry. |
| Object register | Keep a stable ID, class, base revision, option, geometry reference, location, level, units, properties, relationships and evidence for each element. CSV is suitable for flat schedules. JSON or a database can preserve relationships. |
| IFC | Use when an open BIM exchange is needed. Map classified objects and relationships into an agreed schema and export scope. Reopen the result in an independent viewer and verify object types, quantities, properties, units, placement and relationships. Retain the native authoring model when supplied. |

A layer controls visibility. A persistent object ID preserves identity. A property set describes the object. A relationship explains how it fits into the building. A group of lines labelled “door” needs explicit interpretation before a BIM application can treat it as a hosted door. Never rely solely on CAD handles or layer names as persistent identifiers.

**Example object record for a proposed option, independent of the current Tanfield drawing**

```json
{
  "id": "F3-A-D001",
  "baseRevision": "R01",
  "option": "A",
  "status": "proposed",
  "layer": "A-DOOR",
  "class": "IfcDoor",
  "openingId": "F3-A-O001",
  "hostWallId": "F3-A-W001",
  "roomId": "F3-A-R001",
  "widthMm": null,
  "evidence": "Design assumption. Width to be confirmed."
}
```

For IFC, represent the partition as `IfcWall`, its void as `IfcOpeningElement` and the door as `IfcDoor`. Map the void and filling relationships explicitly. Preserve IFC GlobalIds across revisions for unchanged objects and maintain a mapping to project IDs. A JSON record alone is not an IFC export.

**Tanfield status.** The inspected DXF contains linework, curves, circles, labels and a boundary. No model-space entities carried XDATA or extension dictionaries. Treat it as the starting geometry for future enrichment. No DWG, classified BIM model or IFC deliverable was created in this exercise.

**Technical references.** [Autodesk DXF interchange](https://help.autodesk.com/cloudhelp/2025/ENU/AutoCAD-DXF/files/GUID-73E9E797-3BAA-4795-BBD8-4CE7A03E93CF.htm), [DXF extended data](https://help.autodesk.com/cloudhelp/2024/ENU/AutoCAD-DXF/files/GUID-A2A628B0-3699-4740-A215-C560E7242F63.htm), [AutoCAD Architecture property sets](https://help.autodesk.com/cloudhelp/2026/ENU/AutoCAD-Architecture/files/GUID-0C27882D-A4BA-4910-9853-951A9EF8937F.htm), [object enablers](https://help.autodesk.com/cloudhelp/2023/ENU/Navisworks/files/GUID-BA7FE308-D8D8-4723-9804-E70274178C1A.htm), [ezdxf and ODA conversion](https://ezdxf.readthedocs.io/en/stable/addons/odafc.html) and [buildingSMART IFC 4.3](https://standards.buildingsmart.org/IFC/RELEASE/IFC4_3/HTML/content/introduction.htm).

## 6. Build the empty shell first

The original viewer used selected coordinates from the same PDF as the CAD drawing. The DXF and the viewer were parallel reconstructions. There was no automatic DXF-to-3D import. This distinction explains why small perimeter details differ. For future work, read the checked base DXF and its object register to generate the shell and plan. Apply proposal layers by revision and option. Record any simplification for display and use the checked CAD geometry for dimensional work within its stated accuracy.

**Build order**

1. Form a closed floor polygon in XZ. Use the same outline for floor, soffit, plan and navigation. Triangulate the face with Three.js `ShapeGeometry`. Extrude or place wall segments from endpoint pairs. Verify inward and outward faces from both sides.
2. Classify each edge as opaque wall, external window, atrium glazing, door or opening. Trace the long diagonal window wall, the shorter end bay and the segmented curved atrium frontage separately. A curved glazed partition here faces an internal gallery.
3. Place the round and octagonal columns using plan centres. The viewer represents four round and four octagonal columns. It uses approximate radii of 0.40 m and 0.55 m respectively. Check boundary columns against the wider CAD crop before copying this count to a new model.
4. Add the ceiling, glazing sills, heads, mullions, thresholds and external parapet. First-pass assumptions included 0.14 m wall thickness, 0.38 m external sill, 0.17 m head and a target mullion spacing near 1.48 m. Keep these editable.
5. Set the camera at 1.65 m eye height, with a 66° vertical field of view in walkthrough and 50° in overview. Reject positions outside the floor polygon or inside a column plus 0.16 m clearance. This is a navigation aid. It cannot certify an accessible route.
6. Review the white model at the doorway, along each window line and under the atrium curve. Correct mirrored plans, floating elements, blocked doors, light leaks or misplaced columns before adding finishes.

### Finish research and implementation

Read the [Tanfield brochure](https://tanfield-edinburgh.com/wp-content/uploads/2024/10/Tanfield_Brochure-2024.pdf) in context. Pages 3, 4 and 7 establish the site. Page 5 gives specifications. Page 6 shows the shared atrium. Page 9 identifies the first-floor photograph and suite schedule. Compare the [360imagery project](https://www.360imagery.co.uk/portfolio/tanfield/) and [property tour](https://www.360imagery.co.uk/virtualtour/commercial/1_tanfield/index.html) where available. Label a photograph taken elsewhere in the building accordingly.

| Mode | Interpretation used in the explorer |
|---|---|
| White model | Light neutral surfaces, simplified glazing, ceiling grid and structural elements for judging the shell |
| Existing | Grey flooring, pale walls, dark glazing frames, privacy film, suspended lighting and ceiling detail informed by the marketing photographs |
| Atrium | Curved gallery, glass balustrades, rooflight, pale stone, timber and planting. Exact levels, planting and views are illustrative |

The finish switch changes materials and detail groups in place. It preserves the footprint, camera and active viewpoint. The existing-finish floor and ceiling each use a 2,048 × 2,048 canvas representing 40 m square. A seeded pattern adds tile variation, light and contact shading. Repeated luminaires and gallery parts use instancing. The finish preference is kept locally when storage is available.

## 7. Reconstruct the exterior and register it to the glazing

### Collect and rank the evidence

Prefer a client-authorised panorama taken at the relevant windows. Next use measured camera positions, nearby geotagged photographs, aerial views and maps. A camera position, the subject position and the photographer's heading describe different things. Record all three, together with height, date, season, visibility and permitted use.

| Source | Question it helped answer |
|---|---|
| [City of Edinburgh Council, Tanfield House survey and site plan](https://www.edinburgh.gov.uk/downloads/file/23069/tanfield#page=2) | Where do the building wings, approaches, Water of Leith, Glenogle Road and Howard Street sit relative to one another? This is historic evidence. |
| [Film Edinburgh, Canonmills](https://www.filmedinburgh.org/Locations/Water-of-Leith-Canonmills-1174) | What do the local paths, bridges and riverside setting look like at street level? |
| [Geograph, Malc McDonald](https://www.geograph.org.uk/photo/4409819) and [Christine Johnstone](https://www.geograph.org.uk/photo/1919760) | How do trees and banks screen the water? The first photo records camera grid NT 2518 7507 and subject NT 2517 7505. |
| [Wikimedia Commons, Brandon Terrace](https://commons.wikimedia.org/wiki/File:Brandon_Terrace,_Tanfield,_Edinburgh_-_geograph.org.uk_-_4409824.jpg) | Where was the photographer standing? The camera is recorded at 55.962704, -3.199757, heading 202°. That is a street reference, not the F3 window position. |
| [Google Maps location](https://www.google.com/maps/search/?api=1&query=Tanfield%2C+1+Inverleith+Row%2C+Edinburgh) and [Google Earth](https://earth.google.com/web/) | Potential checks on bearings and massing. No Google Earth model or Street View pixels were imported. [Google's guidance](https://about.google/brand-resource-center/products-and-services/geo-guidelines/#street-view) excludes extracting and stitching Street View images into a separate panorama. |

The original version used a shader sky, simple trees, water, paths and modelled tenements. A phone screenshot showed that the trees read as solid polygonal forms. For the new panorama we used ChatGPT image generation for both panels and Node.js with ImageMagick to prepare the WebP texture. The final version replaced those objects with a single wraparound texture while preserving the nearby sill and parapet geometry.

### Create the panorama

1. Orient the floor plan using the atria, entrance, street edges and roof plan. Trace a ray from each proposed camera through the glass. Identify foreground, middle distance and skyline. Treat the resulting bearing as approximate unless it is surveyed.
2. Use the aerial photograph as context for generating a first-floor outward view. For Tanfield the illustration assumed roughly 6 m above external ground. The internal camera height stayed at 1.65 m. These dimensions have different origins.
3. Generate two complementary 2,172 × 724 panels. Keep the horizon at mid-height, verticals upright, season and sunlight consistent. The forward view includes approach gardens, mature trees, sandstone tenements, slate roofs and a glimpse of water. The return view continues through woodland and office grounds to the stone façade. Put the joins in foliage or masonry.
4. Compare both ends before packing. Discard the duplicated river in the second panel. In this case the front panel fades into the return over output columns 1,960 to 2,070. The return samples column `x - 1582` across the main join. Blend the small wrap seam at the opposite edge, soften upper and lower extremes and encode as WebP. The final asset was 3,744 × 1,056 pixels and 719,800 bytes. Recalculate the overlaps for new images.
5. Map the image to the inside of a fixed, unlit sphere, centred at (0, 1.65, 4) m, radius 64 m. Use sRGB, horizontal repeat, clamped polar colours, no fog, no tone mapping and no depth writes for the image. The rendered sphere covers 360° horizontally. Sky and ground at extreme elevations are softened extensions.
6. The final texture start is -89° relative to the plan's positive Z axis. For a hit on the sphere, subtract its centre to get `d`. The horizontal texture coordinate is `wrap01((atan2(-d.x, d.z) - startRadians) / (2π))`. Use the same convention for WebGL and software rendering. The standard Three.js sphere needs its U direction reversed. Centre the texture vertically and scale its V span by `width / (2 × height)`.
7. Walk between windows. Check the horizon, apparent height, mullion alignment, visibility behind columns and both seams. Turning the camera should reveal a continuous scene. A single panorama cannot reproduce independent parallax for each tree and building. For survey-level sightlines, capture multiple authorised, registered window panoramas or build a measured context model.

**Reusable image brief**

> Create a continuous, wide cylindrical panorama from [floor and external eye height] looking towards [landmarks in left-to-right order]. Use [authorised references] for massing, local materials and landscape. Keep the horizon at half height and verticals straight. Match [weather, season and light]. Show the exterior only. Exclude the office, window frames, text and borders. For the reverse panel, continue [right edge] at its left and meet [left edge] at its right.

Generated imagery must be identified in the viewer. Retain original assets if exact replay matters. Repeating a prompt can produce a different skyline.

## 8. Deliver an interactive mobile viewer

The live site is a static HTML, CSS and JavaScript application. It uses locally hosted Three.js revision 160 and needs no live mapping service. The deployed source files are under `dist/`.

| File | Responsibility |
|---|---|
| `index.html`, `style.css` | Initial status panel, responsive layout, controls, model information and evidence links |
| `startup.js` | Timing, visible checkpoints, retry, prior unfinished stage, dynamic imports and diagnostics |
| `app.js` | Plan coordinates, geometry, scene, camera, movement, floor plan and bookmarks |
| `finishes.js` | Procedural materials, ceiling, lights, internal gallery and finish switching |
| `panorama.js`, `canonmills.webp` | Asynchronous panorama loading, spherical texture coordinates and software sampling |
| `software-renderer.js` | Canvas 2D projection, near-plane clipping, sorted faces and textured surfaces when WebGL is unavailable |
| `three.module.js`, `first-floor.jpeg`, `atrium.jpeg` | Local runtime and the two photographic references |

**Navigation.** Support drag to look, joystick or WASD to move, plan taps to relocate, and orbit and zoom in overview. Keep ceiling and exterior switches independent. The phone has previous and next controls plus a viewpoint selector. Preserve the camera when changing finishes.

| View | URL parameter | Acceptance check |
|---|---|---|
| Entrance | `?view=entry` | Arrive within the suite, clear of the door and columns |
| Open floor | `?view=centre` | See the extent and depth of the shell |
| Window walk | `?view=line` | Check alignment of columns, sills, mullions and ceiling |
| Treetops | `?view=window` | See the main panorama. Turn right and move closer to the glazing to inspect the wooded bank |
| End bay | `?view=bay` | See a different portion of the panorama through the short elevation |
| The curve | `?view=curve` | Inspect curved internal glass, privacy film and gallery |
| Atrium | `?view=atrium` | Look into the shared volume, with the city panorama concealed by geometry |

### Diagnose a start-up failure in the right order

On the iPhone, the original in-app progress bar could obscure the entire site. A screenshot of that bar could not establish whether the renderer had started. The user confirmed the diagnostic build opened. The original cause remains unproven.

| Last visible signal | Next test |
|---|---|
| Host progress bar only | Compare the same private URL in Safari and the in-app viewer with the same account. Check access, network and the initial page response |
| Page received | The HTML appeared. Check retrieval and execution of the start-up script |
| Ready to test | In `?debug=1` this is intentional. Tap **Start 3D** |
| Loading the interface or Three.js | Check stylesheet and module paths, status codes, content types and caching |
| Starting WebGL or software view | Record renderer selection, canvas size, pixel ratio and any graphics error |
| Creating a texture or building the atrium | Time each synchronous operation. Test a smaller or precomputed map if measurements support it |
| First frame or next frame | Check shader compilation, context loss, visibility and animation callbacks |
| Explorer ready, exterior absent | Check the separate panorama status in Model information, WebP request and decode, Exterior switch and camera direction |

The first status panel is ordinary HTML. It appears before heavy modules. The loader lets the browser paint between major operations, displays elapsed times and offers Retry after eight seconds at a step when the event loop is responsive. A local checkpoint survives an interrupted load for up to one hour when storage works. The panorama loads independently and the log can stay open after success. A blocked main thread can also freeze a timer.

We retained WebGL and a Canvas fallback. A C++ or WebAssembly rewrite would warrant a separate benchmark showing that CPU work dominates. Measure cold and warm loads, time to a usable frame, panorama-ready time and frame rate on the intended device before changing architecture.

## 9. Validate, publish and hand over

1. Confirm the base revision, hide the proposals and compare the source, master DXF, CAD preview and white model at the same orientation. Check extents, handedness, openings and all boundary changes. Retain an exceptions list.
2. Test all seven bookmarks, returns from overview, finish changes, plan taps, collisions and exterior visibility. Repeat on a narrow portrait display, landscape and desktop. Verify turning, touch movement and scrolling within dialogs.
3. Test the diagnostic link, a missing resource, a slow step and an interrupted start. Verify the normal link reaches the model without a manual start. Where possible test hardware WebGL and force the software path separately.
4. Check syntax, preview locally, inspect screenshots, package only deployable files and preserve the existing audience. For this project the deploy manifest points at `dist/`. Save the source revision and verify the deployment status. Use a normal HTTP server for local replay, since ES modules rely on web loading.
5. Keep the frozen base DXF, control checks, revision-specific overlays, layer and object registers, original references, assumptions, chosen site settings, approvals, final WebP and revision together. Recheck publication rights and access before distributing a client link.

**What was verified here.** The CAD extraction and plot were replayed. The browser used the software rendering path for visual checks at the windows. Five mathematical ray tests confirmed agreement with the WebGL sphere's horizontal coordinates. The user confirmed the earlier diagnostic build loaded on the iPhone. Final iPhone WebGL appearance and real-world sightlines remain unverified. Site measurement is outside the agreed scope.

| Published version | Change | Git revision |
|---|---|---|
| 1 | White shell, navigation, conceptual exterior and fallback | `636aff7` |
| 2 | Existing finishes, references and atrium | `e76e54d` |
| 3 | Viewpoint navigation | `cbddb20` |
| 4 | Diagnostic start-up and retry | `9c6ee47` |
| 5 | Wraparound panorama and direct viewpoint links | `9edcd4147ad1dc31f367c1a1108f70f08726df47` |

## 10. Turn the method into a skill or an application

The following design is a recommendation for reuse. The case was completed through a combination of research, judgement, scripts and a custom viewer.

| Stage | Input | Save | Condition for proceeding |
|---|---|---|---|
| Brief | Client answers | `brief.json`, `areas.csv` | Space totals reconcile and any unresolved requirements are visible |
| Research | Location, area, handover | `candidates.csv`, `sources.csv` | Each candidate has a suite-specific source and plan confidence rating |
| Selection | Shortlist and exceptions | `decision.md` | Confirm building, floor, whole or split, and intended use |
| Base drawing | Source plan and agreed accuracy basis | `BASE_R01.dxf`, `preview.pdf`, `checks.json` | Check plan-to-DXF alignment, record the agreed basis and freeze the reference revision. Tanfield requires no survey step |
| Fit-out options, when commissioned | Frozen base revision and brief | `OPTION_A_R01.dxf`, `layers.csv`, `objects.json` | Proposal layers hide cleanly, base geometry unchanged, object references resolve |
| CAD or BIM exchange, when requested | Checked drawing or classified model | DWG or IFC and exchange report | Target application reopens the file with required geometry, IDs, properties and relationships intact |
| Interpretation | Referenced base DXF, selected overlays and photographic evidence | `shell.json`, `materials.json` | Wall types, heights, columns and uncertain features reviewed |
| Context | Bearing references and permitted assets | `panorama.webp`, `context.json` | Seams and orientation checked, provenance displayed |
| Viewer | Shell, context and named views | `dist/`, `qa.md` | Touch, desktop, rendering paths and diagnostics tested or limits recorded |
| Release | Reviewed preview and audience | `release.json` | Correct revision, access, live link and rollback reference recorded |

### Suggested minimum project record

```json
{
  "project": "Tanfield",
  "floor": 1,
  "suite": "F3",
  "extent": "whole",
  "purpose": "concept visualisation",
  "brief": {"employees": 20, "clientRoomSeats": [8, 8, 12], "targetSqFt": 6250},
  "source": {"job": "P2023-0757", "sheet": "Option 1", "pageIndex": 0,
             "nominalScale": 200, "sheetSize": "A3", "surveyVerified": false},
  "designBasis": {"scope": "Tanfield F3 design exercise only",
                  "assumeSurveyMatchesPlan": true, "surveyVerificationRequired": false,
                  "planToDxfCheckRequired": true, "agreedOn": "2026-12-18"},
  "baseDrawing": {"file": "Tanfield F3 - Existing outline plan.dxf",
                  "units": "mm", "modelScale": 1, "originMm": [0, 0, 0],
                  "status": "accepted for design exercise", "surveyVerified": false,
                  "protectedRevision": null, "overlays": [], "objectRegister": null},
  "geometry": {"units": "m", "verticalAxis": "Y", "pdfOriginPt": [500, 440],
               "boundaryAreaM2": 656.19, "renderFaceAreaM2": 660.30,
               "heightM": 2.7, "heightEvidence": "brochure p5"},
  "context": {"type": "generated panorama", "verifiedBearing": false,
              "originM": [0, 1.65, 4], "radiusM": 64, "startDegrees": -89},
  "views": [{"id": "window", "name": "Treetops", "positionPt": [427, 441],
             "lookAtPt": [397.47, 470.52], "pitchRadians": 0.025}],
  "release": {"version": 5, "audience": "owner", "mobileWebGLVerified": false}
}
```

**Implementation split.** Use the assistant to interview the client, search for sources, compare revisions and propose classifications. Use deterministic functions for unit conversions, polygon operations, CAD generation, scene building and regression tests. Ask for human judgement at meaningful decisions such as accepting weak scale evidence, choosing an ambiguous split or approving an illustrative view. Changing the lighting should not require repeating the property search.

**Evidence record.** Give every source a stable ID. Store `url, retrieved, fileHash, page, claim, measurementBasis, evidenceType, confidence, rights, conflict, reviewer`. Use the labels **published**, **derived**, **assumed** and **illustrative**. Preserve alternatives where sources disagree.

**Starter instruction for a future run**

> Gather the location, attendance, room capacities, design intent, handover condition and intended use. Prepare two area schedules with explicit allowances. Find three suitable properties with plan evidence and state any shortfalls. Once a suite is chosen, record the agreed design basis, preserve the original, check scale and classify existing versus proposed elements. For the Tanfield F3 exercise, assume the plan matches site conditions and proceed without a survey. Create a 1:1 layered DXF of the existing conditions. Audit it against source evidence and document accuracy, unresolved dimensions and allowed uses. Freeze the base revision and preserve it as the common reference. Add future elements on separate, named layers with stable object IDs. Check that hiding them restores the original base. Derive the mobile-first white shell from the base, add evidence-led finishes and a labelled exterior panorama, retain diagnostic logging, test navigation and return the agreed outputs with assumptions, source links and release details. Never invent missing dimensions or claim that a generated view is a site photograph.

## Appendix A. Reproduce the Tanfield CAD extraction

The original project files below require access to the owner's Library. For another project, obtain the corresponding authorised originals.

- [3 Lochside Avenue - Third floor outline plan.pdf](https://chatgpt.com/library?file_id=libfile_fde3_f-f7c76f2b63108191ba7e06d627ceed85_03bc9eb94f9881919746986024ddf9fd&account_id=personal)
- [6 Lochside Avenue - Outline floor plans.pdf](https://chatgpt.com/library?file_id=libfile_fde3_f-7bcca33730708191824018034c061f1f_03bc9eb94f9881919746986024ddf9fd&account_id=personal)
- [Tanfield - Suite F3 original architectural plan.pdf](https://chatgpt.com/library?file_id=libfile_fde3_f-788df7a2e5c88191b8f3ef4d7727598d_03bc9eb94f9881919746986024ddf9fd&account_id=personal)
- [Tanfield F3 - Existing outline plan.dxf](https://chatgpt.com/library?file_id=libfile_fde3_f-89f2d6955b908191999ddbde65412778_03bc9eb94f9881919746986024ddf9fd&account_id=personal)
- [Tanfield F3 - CAD outline preview.pdf](https://chatgpt.com/library?file_id=libfile_fde3_f-4e7824ba5f548191ac149faf01b75fd2_03bc9eb94f9881919746986024ddf9fd&account_id=personal)

The replay below uses the original **Trident sheet**. The source hash in the working folder was `3f9b00e85f6e1eb342e3b90990839e8c6c9ebd964b19c98a2e0397b394c0e3c7`. The building brochure hash was `44463dcd905cde10497489050bf645976561c8d28a81f4475dd070b8d4fa7d1c`. Document processing can change hashes. If the sheet changes, verify the drawing and reselect paths before reusing any indices.

Save the two Python blocks as `make_cad.py` and `preview.py` in a fresh work folder. Put the original sheet under `output/pdf/` with the filename used below. Use an isolated Python environment. The commands assume a POSIX shell.

```bash
python -m pip install PyMuPDF==1.26.6 ezdxf==1.4.5 matplotlib==3.10.8 numpy==2.3.5
mkdir -p output/pdf output/cad tmp/pdfs
python make_cad.py
MPLBACKEND=Agg python preview.py
```

These scripts recreate the original, unlocked reference. Apply section 5.1 and 5.2 before starting any fit-out work. The appendix includes the project-specific extraction and preview code so the document can be used independently of the temporary work folder. The additional source checks guard against applying Tanfield path indices to a different drawing.

### A1. Extract and audit

```python
import fitz, ezdxf, math, collections
from ezdxf import units
from ezdxf.math import Vec3
from ezdxf.enums import TextEntityAlignment
from pathlib import Path
p=fitz.open('output/pdf/Tanfield - Suite F3 original architectural plan.pdf')[0]
drawings=p.get_drawings()
if p.rotation or abs(p.rect.width-1191)>0.5 or abs(p.rect.height-842)>0.5 or 'P2023-0757' not in p.get_text():
    raise ValueError('Check the source sheet, orientation and scale before extraction.')
for seq,colour,count in [(4506,(0.,0.,1.),36),(4699,(1.,0.,0.),35)]:
    path=next((q for q in drawings if q['seqno']==seq),None)
    if not path or path['color']!=colour or len(path['items'])!=count:
        raise ValueError('Boundary path has changed. Reinspect the source drawing.')
doc=ezdxf.new('R2018',setup=True)
doc.units=units.MM
doc.header['$MEASUREMENT']=1
doc.header['$LUNITS']=2
doc.header['$LUPREC']=0
doc.header['$INSUNITS']=4
doc.header['$LWDISPLAY']=True
m=doc.modelspace()
for name,color,lw,lt in [
    ('A-EXIST-PRIMARY',7,25,'CONTINUOUS'),('A-EXIST-FINE',8,9,'CONTINUOUS'),
    ('S-COLUMNS',7,30,'CONTINUOUS'),('A-DEMISE-REF',4,13,'CONTINUOUS'),
    ('A-CORE-LABELS',8,13,'CONTINUOUS')]:
    doc.layers.new(name,dxfattribs={'color':color,'lineweight':lw,'linetype':lt})
# Coordinate origin: lower-left of the source plan crop; +Y is page up, not verified north.
scale=200*25.4/72
origin=(190,710)
def cad(q):
    return (round((q[0]-origin[0])*scale,3),round((origin[1]-q[1])*scale,3))
columns=[(380.7,251.5),(572.1,251.5),(763.4,251.5),(285.0,346.6),(380.7,442.2),(476.4,538.0),(572.1,442.3),(763.3,442.3),(763.2,633.9)]
# Source vector linework, omitting fill triangulation, coloured markings, duplicate overlays, labels and marketing sheet.
seen=set()
for d in drawings:
    r=d['rect']
    if r.x0<190 or r.x1>800 or r.y0<190 or r.y1>710 or d['color']!=(0.,0.,0.) or d['type']!='s' or d['seqno']>=4506: continue
    layer='A-EXIST-PRIMARY' if d['width'] else 'A-EXIST-FINE'
    if any(r.x0>=cx-12 and r.x1<=cx+12 and r.y0>=cy-12 and r.y1<=cy+12 for cx,cy in columns):
        layer='S-COLUMNS' if d['width'] else layer
    attrs={'layer':layer}
    def line(a,b):
        a,b=cad(a),cad(b)
        if math.dist(a,b)<0.1:return
        key=tuple(sorted((a,b)))
        if key in seen:return
        seen.add(key);m.add_line(a,b,dxfattribs=attrs)
    # True circles replacing four-cubic circular paths, within a small boundary tolerance.
    its=d['items']
    if len(its)==4 and all(it[0]=='c' for it in its) and abs(r.width-r.height)<.1 and any(r.x0>=cx-12 and r.x1<=cx+12 and r.y0>=cy-12 and r.y1<=cy+12 for cx,cy in columns):
        center=cad(((r.x0+r.x1)/2,(r.y0+r.y1)/2));radius=(r.width+r.height)/4*scale
        key=('circle',round(center[0],1),round(center[1],1),round(radius,1))
        if key not in seen:
            m.add_circle(center,radius,dxfattribs={'layer':'S-COLUMNS'});seen.add(key)
        continue
    for it in its:
        if it[0]=='l':line(it[1],it[2])
        elif it[0]=='c':
            pts=tuple(cad(q) for q in it[1:])
            key=('spline',min(pts,pts[::-1]))
            if key not in seen:
                if any(math.dist(pts[0],q)>.01 for q in pts[1:]):
                    m.add_open_spline([Vec3(*q) for q in pts],degree=3,dxfattribs=attrs);seen.add(key)
        elif it[0]=='qu':
            q=it[1];ps=[q.ul,q.ur,q.lr,q.ll,q.ul]
            for a,b in zip(ps,ps[1:]):line(a,b)
        elif it[0]=='re':
            r=it[1];ps=[(r.x0,r.y0),(r.x1,r.y0),(r.x1,r.y1),(r.x0,r.y1),(r.x0,r.y0)]
            for a,b in zip(ps,ps[1:]):line(a,b)
# Construct the entire suite boundary directly from the two source hatch boundaries;
# bridge the original proposed split gap, omit the proposed partition lines and redundant final blue segment.
def pathpts(n):
    d=next(d for d in drawings if d['seqno']==n)
    return [tuple(d['items'][0][1])]+[tuple(it[2]) for it in d['items']]
red,blue=pathpts(4699),pathpts(4506)
boundary=[*red[:34],*blue[5::-1],*blue[34:6:-1]]
# Place the boundary reference on its own switchable layer.
poly=m.add_lwpolyline([cad(q) for q in boundary],close=True,dxfattribs={'layer':'A-DEMISE-REF'})
# Existing core labels only from source; positioned separately for optional use.
for line in [(302,236,'FIRE EXIT'),(599,257,'FIRE EXIT'),(668,276,'FIRE EXIT'),(628,534,'FIRE EXIT'),(566,644,'STAIR 4'),(780,267,'ACCESS WC'),(780,316,'MALE WC')]:
    x,y,t=line
    m.add_text(t,height=210,dxfattribs={'layer':'A-CORE-LABELS'}).set_placement(cad((x,y)),align=TextEntityAlignment.MIDDLE_CENTER)
# Set a convenient initial view and drawing limits.
doc.set_modelspace_vport(height=40000,center=(21500,18500))
doc.header['$LIMMIN']=(0,0);doc.header['$LIMMAX']=(45000,40000)
out=Path('output/cad/Tanfield F3 - Existing outline plan.dxf')
if out.exists():
    raise FileExistsError('Choose a fresh work folder to preserve earlier results.')
doc.saveas(out)
check=ezdxf.readfile(out)
audit=check.audit()
area=abs(sum(a[0]*b[1]-a[1]*b[0] for a,b in zip(boundary,boundary[1:]+boundary[:1])))/2*scale**2/1e6
print('DXF',len(check.modelspace()),collections.Counter(e.dxftype() for e in check.modelspace()),'audit errors',len(audit.errors),'fixes',len(audit.fixes),'units',check.units)
print('combined reference area',area,'sqm',area*10.7639,'sqft')
print('dimension check',124.68*scale,'mm')
print('extent of reference', (max(x for x,y in boundary)-min(x for x,y in boundary))*scale,(max(y for x,y in boundary)-min(y for x,y in boundary))*scale)

```

### A2. Plot the A3 preview

```python
import ezdxf, matplotlib.pyplot as plt, numpy as np
from matplotlib.collections import LineCollection
from matplotlib.path import Path
from matplotlib.patches import PathPatch, Circle
from pathlib import Path as P
doc=ezdxf.readfile('output/cad/Tanfield F3 - Existing outline plan.dxf')
m=doc.modelspace()
fig=plt.figure(figsize=(420/25.4,297/25.4),facecolor='white')
# Plot 1:200 on A3, 430 x 370 PDF region (about 43 x 36.7m); axes physically 220x185 mm for these extents.
W,H=44000,38000
left,bottom=90,55
ax=fig.add_axes([left/420,bottom/297,(W/200)/420,(H/200)/297])
ax.set_xlim(0,W);ax.set_ylim(0,H);ax.set_aspect('equal');ax.axis('off')
styles={
'A-EXIST-PRIMARY':('#20252b',.65),'A-EXIST-FINE':('#b3bac1',.23),'S-COLUMNS':('#20252b',.82),
'A-DEMISE-REF':('#069b95',.72),'A-CORE-LABELS':('#5f6d79',.40)}
groups={k:[] for k in styles}
for e in m:
    key=e.dxf.layer;c,lw=styles[key]
    if e.dxftype()=='LINE':groups[key].append([(e.dxf.start.x,e.dxf.start.y),(e.dxf.end.x,e.dxf.end.y)])
    elif e.dxftype()=='SPLINE':
        q=np.array(e.control_points)[:,:2]
        ax.add_patch(PathPatch(Path(q,[Path.MOVETO,Path.CURVE4,Path.CURVE4,Path.CURVE4]),fill=False,color=c,linewidth=lw, zorder=2))
    elif e.dxftype()=='CIRCLE':
        ax.add_patch(Circle((e.dxf.center.x,e.dxf.center.y),e.dxf.radius,fill=False,color=c,lw=lw,zorder=4))
    elif e.dxftype()=='LWPOLYLINE':
        pts=list(e.get_points('xy'));pts.append(pts[0])
        ax.plot([p[0] for p in pts],[p[1] for p in pts],color=c,lw=lw,ls='--',zorder=3)
    elif e.dxftype()=='TEXT':
        q=e.dxf.align_point
        ax.text(q.x,q.y,e.dxf.text,fontsize=4.5,ha='center',va='center',color=c,zorder=5)
for k,ls in groups.items():
    if ls:ax.add_collection(LineCollection(ls,colors=styles[k][0],linewidths=styles[k][1],zorder=1 if k=='A-EXIST-FINE' else 2))
fig.text(.055,.942,'TANFIELD  /  SUITE F3',fontsize=24,fontweight='bold',color='#20252b')
fig.text(.055,.902,'Existing outline plan  |  First floor  |  7,062 sq ft marketed area',fontsize=12,color='#536170')
fig.text(.055,.845,'BASE PLAN',fontsize=9,fontweight='bold',color='#069b95')
fig.text(.055,.81,'CAD model 1:1 in mm\nPreview 1:200 at A3\nReference boundary shown\nin dashed teal',fontsize=9,color='#536170',va='top',linespacing=1.5)
fig.text(.055,.19,'5 m',fontsize=8,color='#536170')
# 5m @ 1:200 = 25mm scale bar
b=fig.add_axes([.055,.17,25/420,.012]);b.set_xlim(0,5);b.set_ylim(0,1);b.axis('off')
for i in range(5):b.add_patch(plt.Rectangle((i,0),1,1,facecolor='#20252b' if i%2==0 else 'white',edgecolor='#20252b',lw=.6))
fig.text(.055,.075,'Concept design only. Extracted from original letting plan; no measured survey. Drawing orientation is unchanged from the source.',fontsize=8.5,color='#536170')
fig.text(.945,.045,'18 DEC 2026  |  REV 01',fontsize=8.5,color='#536170',ha='right')
fig.savefig('output/pdf/Tanfield F3 - CAD outline preview.pdf')
fig.savefig('tmp/pdfs/cad_preview.png',dpi=110)

```

## Appendix B. Recreate the panorama packing step

Use this only for the two matching Tanfield panels or to understand the packing calculation. For another site, choose a new overlap by inspecting both panels side by side. Archive the finished WebP with its camera transform for exact visual replay.

Save the following as `pack-matte.cjs`. In a fresh folder, give it a forward image named `front.png` and a return image named `return.png`, both 2,172 × 724 pixels. Run `node pack-matte.cjs` with Node.js and ImageMagick 7 available. The result is `canonmills.webp`. Its centre strip preserves the scene. Its outer rows soften the extreme upward and downward views. Adjust the seam, horizon, colour of the polar regions and compression for a new location.

```javascript
// Pack two original generated panels into a single 360 degree equirectangular texture.
// The back panel overlaps the tree canopy. Feather the overlaps in texture space.
const {execFileSync:run}=require('node:child_process'),fs=require('fs')
const paths=['front.png','return.png']
if (fs.existsSync('canonmills.webp')) throw new Error('Output already exists')
for (const path of paths) {
  const dims=run('magick',['identify','-format','%wx%h',path]).toString()
  if (dims!=='2172x724') throw new Error('Recalculate the mapping for these dimensions')
}
const [a,b]=paths.map(p=>run('magick',[p,'-depth','8','RGB:-'],{maxBuffer:8e6}))
const w=3744,h=1056,n=2172,H=724,atlas=Buffer.alloc(w*h*3)
const clamp=v=>Math.max(0,Math.min(1,v))
function fade(v){v=clamp(v);return v*v*(3-2*v)}
for(let y=0;y<h;y++){
 const z=y-h/2

 const delta=Math.sign(z)*Math.max(Math.abs(z)-300,0)
 const sample=Math.round(366+z-delta+Math.sign(z)*56*(1-Math.exp(-Math.abs(delta)/56)))
 const amount=fade((Math.abs(z)-312)/214), edge=z<0?[125,181,237]:[45,66,31]
 for(let x=0;x<w;x++){
   let frontX=x,backX=x-1582
   let f=fade((x-1960)/110)
   if (x<6){ f=1-fade(x/6);backX=x+2162 }
   for(let c=0;c<3;c++){
     let v=0
     if(f<1)v+=(1-f)*a[(sample*n+frontX)*3+c]
     if(f>0)v+=f*b[(sample*n+backX)*3+c]
     atlas[(y*w+x)*3+c]=Math.round((1-amount)*v+amount*edge[c])
   }
 }
}
// Smooth the transition to the polar caps above and below the window sightlines.
for (let y=0;y<h;y++){
 const d=Math.abs(y-h*.5)-305
 if (d<0)continue
 const radius=Math.ceil(d*d/340)
 const line=Buffer.from(atlas.subarray(y*w*3,(y+1)*w*3))
 for(let c=0;c<3;c++){
  let sum=0
  for(let i=-radius;i<=radius;i++)sum+=line[((w+i)%w)*3+c]
  for(let x=0;x<w;x++){
   const amt=fade(d/64)
   atlas[(y*w+x)*3+c]=Math.round(line[x*3+c]*(1-amt)+amt*sum/(2*radius+1))
   sum+=line[((x+radius+1)%w)*3+c]-line[((w+x-radius)%w)*3+c]
  }
 }
}
run('magick',['-size',w+'x'+h,'-depth','8','RGB:-','-quality','81','-define','webp:method=6','canonmills.webp'],{input:atlas})
```
