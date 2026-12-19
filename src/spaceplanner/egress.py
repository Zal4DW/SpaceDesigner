"""Entry and egress gate (a design gate before any flow or fire planning).

Every shell must say where people come in and how they get out, and the
empty floor must be escapable within the travel limits of the applicable
guidance before anything is planned on it. The gate checks, against a rule
profile (rules/egress_profiles.json, chosen per project):

- opening types, entrances and egress doors (number from the occupancy);
- door jambs on the demise boundary;
- door widths, measured from the door swings in the base where found, and
  the exit capacity with the widest exit discounted;
- every exit label in the base matched by an egress door;
- travel distance on the empty floor, around columns, in one direction and
  in more than one direction, with the 45 degree test for alternatives;
- direct distance, for when the internal layout is not yet known.

A failed gate stops the build, as a failed base check does. The base drawing
stays frozen: openings and the travel analysis are marked on a copy.

This is a concept design gate. It is not a fire strategy and does not replace
a fire engineer or the building control body.
"""

from __future__ import annotations

import heapq
import json
import math
import re
from importlib import resources
from pathlib import Path

import ezdxf
import numpy as np
import shapely
from shapely.geometry import Point

from .shell import Shell

ENTRANCE_TYPES = {"entrance", "entrance-and-exit"}
EGRESS_TYPES = {"fire-exit", "entrance-and-exit"}
OPENING_TYPES = ENTRANCE_TYPES | EGRESS_TYPES | {"door"}
MARK_LAYER = "A-ENTRY-EGRESS"
TRAVEL_LAYER = "A-EGRESS-TRAVEL"

DEFAULTS = {
    "profile": "england-adb-vol2",
    "minEntrances": 1,
    "minEgress": None,
    "minClearWidthMm": 750,
    "onBoundaryToleranceMm": 150,
    "leafToClearDeductionMm": 75,
    "labelLayer": None,
    "exitLabelPattern": "FIRE EXIT",
    "labelMatchMm": 2500,
    "designOccupancy": None,
    "gridMm": 200,
    "minPassageMm": 300,
}


def load_profile(name: str) -> dict:
    data = json.loads(resources.files("spaceplanner").joinpath(
        "rules/egress_profiles.json").read_text(encoding="utf-8"))
    if name not in data:
        raise KeyError(f"Unknown egress profile {name!r}; known: {', '.join(data)}")
    return {"name": name, **data[name]}


def _labels(doc, layer: str, pattern: str) -> list[tuple[str, tuple[float, float]]]:
    found = []
    regex = re.compile(pattern, re.IGNORECASE)
    for e in doc.modelspace().query(f'TEXT MTEXT[layer=="{layer}"]'):
        text = e.dxf.text if e.dxftype() == "TEXT" else e.plain_text()
        if regex.search(text):
            found.append((text.strip(), (e.dxf.insert.x, e.dxf.insert.y)))
    return found


def required_exits(occupancy: int, profile: dict) -> int:
    for limit, exits in profile["exitsByOccupancy"]:
        if limit is None or occupancy <= limit:
            return exits
    return profile["exitsByOccupancy"][-1][1]


def exit_capacity(width_mm: float, profile: dict) -> int:
    """Most people one exit of this clear width serves."""
    table = profile["widthByOccupancy"]
    top_people, top_width = table[-1]
    if width_mm >= top_width:
        return max(top_people, int(width_mm // profile["widthPerPersonMmOver"]))
    capacity = 0
    for people, width in table:
        if width_mm >= width:
            capacity = people
    return capacity


# Travel analysis on the empty floor -------------------------------------------------

def _moves(step: float) -> list[tuple[int, int, float, list[tuple[int, int]]]]:
    """16-neighbour moves, each with the cells it passes that must be floor."""
    moves = []
    for dx in (-2, -1, 0, 1, 2):
        for dy in (-2, -1, 0, 1, 2):
            if (dx, dy) == (0, 0) or math.gcd(abs(dx), abs(dy)) != 1:
                continue
            hx, hy = dx / 2, dy / 2
            passes = {(math.floor(hx), math.floor(hy)), (math.ceil(hx), math.ceil(hy)),
                      (math.floor(hx), math.ceil(hy)), (math.ceil(hx), math.floor(hy))}
            passes.discard((0, 0))
            passes.discard((dx, dy))
            moves.append((dx, dy, step * math.hypot(dx, dy), sorted(passes)))
    return moves


def _walkable_grid(shell: Shell, step: float, min_passage_mm: float = 300.0):
    minx, miny, maxx, maxy = shell.boundary.bounds
    xs = np.arange(minx + step / 2, maxx, step)
    ys = np.arange(miny + step / 2, maxy, step)
    gx, gy = np.meshgrid(xs, ys)
    floor = shell.boundary
    if shell.columns:
        floor = floor.difference(shapely.union_all([c.footprint() for c in shell.columns]))
    if min_passage_mm > 0:
        # Drop slivers no one can stand in, such as the gap between a column and
        # the glazing, so they are not counted as cut off from the exits.
        half = min_passage_mm / 2
        floor = floor.buffer(-half, join_style="mitre").buffer(half, join_style="mitre")
    shapely.prepare(floor)
    return xs, ys, shapely.contains_xy(floor, gx, gy)


def _dijkstra(walk: np.ndarray, step: float,
              sources: dict[tuple[int, int], float]) -> np.ndarray:
    """Shortest walking distance (mm) on a 16-neighbour grid from seeded cells.

    Seeds may start below zero, which lets a seed carry an allowance.
    """
    h, w = walk.shape
    dist = np.full(walk.shape, np.inf)
    for (j, i), d0 in sources.items():
        dist[j, i] = min(dist[j, i], d0)
    heap = [(dist[j, i], j, i) for (j, i) in sources]
    heapq.heapify(heap)
    moves = _moves(step)
    while heap:
        d, j, i = heapq.heappop(heap)
        if d > dist[j, i]:
            continue
        for dx, dy, cost, passes in moves:
            jj, ii = j + dy, i + dx
            if not (0 <= jj < h and 0 <= ii < w) or not walk[jj, ii]:
                continue
            if any(not (0 <= j + py < h and 0 <= i + px < w) or not walk[j + py, i + px]
                   for px, py in passes):
                continue
            nd = d + cost
            if nd < dist[jj, ii]:
                dist[jj, ii] = nd
                heapq.heappush(heap, (nd, jj, ii))
    return dist


def _door_seeds(cells, px, py, opening, reach_mm) -> dict[tuple[int, int], float]:
    chord = shapely.LineString([opening.a, opening.b])
    near = shapely.distance(chord, shapely.points(px, py))
    return {(int(j), int(i)): float(d) for (j, i), d in zip(cells, near, strict=True)
            if d <= reach_mm}


def travel_analysis(shell: Shell, egress_doors: list, profile: dict, step: float,
                    min_passage_mm: float = 300.0) -> dict:
    """Walking and direct distances from every point of the empty floor to the exits.

    The floor is first opened by `min_passage_mm`, so only places a route of
    that width can reach count. A point has alternative directions where two
    exits within the travel limit lie at least the divergence angle apart; a
    point reached after walking L metres in one direction needs the angle
    plus `divergencePerMetreDeg` times L where the profile sets it.
    """
    xs, ys, walk = _walkable_grid(shell, step, min_passage_mm)
    cells = np.argwhere(walk)
    px, py = xs[cells[:, 1]], ys[cells[:, 0]]
    door_mids = [((o.a[0] + o.b[0]) / 2, (o.a[1] + o.b[1]) / 2) for o in egress_doors]
    reach = max(step * 1.5, min_passage_mm / 2 + step)
    seeds = [_door_seeds(cells, px, py, o, reach) for o in egress_doors]
    paths = np.vstack([_dijkstra(walk, step, s)[walk] for s in seeds])  # doors x cells, mm
    nearest = paths.min(axis=0)

    more_than_one = profile["travelMoreThanOneM"] * 1000
    bearings = np.vstack([np.arctan2(my - py, mx - px) for mx, my in door_mids])
    best_angle = np.zeros(len(px))
    for a in range(len(egress_doors)):
        for b in range(a + 1, len(egress_doors)):
            diff = np.degrees(np.abs((bearings[a] - bearings[b] + np.pi) % (2 * np.pi) - np.pi))
            ok = (paths[a] <= more_than_one) & (paths[b] <= more_than_one)
            best_angle = np.maximum(best_angle, np.where(ok, diff, 0.0))
    alternative = best_angle >= profile["alternativeAngleDeg"]

    # One-direction points: walk to where a second direction opens up, or to an exit.
    leg_seeds = {(int(j), int(i)): 0.0 for (j, i) in cells[alternative]}
    for s in seeds:
        for key, d in s.items():
            leg_seeds[key] = min(leg_seeds.get(key, math.inf), d)
    single_leg = np.where(alternative, 0.0, _dijkstra(walk, step, leg_seeds)[walk])

    # Divergence growing with distance travelled: from a point, walking L metres in
    # one direction to a point P is acceptable if the angle at P is at least the
    # base angle plus per_metre x L. So P offers a budget of (angle - base) / per_metre
    # metres, capped at the one-direction limit, and an exit offers the whole limit.
    # Seeding each P with minus its budget, a point passes where the result is <= 0.
    per_metre = profile.get("divergencePerMetreDeg", 0.0)
    divergence_short = np.zeros(len(px), dtype=bool)
    if per_metre:
        one_dir = profile["travelOneDirectionM"] * 1000
        budget = np.minimum((best_angle - profile["alternativeAngleDeg"]) / per_metre * 1000,
                            one_dir)
        div_seeds = {(int(j), int(i)): -float(b)
                     for (j, i), b in zip(cells[alternative], budget[alternative], strict=True)}
        for sd in seeds:
            for key, d in sd.items():
                div_seeds[key] = min(div_seeds.get(key, math.inf), d - one_dir)
        divergence_short = _dijkstra(walk, step, div_seeds)[walk] > 0

    # People served by each exit: floor area nearest to it by walking distance.
    nearest_door = paths.argmin(axis=0)
    share = np.bincount(nearest_door[np.isfinite(nearest)], minlength=len(egress_doors))
    share = share / max(1, share.sum())

    pts = shapely.points(px, py)
    direct = np.min(np.vstack([shapely.distance(shapely.LineString([o.a, o.b]), pts)
                               for o in egress_doors]), axis=0)
    mids = np.array([p for o in egress_doors for p in (o.a, o.b)] + door_mids)
    single = ~alternative
    single_direct = np.zeros(len(px))
    if single.any():
        targets = np.vstack([np.c_[px[alternative], py[alternative]], mids])
        tree = shapely.STRtree(shapely.points(targets))
        _, dists = tree.query_nearest(pts[single], return_distance=True, all_matches=False)
        single_direct[single] = dists

    def worst(values):
        finite = np.where(np.isfinite(values), values, -np.inf)
        k = int(np.argmax(finite))
        return round(float(values[k]) / 1000, 2), [round(float(px[k]), 1), round(float(py[k]), 1)]

    out = {"gridMm": step, "minPassageMm": min_passage_mm, "cells": len(px),
           "unreachableCells": int(np.isinf(nearest).sum()),
           "singleDirectionShare": round(float(single.mean()), 3),
           "divergenceShortCells": int(divergence_short.sum()),
           "floorShareByExit": {o.id: round(float(v), 3)
                                for o, v in zip(egress_doors, share, strict=True)}}
    for key, values in (("worstTravel", nearest), ("worstSingleDirection", single_leg),
                        ("worstDirect", direct), ("worstSingleDirectionDirect", single_direct)):
        out[f"{key}M"], out[f"{key}At"] = worst(values)
    factor = profile.get("directDistanceFactor")
    out["limits"] = {"moreThanOneDirectionM": profile["travelMoreThanOneM"],
                     "oneDirectionM": profile["travelOneDirectionM"],
                     "divergenceDeg": profile["alternativeAngleDeg"],
                     "divergencePerMetreDeg": per_metre}
    if factor:
        out["limits"] |= {"directMoreThanOneM": round(profile["travelMoreThanOneM"] * factor, 1),
                          "directOneDirectionM": round(profile["travelOneDirectionM"] * factor, 1)}
    out["_grid"] = {"x": px, "y": py, "nearest": nearest, "alternative": alternative}
    return out


def door_minimum(served: int, profile: dict) -> int | None:
    """Minimum clear opening for a door serving this many people, where the profile sets one."""
    table = profile.get("doorMinByOccupancy")
    if not table:
        return None
    for people, width in table:
        if served <= people:
            return width
    return table[-1][1]


def _check_widths(record, warnings, doors, egress, occupancy, needed, profile, rules,
                  travel) -> None:
    """Door widths and exit capacity, by the profile's width rule."""
    shares = (travel or {}).get("floorShareByExit", {})
    for d in egress:
        d["servesPeople"] = math.ceil(round(occupancy * shares.get(d["id"], 1.0), 6))
    narrow = []
    for d in doors:
        if d["type"] not in EGRESS_TYPES:
            if d["type"] in ENTRANCE_TYPES and d["clearWidthMm"] < rules["minClearWidthMm"]:
                warnings.append(f"{d['id']} is an entrance only, {d['clearWidthMm']} mm clear, "
                                f"under the {rules['minClearWidthMm']} mm an exit would need")
            continue
        minimum = max(rules["minClearWidthMm"],
                      door_minimum(d.get("servesPeople", occupancy), profile) or 0)
        d["minimumClearMm"] = minimum
        if d["clearWidthMm"] < minimum:
            narrow.append(d)
    record("clear width", not narrow,
           ", ".join(f"{d['id']} is {d['clearWidthMm']} mm, needs {d['minimumClearMm']} mm "
                     f"for {d.get('servesPeople', occupancy)} people" for d in narrow)
           if narrow else
           "every door at or above its minimum: " + ", ".join(
               f"{d['id']} {d['clearWidthMm']}/{d['minimumClearMm']} mm"
               for d in doors if d["type"] in EGRESS_TYPES))

    # Where alternative exits are needed, one may be blocked by the fire: discount the widest.
    discount = profile["discountLargestExit"] and needed > 1 and len(egress) > 1
    ranked = sorted(egress, key=lambda d: d["clearWidthMm"], reverse=True)
    usable = ranked[1:] if discount else ranked
    lead = f"{ranked[0]['id']} discounted as blocked, " if discount and ranked else ""
    if profile.get("widthRule") == "aggregate":
        need_mm = profile["aggregateMmPerPerson"] * occupancy
        have_mm = sum(d["clearWidthMm"] for d in usable)
        record("exit capacity", have_mm >= need_mm,
               f"{lead}{have_mm:.0f} mm of exit width, {need_mm:.0f} mm needed "
               f"({profile['aggregateMmPerPerson']} mm per person for {occupancy})")
    else:
        total = sum(exit_capacity(d["clearWidthMm"], profile) for d in usable)
        record("exit capacity", total >= occupancy,
               f"{lead}{total} people, {occupancy} needed")


# The gate ---------------------------------------------------------------------------

def check_entry_egress(shell: Shell, interpretation: dict, base_doc, *,
                       employees: int | None = None) -> dict:
    """Run the gate. Returns a report with `passed`, `checks`, `warnings` and `notes`."""
    rules = {**DEFAULTS, **interpretation.get("egress", {})}
    profile = load_profile(rules["profile"])
    specs = {s["id"]: s for s in interpretation.get("openings", [])}
    ring = shell.boundary.exterior
    checks: list[dict] = []
    warnings: list[str] = []
    notes: list[str] = []
    if not profile.get("verified"):
        warnings.append(f"Rule profile '{profile['name']}' not verified: "
                        f"{profile['verificationNote']}")

    def record(name: str, ok: bool, detail: str) -> None:
        checks.append({"check": name, "status": "pass" if ok else "fail", "detail": detail})

    doors = []
    for o in shell.openings:
        spec = specs.get(o.id, {})
        mid = ((o.a[0] + o.b[0]) / 2, (o.a[1] + o.b[1]) / 2)
        # Both jambs must sit on the boundary. The middle may not: a demise
        # line sometimes steps into a door recess.
        off = max(ring.distance(Point(o.a)), ring.distance(Point(o.b)))
        recess = ring.distance(Point(mid))
        if o.leaf_mm:
            clear = o.leaf_mm - rules["leafToClearDeductionMm"] * len(o.swings)
            width_from = ("door swings in the base, pair of leaves" if len(o.swings) > 1
                          else "door swing in the base")
        else:
            clear = o.width_mm
            width_from = "assumed" if spec.get("widthAssumed") else "opening points"
        doors.append({"id": o.id, "type": o.type, "name": o.name,
                      "openingMm": round(o.width_mm), "leafMm": o.leaf_mm,
                      "leaves": [sw.radius_mm for sw in o.swings],
                      "clearWidthMm": round(clear), "widthFrom": width_from,
                      "offBoundaryMm": round(off), "recessMm": round(recess),
                      "midpoint": [round(mid[0], 1), round(mid[1], 1)],
                      "positionFrom": ("door swing in the base" if o.repositioned
                                       else "label, assumed" if "label" in spec
                                       else "opening points"),
                      "roleAssumed": bool(spec.get("roleAssumed")),
                      "evidence": o.evidence})
        if recess > rules["onBoundaryToleranceMm"]:
            notes.append(f"{o.id} spans a recess {round(recess)} mm deep in the demise line")
        if width_from == "assumed":
            warnings.append(f"{o.id} width {round(clear)} mm is assumed: no door swing found")
        if "label" in spec and not o.repositioned:
            warnings.append(f"{o.id} position is assumed: placed from its label")
        if spec.get("roleAssumed"):
            warnings.append(f"{o.id} role as {o.type} is assumed")
    if any(d["leafMm"] for d in doors):
        notes.append(f"Clear width is the door leaf less {rules['leafToClearDeductionMm']} mm "
                     "for the stop and the open leaf, per leaf")

    matched = {sw.hinge for o in shell.openings for sw in o.swings}
    for sw in shell.door_swings:
        if sw.hinge not in matched:
            notes.append(f"Door swing at ({sw.hinge[0]:.0f}, {sw.hinge[1]:.0f}), leaf "
                         f"{sw.radius_mm:.0f} mm, near the boundary is not one of this "
                         "space's openings")

    unknown = [d["id"] for d in doors if d["type"] not in OPENING_TYPES]
    record("opening types", not unknown,
           f"unknown type on {', '.join(unknown)}" if unknown
           else f"{len(doors)} openings typed as {', '.join(sorted(OPENING_TYPES))}")

    area_m2 = shell.boundary.area / 1e6
    by_area = math.ceil(round(area_m2 / profile["floorSpaceFactorM2"], 6))
    occupancy = rules["designOccupancy"] or max(by_area, employees or 0)
    needed = max(required_exits(occupancy, profile), rules["minEgress"] or 0)
    entrances = [d for d in doors if d["type"] in ENTRANCE_TYPES]
    egress = [d for d in doors if d["type"] in EGRESS_TYPES]
    record("entrances", len(entrances) >= rules["minEntrances"],
           f"{len(entrances)} found, {rules['minEntrances']} required: "
           f"{', '.join(d['id'] for d in entrances) or 'none'}")
    record("egress doors", len(egress) >= needed,
           f"{len(egress)} found, {needed} required for {occupancy} people "
           f"({area_m2:.1f} m² at {profile['floorSpaceFactorM2']} m² per person): "
           f"{', '.join(d['id'] for d in egress) or 'none'}")

    off = [d for d in doors if d["offBoundaryMm"] > rules["onBoundaryToleranceMm"]]
    record("on boundary", not off,
           ", ".join(f"{d['id']} jamb is {d['offBoundaryMm']} mm off" for d in off) if off
           else f"all jambs within {rules['onBoundaryToleranceMm']} mm of the demise boundary")

    labels = []
    if rules["labelLayer"]:
        for text, pos in _labels(base_doc, rules["labelLayer"], rules["exitLabelPattern"]):
            near = min(egress, default=None, key=lambda d, p=pos: math.dist(d["midpoint"], p))
            dist = math.dist(near["midpoint"], pos) if near else math.inf
            labels.append({"text": text, "at": [round(pos[0], 1), round(pos[1], 1)],
                           "door": near["id"] if near and dist <= rules["labelMatchMm"] else None,
                           "distanceMm": round(dist) if near else None})
        unmatched = [lb for lb in labels if lb["door"] is None]
        record("exit labels matched", not unmatched,
               f"{len(unmatched)} of {len(labels)} '{rules['exitLabelPattern']}' labels on "
               f"{rules['labelLayer']} have no egress door within {rules['labelMatchMm']} mm"
               if unmatched else
               f"all {len(labels)} '{rules['exitLabelPattern']}' labels on "
               f"{rules['labelLayer']} matched")
    else:
        warnings.append("No labelLayer set: exit labels in the base were not cross-checked")

    travel = None
    egress_openings = [o for o in shell.openings if o.type in EGRESS_TYPES]
    if egress_openings:
        passage = max(rules["minPassageMm"], profile.get("routeMinWidthMm") or 0)
        travel = travel_analysis(shell, egress_openings, profile, rules["gridMm"], passage)
        lim = travel["limits"]
        record("every point reaches an exit", travel["unreachableCells"] == 0,
               f"{travel['unreachableCells']} of {travel['cells']} grid points cut off"
               + (f" from a {passage:.0f} mm escape route" if profile.get("routeMinWidthMm")
                  else ""))
        record("travel distance", travel["worstTravelM"] <= lim["moreThanOneDirectionM"],
               f"worst {travel['worstTravelM']} m, limit {lim['moreThanOneDirectionM']} m")
        record("one-direction travel", travel["worstSingleDirectionM"] <= lim["oneDirectionM"],
               f"worst {travel['worstSingleDirectionM']} m before a second direction opens, "
               f"limit {lim['oneDirectionM']} m; {travel['singleDirectionShare']:.0%} of the "
               "floor has one direction only")
        if lim["divergencePerMetreDeg"]:
            record("divergence", travel["divergenceShortCells"] == 0,
                   f"{travel['divergenceShortCells']} points reach a second direction at less "
                   f"than {lim['divergenceDeg']} degrees plus {lim['divergencePerMetreDeg']} "
                   "per metre already travelled")
        if "directMoreThanOneM" in lim:
            record("direct distance", travel["worstDirectM"] <= lim["directMoreThanOneM"],
                   f"worst {travel['worstDirectM']} m, limit {lim['directMoreThanOneM']} m "
                   "(two thirds of the travel limit, as the layout is unknown)")
            record("one-direction direct distance",
                   travel["worstSingleDirectionDirectM"] <= lim["directOneDirectionM"],
                   f"worst {travel['worstSingleDirectionDirectM']} m, limit "
                   f"{lim['directOneDirectionM']} m (layout unknown)")
        notes.append(f"Travel is measured on the empty floor around columns on a "
                     f"{rules['gridMm']} mm grid, through passages at least {passage:.0f} mm "
                     "wide; "
                     "partitions and furniture will lengthen it. "
                     "Directions are judged by the straight bearing to each exit.")
    else:
        record("travel distance", False, "no egress doors to measure to")

    _check_widths(record, warnings, doors, egress, occupancy, needed, profile, rules, travel)

    notes.append("Exits are measured to the suite doors. Onward escape (galleries, stairs, "
                 "protected routes) belongs to the base building and is not checked here.")
    report = {"gate": "entry and egress",
              "passed": all(c["status"] == "pass" for c in checks),
              "profile": profile, "rules": rules,
              "occupancy": {"design": occupancy, "byArea": by_area, "employees": employees,
                            "areaM2": round(area_m2, 2)},
              "checks": checks, "warnings": warnings, "notes": notes,
              "doors": doors, "exitLabels": labels,
              "travel": {k: v for k, v in travel.items() if k != "_grid"} if travel else None,
              "disclaimer": "Concept design gate. Not a fire strategy or a building regulations "
                            "assessment; confirm with a fire engineer and building control."}
    return report, (travel["_grid"] if travel else None)


def write_marked_dxf(frozen_base: Path, shell: Shell, out_path: Path,
                     travel_grid: dict | None = None) -> None:
    """Copy of the frozen base with entry, egress and one-direction areas on added layers."""
    doc = ezdxf.readfile(frozen_base)
    for name, colour in ((MARK_LAYER, 1), (TRAVEL_LAYER, 8)):
        if name not in doc.layers:
            doc.layers.add(name, color=colour)
    msp = doc.modelspace()
    zones = {o.id: z for o, z in shell.exit_zones()}
    for o in shell.openings:
        msp.add_line(o.a, o.b, dxfattribs={"layer": MARK_LAYER, "lineweight": 50})
        zone = zones.get(o.id)
        for piece in getattr(zone, "geoms", [zone]) if zone is not None else []:
            if piece.geom_type == "Polygon" and not piece.is_empty:
                msp.add_lwpolyline(list(piece.exterior.coords), close=True,
                                   dxfattribs={"layer": MARK_LAYER})
        for sw in o.swings:
            msp.add_circle(sw.hinge, 60, dxfattribs={"layer": MARK_LAYER})
        nx, ny = shell.inward_normal(o.a, o.b)
        mid = ((o.a[0] + o.b[0]) / 2 + nx * 600, (o.a[1] + o.b[1]) / 2 + ny * 600)
        msp.add_text(f"{o.id} {o.type.upper()} {round(o.leaf_mm or o.width_mm)}",
                     dxfattribs={"layer": MARK_LAYER, "height": 250}).set_placement(
            mid, align=ezdxf.enums.TextEntityAlignment.MIDDLE_CENTER)
    if travel_grid is not None:
        for x, y, alt in zip(travel_grid["x"], travel_grid["y"], travel_grid["alternative"],
                             strict=True):
            if not alt:
                msp.add_point((float(x), float(y)), dxfattribs={"layer": TRAVEL_LAYER})
    out_path.parent.mkdir(parents=True, exist_ok=True)
    # Fixed metadata, so the same inputs give a byte-identical file for the release manifest.
    previous = ezdxf.options.write_fixed_meta_data_for_testing
    ezdxf.options.write_fixed_meta_data_for_testing = True
    try:
        doc.saveas(out_path)
    finally:
        ezdxf.options.write_fixed_meta_data_for_testing = previous
