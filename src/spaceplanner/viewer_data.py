"""Shell and option data for the mobile viewer, in viewer metres (method section 8)."""

from __future__ import annotations

import math

from .coords import Transform
from .option import Design
from .shell import Shell


def _xz(t: Transform, p: tuple[float, float]) -> list[float]:
    x, z = t.to_3d(*p)
    return [round(x, 4), round(z, 4)]


def shell_json(shell: Shell, t: Transform, *, base_revision: str, base_hash: str) -> dict:
    return {
        "baseRevision": base_revision,
        "baseSha256": base_hash,
        "units": "m",
        "heightM": shell.height_mm / 1000,
        "boundary": [_xz(t, p) for p in list(shell.boundary.exterior.coords)[:-1]],
        "edges": [{"type": e["type"], "run": e["run"], "a": _xz(t, e["a"]), "b": _xz(t, e["b"])}
                  for e in shell.edges],
        "columns": [{"id": c.id, "shape": c.shape, "centre": _xz(t, c.centre),
                     "radiusM": c.display_radius_mm / 1000,
                     "outline": [_xz(t, p) for p in list(c.outline.exterior.coords)[:-1]],
                     "evidence": c.evidence} for c in shell.columns],
        "openings": [{"id": o.id, "type": o.type, "name": o.name, "a": _xz(t, o.a),
                      "b": _xz(t, o.b), "evidence": o.evidence} for o in shell.openings],
        "assumptions": shell.assumptions,
        "derivedFrom": "frozen base DXF: A-DEMISE-REF boundary and S-COLUMNS geometry",
    }


def design_json(design: Design, t: Transform, *, base_revision: str, base_hash: str,
                checks_summary: dict) -> dict:
    spec = design.spec
    gaps: dict[str, list] = {}
    for d in design.doors:
        if d.host_wall_id:
            gaps.setdefault(d.host_wall_id, []).append([_xz(t, d.a), _xz(t, d.b)])
    views = []
    listed = spec.get("views", [])
    if listed == "auto":
        from .views import propose_views

        listed = propose_views(design)
    for v in listed:
        at, look = _xz(t, v["at"]), _xz(t, v["look"])
        views.append({"id": v["id"], "name": v["name"], "detail": v["detail"],
                      "at": at, "look": look, "pitch": v.get("pitch", 0)})
    return {
        "option": spec["option"], "revision": spec["revision"], "title": spec["title"],
        "status": spec.get("status"), "issueStatus": spec.get("issueStatus"),
        "baseRevision": base_revision, "baseSha256": base_hash, "units": "m",
        "rooms": [{"id": r.id, "name": r.name, "function": r.function,
                   "enclosure": r.enclosure, "areaM2": round(r.area_m2, 1),
                   "polygon": [_xz(t, p) for p in list(r.polygon.exterior.coords)[:-1]],
                   "label": _xz(t, (r.polygon.representative_point().x,
                                    r.polygon.representative_point().y))}
                  for r in design.rooms],
        "partitions": [{"id": p.id, "type": p.type, "a": _xz(t, p.a), "b": _xz(t, p.b),
                        "thicknessM": p.thickness / 1000, "doorGaps": gaps.get(p.id, [])}
                       for p in design.partitions],
        "doors": [{"id": d.id, "roomId": d.room_id, "a": _xz(t, d.a), "b": _xz(t, d.b),
                   "hinge": _xz(t, d.hinge),
                   "openAngle": round(-math.atan2(-d.inward[1], d.inward[0]), 5),
                   "widthM": d.width / 1000} for d in design.doors],
        "furniture": [{"id": f.id, "type": f.type, "centre": _xz(t, f.centre),
                       "w": f.width / 1000, "d": f.depth / 1000, "h": f.height / 1000,
                       "y": f.elevation / 1000,
                       "rotation": round(Transform.rotation_y(f.angle), 5)}
                      for f in design.furniture],
        "views": views,
        "checks": checks_summary,
        "assumptions": spec.get("assumptions", []),
    }
