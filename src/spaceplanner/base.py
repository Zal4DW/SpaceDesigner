"""Freeze and check the base drawing (method sections 5.1 and 5.2).

The base DXF is the geometric reference for every option. Freezing makes a
read-only, hashed copy of the accepted revision. A frozen revision is never
overwritten: a different source must be issued as a new revision.
"""

from __future__ import annotations

import collections
import hashlib
import shutil
import stat
from dataclasses import dataclass
from pathlib import Path

import ezdxf
from ezdxf.document import Drawing
from shapely.geometry import LineString, Polygon

from .coords import m2_to_sqft

DXF_UNITS_MM = 4


class BaseDrawingError(RuntimeError):
    """The base drawing failed a check that must hold before design work."""


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


@dataclass(frozen=True)
class FrozenBase:
    path: Path
    revision: str
    sha256: str


def freeze(source: Path, target_dir: Path, *, frozen_name: str, revision: str,
           expected_sha256: str | None = None) -> FrozenBase:
    """Copy the accepted source into a read-only frozen revision.

    Refuses to proceed if the source hash differs from the recorded one, or if
    a frozen file of that name already exists with different content.
    """
    source_hash = sha256(source)
    if expected_sha256 and source_hash != expected_sha256:
        raise BaseDrawingError(
            f"Source hash {source_hash} does not match the recorded {expected_sha256}. "
            "Check the drawing and issue a new revision rather than reusing this one.")
    target_dir.mkdir(parents=True, exist_ok=True)
    target = target_dir / frozen_name
    if target.exists():
        if sha256(target) != source_hash:
            raise BaseDrawingError(
                f"{target.name} already exists with different content. "
                "Frozen revisions are never overwritten.")
    else:
        shutil.copy2(source, target)
    target.chmod(stat.S_IRUSR | stat.S_IRGRP | stat.S_IROTH)
    return FrozenBase(target, revision, source_hash)


def boundary_polygon(doc: Drawing, layer: str) -> Polygon:
    """The single closed demise boundary, in millimetres."""
    polylines = [e for e in doc.modelspace().query("LWPOLYLINE") if e.dxf.layer == layer]
    if len(polylines) != 1 or not polylines[0].closed:
        raise BaseDrawingError(f"Expected one closed boundary on {layer}, found {len(polylines)}")
    points = [(float(x), float(y)) for x, y in polylines[0].get_points("xy")]
    return Polygon(points)


def entity_fingerprint(entity) -> tuple:
    """A geometry signature that survives a save and reopen.

    Used to prove that hiding proposal layers restores the base unchanged.
    Handles are excluded because they are not persistent identifiers.
    """
    kind = entity.dxftype()
    layer = entity.dxf.layer

    def r(v) -> tuple:
        return tuple(round(float(c), 2) for c in v)

    match kind:
        case "LINE":
            ends = sorted([r(entity.dxf.start), r(entity.dxf.end)])
            return (kind, layer, *ends)
        case "CIRCLE":
            return (kind, layer, r(entity.dxf.center), round(entity.dxf.radius, 2))
        case "SPLINE":
            return (kind, layer, tuple(r(p) for p in entity.control_points))
        case "LWPOLYLINE":
            return (kind, layer, entity.closed, tuple(r(p) for p in entity.get_points("xy")))
        case "TEXT":
            return (kind, layer, entity.dxf.text, r(entity.dxf.align_point))
        case _:
            return (kind, layer, entity.dxf.handle)


def fingerprints(doc: Drawing, layers: set[str] | None = None) -> collections.Counter:
    return collections.Counter(
        entity_fingerprint(e) for e in doc.modelspace()
        if layers is None or e.dxf.layer in layers)


def check_base(path: Path, *, boundary_layer: str, expected_layers: list[str],
               expected_area_m2: float | None = None, area_tolerance_m2: float = 0.5) -> dict:
    """Section 5.1 acceptance checks that can be automated.

    A clean audit establishes file integrity only. Calibration against the
    source plan and the issue status remain human decisions recorded in the
    project record.
    """
    doc = ezdxf.readfile(path)
    auditor = doc.audit()
    msp = doc.modelspace()
    results: list[dict] = []

    def record(name: str, ok: bool, detail: str, severity: str = "fail") -> None:
        results.append({"check": name, "status": "pass" if ok else severity, "detail": detail})

    record("audit", not auditor.errors and not auditor.fixes,
           f"{len(auditor.errors)} errors, {len(auditor.fixes)} fixes")
    units = doc.header.get("$INSUNITS", 0)
    record("units", units == DXF_UNITS_MM, f"$INSUNITS={units} (4 is millimetres)")
    record("insertion point", tuple(doc.header.get("$INSBASE", (0, 0, 0))) == (0, 0, 0),
           f"$INSBASE={tuple(doc.header.get('$INSBASE', (0, 0, 0)))}")

    populated = collections.Counter(e.dxf.layer for e in msp)
    missing = [name for name in expected_layers if populated.get(name, 0) == 0]
    record("existing layers populated", not missing,
           "missing: " + ", ".join(missing) if missing else ", ".join(expected_layers))

    boundary = boundary_polygon(doc, boundary_layer)
    ring = list(boundary.exterior.coords)
    edges = [LineString([ring[i], ring[i + 1]]) for i in range(len(ring) - 1)]
    crossings = 0
    for i, a in enumerate(edges):
        for j in range(i + 2, len(edges)):
            if i == 0 and j == len(edges) - 1:
                continue
            if a.intersects(edges[j]):
                crossings += 1
    record("boundary closed and simple", boundary.is_valid and crossings == 0,
           f"{len(ring) - 1} vertices, {crossings} non-adjacent crossings")
    area_m2 = boundary.area / 1e6
    if expected_area_m2 is not None:
        record("boundary area", abs(area_m2 - expected_area_m2) <= area_tolerance_m2,
               f"{area_m2:.2f} m2 against recorded {expected_area_m2} m2 "
               f"(tolerance {area_tolerance_m2} m2)")
    xdata = sum(1 for e in msp if e.xdata or e.has_extension_dict)
    minx, miny, maxx, maxy = boundary.bounds
    return {
        "file": path.name,
        "sha256": sha256(path),
        "checks": results,
        "passed": all(r["status"] == "pass" for r in results),
        "entities": dict(collections.Counter(e.dxftype() for e in msp)),
        "layers": dict(populated),
        "boundary": {"vertices": len(ring) - 1, "areaM2": round(area_m2, 2),
                     "areaSqFt": round(m2_to_sqft(area_m2)),
                     "extentMm": [round(maxx - minx, 1), round(maxy - miny, 1)]},
        "entitiesWithXdata": xdata,
        "note": "A clean audit establishes file integrity only. Plan-to-DXF calibration is "
                "recorded in the project design basis.",
    }
