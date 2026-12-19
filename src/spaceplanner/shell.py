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
from shapely.geometry import LineString, MultiPoint, Point, Polygon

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
class Opening:
    id: str
    type: str
    name: str
    a: tuple[float, float]
    b: tuple[float, float]
    evidence: str

    @property
    def width_mm(self) -> float:
        return math.dist(self.a, self.b)


@dataclass
class Shell:
    boundary: Polygon
    height_mm: float
    edges: list[dict]
    columns: list[Column]
    openings: list[Opening]
    exit_clearance_mm: float
    assumptions: list[str] = field(default_factory=list)

    def inward_normal(self, a: tuple[float, float], b: tuple[float, float]) -> tuple[float, float]:
        """Unit normal of segment a-b that points into the floor."""
        dx, dy = b[0] - a[0], b[1] - a[1]
        length = math.hypot(dx, dy)
        nx, ny = -dy / length, dx / length
        mid = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
        probe = Point(mid[0] + nx * 50, mid[1] + ny * 50)
        return (nx, ny) if self.boundary.contains(probe) else (-nx, -ny)

    def exit_zones(self) -> list[tuple[Opening, Polygon]]:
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

    openings = []
    for spec in interpretation.get("openings", []):
        if "points" in spec:
            a, b = (tuple(p) for p in spec["points"])
        else:
            a, b = _snap_opening(boundary, tuple(spec["label"]), spec["widthMm"])
        openings.append(Opening(spec["id"], spec["type"], spec["name"], a, b, spec["evidence"]))

    return Shell(boundary, interpretation.get("heightMm", 2700), edges, columns, openings,
                 interpretation.get("exitClearanceMm", 1500),
                 list(interpretation.get("assumptions", [])))
