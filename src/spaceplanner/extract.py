"""Recover a base DXF from a vector floor plan in a PDF (method section 5).

The method 1.2 Appendix A script reproduced the path selection for the
Tanfield sheet only. This module does the same job for any vector plan,
driven by an `extraction` block in project.json, so the choices stay
reviewable data rather than code:

    "extraction": {
      "pdf": "source/brochure.pdf", "pdfSha256": "...", "pageIndex": 4,
      "cropPt": [x0, y0, x1, y1],
      "demise": {"fill": [0.0, 0.81, 1.0], "near": [627, 135]},
      "calibration": [{"label": "5th Floor West", "fill": [...], "near": [x, y],
                       "areaM2": 505.97}, ...],
      "linework": {"stroke": [0, 0, 0], "keepInsideDemiseMm": 450},
      "columns": {"sideMm": [380, 560]},
      "output": "source/base.dxf",
      "report": "source/extraction.json"
    }

Scale comes from published areas. Each calibration demise gives its own
millimetres per point, and the spread between them is reported, so a single
coloured area never sets the scale on its own. A matching area cannot prove
local dimensions: record independent checks (a standard desk, a column grid)
in the project's design basis.

CAD coordinates: millimetres, origin at the lower left of the crop, +Y page up.
"""

from __future__ import annotations

import collections
import hashlib
import itertools
import json
import math
from pathlib import Path

import ezdxf
from shapely.geometry import LineString, Point, Polygon
from shapely.ops import unary_union
from shapely.prepared import prep

LAYERS = {
    "primary": "A-EXIST-PRIMARY",
    "columns": "S-COLUMNS",
    "boundary": "A-DEMISE-REF",
}


class ExtractionError(RuntimeError):
    """The PDF did not yield the geometry the extraction block asks for."""


def _colour_match(colour, target, tolerance: float = 0.03) -> bool:
    return bool(colour) and len(colour) == len(target) and all(
        abs(a - b) <= tolerance for a, b in zip(colour, target))


def _bezier(p0, p1, p2, p3, steps: int = 12) -> list[tuple[float, float]]:
    pts = []
    for k in range(1, steps + 1):
        t = k / steps
        mt = 1 - t
        x = mt**3 * p0.x + 3 * mt**2 * t * p1.x + 3 * mt * t**2 * p2.x + t**3 * p3.x
        y = mt**3 * p0.y + 3 * mt**2 * t * p1.y + 3 * mt * t**2 * p2.y + t**3 * p3.y
        pts.append((x, y))
    return pts


def path_polygon(drawing: dict) -> Polygon:
    """Flatten one PDF path (lines, curves, rectangles) to a polygon in points."""
    pts: list[tuple[float, float]] = []

    def add(p: tuple[float, float]) -> None:
        if not pts or math.dist(pts[-1], p) > 1e-3:
            pts.append(p)

    for item in drawing["items"]:
        kind = item[0]
        if kind == "l":
            add((item[1].x, item[1].y))
            add((item[2].x, item[2].y))
        elif kind == "c":
            add((item[1].x, item[1].y))
            for p in _bezier(*item[1:5]):
                add(p)
        elif kind == "re":
            r = item[1]
            for p in [(r.x0, r.y0), (r.x1, r.y0), (r.x1, r.y1), (r.x0, r.y1)]:
                add(p)
        elif kind == "qu":
            q = item[1]
            for p in [q.ul, q.ur, q.lr, q.ll]:
                add((p.x, p.y))
    if len(pts) > 1 and math.dist(pts[0], pts[-1]) < 1e-3:
        pts.pop()
    return Polygon(pts)


def find_fill(drawings: list[dict], fill: list[float], near: list[float]) -> Polygon:
    """The filled path of the given colour whose outline lies closest to `near`."""
    candidates = [d for d in drawings if d["type"] in ("f", "fs") and
                  _colour_match(d.get("fill"), fill) and len(d["items"]) >= 3]
    if not candidates:
        raise ExtractionError(f"No filled path with colour {fill}")
    target = Point(near)
    best = min(candidates, key=lambda d: path_polygon(d).exterior.distance(target))
    polygon = path_polygon(best)
    if not polygon.is_valid:
        polygon = polygon.buffer(0)
    return polygon


def _curves(drawings: list[dict], stroke: list[float]) -> list[tuple]:
    """Stroked cubic Bezier curves of one colour, as four control points, in points."""
    out = []
    for d in drawings:
        if d["type"] not in ("s", "fs") or not _colour_match(d.get("color"), stroke):
            continue
        out += [tuple((q.x, q.y) for q in item[1:5]) for item in d["items"] if item[0] == "c"]
    return out


def _segments(drawings: list[dict], stroke: list[float], curves: bool = True) -> list[tuple]:
    """Stroked line segments of one colour, in points. Curves are flattened
    unless `curves` is false, when the caller writes them as splines."""
    out = []
    for d in drawings:
        if d["type"] not in ("s", "fs") or not _colour_match(d.get("color"), stroke):
            continue
        for item in d["items"]:
            if item[0] == "l":
                out.append(((item[1].x, item[1].y), (item[2].x, item[2].y)))
            elif item[0] == "c" and curves:
                prev = (item[1].x, item[1].y)
                for p in _bezier(*item[1:5], steps=6):
                    out.append((prev, p))
                    prev = p
            elif item[0] == "re":
                r = item[1]
                c = [(r.x0, r.y0), (r.x1, r.y0), (r.x1, r.y1), (r.x0, r.y1)]
                out += list(zip(c, c[1:] + c[:1]))
            elif item[0] == "qu":
                q = item[1]
                c = [(p.x, p.y) for p in (q.ul, q.ur, q.lr, q.ll)]
                out += list(zip(c, c[1:] + c[:1]))
    return out


def square_candidates(segments: list[tuple], scale: float, side_mm: tuple[float, float],
                      zone: Polygon) -> list[dict]:
    """Closed four-sided loops of column size, in points, deduplicated.

    Brochure plans draw columns, chairs and desk legs alike as small squares,
    so this lists candidates only. Which ones are structure is a judgement
    recorded in interpretation.json.
    """
    lo, hi = side_mm[0] / scale, side_mm[1] / scale
    key = lambda p: (round(p[0], 1), round(p[1], 1))
    adj: dict = collections.defaultdict(set)
    for a, b in segments:
        if lo * 0.7 <= math.dist(a, b) <= hi * 1.1 and zone.contains(Point(a)):
            adj[key(a)].add(key(b))
            adj[key(b)].add(key(a))
    found, out = set(), []
    for a, near in list(adj.items()):
        for b, c in itertools.combinations(near, 2):
            for d in adj[b] & adj[c]:
                quad = frozenset([a, b, c, d])
                if d == a or quad in found:
                    continue
                found.add(quad)
                poly = Polygon([a, b, d, c])
                if not poly.is_valid or poly.is_empty:
                    continue
                rect = poly.minimum_rotated_rectangle
                xs = list(rect.exterior.coords)
                s1, s2 = math.dist(xs[0], xs[1]), math.dist(xs[1], xs[2])
                if min(s1, s2) < lo or max(s1, s2) > hi or max(s1, s2) / min(s1, s2) > 1.25:
                    continue
                if poly.area < 0.8 * rect.area:
                    continue
                c0 = poly.centroid
                if any(math.dist((c0.x, c0.y), o["centrePt"]) < 600 / scale for o in out):
                    continue
                out.append({"centrePt": (c0.x, c0.y), "sideMm": round(math.sqrt(poly.area) * scale),
                            "corners": [a, b, d, c]})
    return out


def extract(project_dir: Path, cfg: dict) -> dict:
    """Write the base DXF and an extraction report. Returns the report."""
    import pymupdf  # optional dependency, only needed for this stage

    pdf_path = project_dir / cfg["pdf"]
    digest = hashlib.sha256(pdf_path.read_bytes()).hexdigest()
    if cfg.get("pdfSha256") and digest != cfg["pdfSha256"]:
        raise ExtractionError(f"PDF hash {digest} does not match the recorded {cfg['pdfSha256']}")
    doc = pymupdf.open(pdf_path)
    page = doc[cfg["pageIndex"]]
    drawings = page.get_drawings()

    calibration = []
    for c in cfg["calibration"]:
        poly = find_fill(drawings, c["fill"], c["near"])
        mm_per_pt = math.sqrt(c["areaM2"] * 1e6 / poly.area)
        calibration.append({"label": c["label"], "areaM2": c["areaM2"],
                            "areaPt2": round(poly.area, 2), "mmPerPt": round(mm_per_pt, 3)})
    scales = [c["mmPerPt"] for c in calibration]
    scale = sum(scales) / len(scales)
    for c in calibration:
        c["linearResidualPct"] = round((c["mmPerPt"] / scale - 1) * 100, 2)
        c["areaAtCommonScaleM2"] = round(c["areaPt2"] * scale**2 / 1e6, 2)

    x0, y0, x1, y1 = cfg["cropPt"]
    crop = Polygon([(x0, y0), (x1, y0), (x1, y1), (x0, y1)])

    def cad(p: tuple[float, float]) -> tuple[float, float]:
        return (round((p[0] - x0) * scale, 1), round((y1 - p[1]) * scale, 1))

    demise = find_fill(drawings, cfg["demise"]["fill"], cfg["demise"]["near"])
    boundary = [cad(p) for p in demise.exterior.coords[:-1]]

    lw = cfg.get("linework", {})
    stroke = lw.get("stroke", [0, 0, 0])
    keep_mm = lw.get("keepInsideDemiseMm", 450)
    # Furniture deep inside any coloured demise on the sheet (the target and the
    # calibration neighbours) is tenant fit-out, not base building.
    others = [find_fill(drawings, c["fill"], c["near"]) for c in cfg["calibration"]]
    inner = unary_union([p.buffer(-keep_mm / scale) for p in [demise, *others]])
    segments = _segments(drawings, stroke)
    # Curves (door swings above all) stay curves, so the drawing keeps their
    # radius and the egress gate can measure door leaves from them.
    as_splines = lw.get("curvesAsSplines", True)
    lines = _segments(drawings, stroke, curves=not as_splines)
    inner_p, crop_p = prep(inner), prep(crop)
    kept, seen, excluded_inside = [], set(), 0
    for a, b in lines:
        if math.dist(a, b) * scale < 0.1:
            continue
        if not (crop_p.contains(Point(a)) and crop_p.contains(Point(b))):
            continue
        if inner_p.contains(LineString([a, b])):
            excluded_inside += 1
            continue
        k = tuple(sorted([cad(a), cad(b)]))
        if k in seen:
            continue
        seen.add(k)
        kept.append(k)

    splines, seen_c = [], set()
    for ctrl in (_curves(drawings, stroke) if as_splines else []):
        if not all(crop_p.contains(Point(q)) for q in (ctrl[0], ctrl[3])):
            continue
        if inner_p.contains(LineString(ctrl)):
            excluded_inside += 1
            continue
        k = tuple(cad(q) for q in ctrl)
        if k in seen_c or k[::-1] in seen_c or math.dist(k[0], k[3]) < 1:
            continue
        seen_c.add(k)
        splines.append(k)

    col_cfg = cfg.get("columns", {})
    candidates = square_candidates(segments, scale, tuple(col_cfg.get("sideMm", [380, 560])),
                                   demise.buffer(600 / scale))
    candidates.sort(key=lambda c: (round(c["centrePt"][1]), c["centrePt"][0]))

    dxf = ezdxf.new("R2018", setup=True)
    dxf.header["$INSUNITS"] = 4
    dxf.header["$INSBASE"] = (0, 0, 0)
    for name in LAYERS.values():
        dxf.layers.new(name)
    msp = dxf.modelspace()
    for a, b in kept:
        msp.add_line(a, b, dxfattribs={"layer": LAYERS["primary"]})
    for ctrl in splines:
        # Four control points with a clamped cubic knot vector is exactly the PDF's Bezier.
        msp.add_open_spline(ctrl, degree=3, dxfattribs={"layer": LAYERS["primary"]})
    columns = []
    for n, c in enumerate(candidates, start=1):
        corners = [cad(p) for p in c["corners"]]
        for a, b in zip(corners, corners[1:] + corners[:1]):
            msp.add_line(a, b, dxfattribs={"layer": LAYERS["columns"]})
        centre = cad(c["centrePt"])
        columns.append({"candidate": f"SQ-{n:02d}", "centre": list(centre),
                        "centrePt": [round(v, 2) for v in c["centrePt"]], "sideMm": c["sideMm"]})
    msp.add_lwpolyline(boundary, close=True, dxfattribs={"layer": LAYERS["boundary"]})
    out = project_dir / cfg["output"]
    out.parent.mkdir(parents=True, exist_ok=True)
    dxf.saveas(out)

    poly_mm = Polygon(boundary)
    report = {
        "source": cfg["pdf"], "pdfSha256": digest, "pageIndex": cfg["pageIndex"],
        "pageSizePt": [round(page.rect.width, 3), round(page.rect.height, 3)],
        "drawingRecords": len(drawings), "cropPt": cfg["cropPt"],
        "scale": {"mmPerPt": round(scale, 3),
                  "nominal": f"1:{round(scale / (25.4 / 72))}",
                  "basis": "mean of the calibration demises' published areas",
                  "calibration": calibration},
        "boundary": {"vertices": len(boundary), "areaM2": round(poly_mm.area / 1e6, 2),
                     "extentMm": [round(poly_mm.bounds[2] - poly_mm.bounds[0]),
                                  round(poly_mm.bounds[3] - poly_mm.bounds[1])]},
        "linework": {"keptLines": len(kept), "keptSplines": len(splines), "excludedInsideDemise": excluded_inside,
                     "excludedNote": f"Strokes more than {keep_mm} mm inside a coloured demise are "
                                     "tenant furniture and partitions; excluded as the brief "
                                     "assumes the client fits out a stripped shell"},
        "columnCandidates": columns,
        "output": cfg["output"],
        "outputSha256": hashlib.sha256(out.read_bytes()).hexdigest(),
    }
    if cfg.get("report"):
        (project_dir / cfg["report"]).write_text(json.dumps(report, indent=1) + "\n", "utf-8")
    return report
