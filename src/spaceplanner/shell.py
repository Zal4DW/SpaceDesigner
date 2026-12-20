"""Derive the empty shell from the frozen base drawing (method section 6).

The method 1.2 viewer used coordinates an AI selected from the PDF, in parallel with
the DXF. Here the boundary and columns are read from the checked base, and
the interpretation file only classifies them, so the shell cannot drift from
the base geometry.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field

from ezdxf.document import Drawing
from shapely.geometry import LineString, MultiPoint, MultiPolygon, Point, Polygon

from .base import boundary_polygon


@dataclass
class Column:
    id: str
    centre: tuple[float, float]
    shape: str
    display_radius_mm: float
    outline: Polygon
    evidence: str

    def footprint(self, extra_mm: float = 0.0) -> Polygon:
        """Plan footprint from the base drawing, optionally grown by a clearance."""
        return self.outline.buffer(extra_mm, quad_segs=4) if extra_mm else self.outline


@dataclass
class DoorSwing:
    """A door leaf and its swing arc found in the base drawing."""
    hinge: tuple[float, float]
    radius_mm: float
    ends: tuple[tuple[float, float], tuple[float, float]]
    sweep_deg: float
    layer: str


@dataclass
class Opening:
    id: str
    type: str
    name: str
    a: tuple[float, float]
    b: tuple[float, float]
    evidence: str
    swings: list[DoorSwing] = field(default_factory=list)
    repositioned: bool = False

    @property
    def width_mm(self) -> float:
        """Opening width along the boundary."""
        return math.dist(self.a, self.b)

    @property
    def swing(self) -> DoorSwing | None:
        return self.swings[0] if self.swings else None

    @property
    def leaf_mm(self) -> float | None:
        """Total leaf width measured from the door swings in the base, if found."""
        return sum(sw.radius_mm for sw in self.swings) if self.swings else None


@dataclass
class Shell:
    boundary: Polygon
    height_mm: float
    edges: list[dict]
    columns: list[Column]
    openings: list[Opening]
    exit_clearance_mm: float
    assumptions: list[str] = field(default_factory=list)
    door_swings: list[DoorSwing] = field(default_factory=list)
    levels: dict = field(default_factory=dict)

    def inward_normal(self, a: tuple[float, float], b: tuple[float, float]) -> tuple[float, float]:
        """Unit normal of segment a-b that points into the floor."""
        dx, dy = b[0] - a[0], b[1] - a[1]
        length = math.hypot(dx, dy)
        nx, ny = -dy / length, dx / length
        mid = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
        probe = Point(mid[0] + nx * 50, mid[1] + ny * 50)
        return (nx, ny) if self.boundary.contains(probe) else (-nx, -ny)

    def exit_zones(self) -> list[tuple[Opening, Polygon | MultiPolygon]]:
        """Rectangles in front of each opening that must stay clear."""
        zones = []
        for opening in self.openings:
            nx, ny = self.inward_normal(opening.a, opening.b)
            depth = self.exit_clearance_mm
            dx, dy = opening.b[0] - opening.a[0], opening.b[1] - opening.a[1]
            length = math.hypot(dx, dy)
            ux, uy = dx / length, dy / length
            a = (opening.a[0] - ux * 300, opening.a[1] - uy * 300)
            b = (opening.b[0] + ux * 300, opening.b[1] + uy * 300)
            zone = Polygon([a, b, (b[0] + nx * depth, b[1] + ny * depth),
                            (a[0] + nx * depth, a[1] + ny * depth)])
            zones.append((opening, zone.intersection(self.boundary)))
        return zones


def _near_run(segment: LineString, run: LineString, tolerance: float) -> bool:
    return run.distance(Point(segment.coords[0])) <= tolerance and \
        run.distance(Point(segment.coords[-1])) <= tolerance


def _column_outline(doc: Drawing, layer: str, centre: tuple[float, float],
                    search_mm: float = 900.0) -> Polygon | None:
    """Convex hull of the S-COLUMNS geometry around a centre, or None if absent.

    Round columns are true circles in the base. Octagonal columns are line
    work, including their casing, so the hull is a conservative footprint.
    """
    points: list[tuple[float, float]] = []
    for entity in doc.modelspace().query(f'*[layer=="{layer}"]'):
        match entity.dxftype():
            case "CIRCLE":
                c = entity.dxf.center
                if math.dist((c.x, c.y), centre) < 50:
                    return Point(c.x, c.y).buffer(float(entity.dxf.radius), quad_segs=8)
            case "LINE":
                ends = [(entity.dxf.start.x, entity.dxf.start.y), (entity.dxf.end.x, entity.dxf.end.y)]
                if all(math.dist(p, centre) <= search_mm for p in ends):
                    points.extend(ends)
    if len(points) < 3:
        return None
    return MultiPoint(points).convex_hull


def _fit_circle(points: list[tuple[float, float]]) -> tuple[float, float, float]:
    """Least squares circle through points: centre x, centre y, radius."""
    n = len(points)
    sx = sum(p[0] for p in points) / n
    sy = sum(p[1] for p in points) / n
    u = [(p[0] - sx, p[1] - sy) for p in points]
    suu = sum(a * a for a, _ in u)
    svv = sum(b * b for _, b in u)
    suv = sum(a * b for a, b in u)
    suuu = sum(a**3 for a, _ in u)
    svvv = sum(b**3 for _, b in u)
    suvv = sum(a * b * b for a, b in u)
    svuu = sum(b * a * a for a, b in u)
    det = suu * svv - suv * suv
    if abs(det) < 1e-9:
        return sx, sy, math.inf
    uc = (0.5 * (suuu + suvv) * svv - 0.5 * (svvv + svuu) * suv) / det
    vc = (0.5 * (svvv + svuu) * suu - 0.5 * (suuu + suvv) * suv) / det
    return uc + sx, vc + sy, math.sqrt(uc * uc + vc * vc + (suu + svv) / n)


def detect_door_swings(doc: Drawing, boundary: Polygon, *, near_mm: float = 400.0,
                       leaf_range_mm: tuple[float, float] = (600.0, 1400.0)) -> list[DoorSwing]:
    """Door swing arcs (ARC entities or arc-shaped splines) hinged near the boundary.

    Arcs drawn in pieces about one hinge are joined. A swing of 80 to 100
    degrees with a leaf in the given range is taken as a door.
    """
    pieces: list[tuple[tuple[float, float], float, list[tuple[float, float]], float, str]] = []
    for e in doc.modelspace().query("ARC SPLINE"):
        if e.dxftype() == "ARC":
            c = e.dxf.center
            r = float(e.dxf.radius)
            pts = [(p.x, p.y) for p in e.flattening(r / 50)]
            cx, cy = c.x, c.y
        else:
            pts = [(p.x, p.y) for p in e.flattening(5)]
            if len(pts) < 4:
                continue
            cx, cy, r = _fit_circle(pts)
            if not math.isfinite(r) or max(abs(math.dist((cx, cy), p) - r) for p in pts) > 15:
                continue
        if not leaf_range_mm[0] <= r <= leaf_range_mm[1]:
            continue
        if boundary.exterior.distance(Point(cx, cy)) > near_mm:
            continue
        chord = math.dist(pts[0], pts[-1])
        sweep = math.degrees(2 * math.asin(min(1.0, chord / (2 * r))))
        pieces.append(((cx, cy), r, [pts[0], pts[-1]], sweep, e.dxf.layer))

    swings: list[DoorSwing] = []
    used = [False] * len(pieces)
    for i, (hinge, r, ends, sweep, layer) in enumerate(pieces):
        if used[i]:
            continue
        used[i] = True
        all_ends, total = list(ends), sweep
        for j in range(i + 1, len(pieces)):
            h2, r2, e2, s2, _ = pieces[j]
            if not used[j] and math.dist(hinge, h2) < 30 and abs(r - r2) < 30:
                used[j] = True
                all_ends += e2
                total += s2
        # The swing's ends are the two end points furthest apart.
        a, b = max(((p, q) for p in all_ends for q in all_ends), key=lambda pq: math.dist(*pq))
        if 80 <= total <= 100:
            swings.append(DoorSwing((round(hinge[0], 1), round(hinge[1], 1)), round(r, 1),
                                    (a, b), round(total, 1), layer))
    return swings


def _snap_opening(boundary: Polygon, label: tuple[float, float], width: float) -> tuple:
    """Place a door of the given width on the boundary edge nearest a label."""
    ring = boundary.exterior
    distance = ring.project(Point(label))
    a = ring.interpolate(distance - width / 2)
    b = ring.interpolate(distance + width / 2)
    return (a.x, a.y), (b.x, b.y)


def derive_shell(doc: Drawing, interpretation: dict, *, boundary_layer: str,
                 column_layer: str) -> Shell:
    boundary = boundary_polygon(doc, boundary_layer)
    tolerance = interpretation.get("edgeToleranceMm", 150)
    runs = [(r, LineString(r["points"])) for r in interpretation.get("edgeRuns", [])]
    ring = list(boundary.exterior.coords)
    edges = []
    for i in range(len(ring) - 1):
        segment = LineString([ring[i], ring[i + 1]])
        kind, name = interpretation.get("defaultEdgeType", "wall"), None
        for run, line in runs:
            if _near_run(segment, line, tolerance):
                kind, name = run["type"], run.get("name")
                break
        edges.append({"index": i, "a": ring[i], "b": ring[i + 1], "type": kind, "run": name,
                      "lengthMm": round(segment.length, 1)})

    column_specs = list(interpretation.get("columns", []))
    if interpretation.get("detectColumns") and not column_specs:
        # Without a reviewed column list, treat each circle on the column layer
        # as a round column. Octagonal or boxed columns need listing explicitly.
        for n, circle in enumerate(doc.modelspace().query(f'CIRCLE[layer=="{column_layer}"]'),
                                   start=1):
            column_specs.append({"id": f"COL-{n:02d}", "centre": [circle.dxf.center.x,
                                                                   circle.dxf.center.y],
                                 "shape": "round", "displayRadiusMm": circle.dxf.radius,
                                 "evidence": f"Circle on {column_layer}, detected"})
    columns = []
    for spec in column_specs:
        centre = tuple(spec["centre"])
        outline = _column_outline(doc, column_layer, centre)
        evidence = spec["evidence"]
        if outline is None:
            outline = Point(centre).buffer(spec["displayRadiusMm"], quad_segs=8)
            evidence += ". No S-COLUMNS geometry found: display radius used"
        column = Column(spec["id"], centre, spec["shape"], spec["displayRadiusMm"],
                        outline, evidence)
        if column.footprint().intersects(boundary):
            columns.append(column)

    swings = detect_door_swings(doc, boundary)
    match_mm = interpretation.get("doorMatchMm", 1500)
    pair_tolerance = interpretation.get("doorPairToleranceMm", 300)
    ring = boundary.exterior
    specs = interpretation.get("openings", [])
    # Openings given by points are matched first, then those placed from labels,
    # and each swing belongs to one opening only.
    order = sorted(range(len(specs)), key=lambda k: "points" not in specs[k])
    taken: set[tuple[float, float]] = set()
    by_index: dict[int, Opening] = {}
    for k in order:
        spec = specs[k]
        if "points" in spec:
            a, b = (tuple(p) for p in spec["points"])
        else:
            a, b = _snap_opening(boundary, tuple(spec["label"]), spec["widthMm"])
        opening = Opening(spec["id"], spec["type"], spec["name"], a, b, spec["evidence"])
        chord = LineString([a, b])
        free = [sw for sw in swings if sw.hinge not in taken]
        near = [sw for sw in free if chord.distance(Point(sw.hinge)) <= match_mm]
        if near:
            swing = min(near, key=lambda sw: chord.distance(Point(sw.hinge)))
            opening.swings = [swing]
            # A pair of leaves: a second swing hinged at the far side of the opening,
            # about the two leaf widths away.
            partners = [sw for sw in free if sw is not swing
                        and abs(math.dist(sw.hinge, swing.hinge)
                                - (sw.radius_mm + swing.radius_mm)) <= pair_tolerance
                        and chord.distance(Point(sw.hinge)) <= match_mm]
            if partners:
                opening.swings.append(min(partners, key=lambda sw: abs(
                    math.dist(sw.hinge, swing.hinge) - (sw.radius_mm + swing.radius_mm))))
            if "points" not in spec and len(opening.swings) == 1:
                # Place the door from the hinge to the closed end of the leaf,
                # the swing end that lies nearer the boundary.
                closed = min(swing.ends, key=lambda p: ring.distance(Point(p)))
                pa = ring.interpolate(ring.project(Point(swing.hinge)))
                pb = ring.interpolate(ring.project(Point(closed)))
                opening.a, opening.b = (pa.x, pa.y), (pb.x, pb.y)
                opening.repositioned = True
            elif "points" not in spec:
                # A pair placed from a label: the opening runs hinge to hinge.
                pa = ring.interpolate(ring.project(Point(opening.swings[0].hinge)))
                pb = ring.interpolate(ring.project(Point(opening.swings[1].hinge)))
                opening.a, opening.b = (pa.x, pa.y), (pb.x, pb.y)
                opening.repositioned = True
            taken.update(sw.hinge for sw in opening.swings)
        by_index[k] = opening
    openings = [by_index[k] for k in range(len(specs))]

    return Shell(boundary, interpretation.get("heightMm", 2700), edges, columns, openings,
                 interpretation.get("exitClearanceMm", 1500),
                 list(interpretation.get("assumptions", [])), swings)
