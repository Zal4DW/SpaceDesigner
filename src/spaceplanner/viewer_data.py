"""Shell data for the mobile viewer, in viewer metres (method section 8)."""

from __future__ import annotations

from .coords import Transform
from .shell import Shell


def _xz(t: Transform, p: tuple[float, float]) -> list[float]:
    x, z = t.to_3d(*p)
    return [round(x, 4), round(z, 4)]


def _levels_m(levels: dict) -> dict:
    """Storey heights in metres for the viewer (keys ending Mm become M)."""
    out = {}
    for k, v in levels.items():
        if "Mm" in k:
            k = k.replace("Mm", "M")
            v = [round(x / 1000, 3) for x in v] if isinstance(v, list) else round(v / 1000, 3)
        out[k] = v
    return out


def shell_json(shell: Shell, t: Transform, *, base_revision: str, base_hash: str) -> dict:
    return {
        "baseRevision": base_revision,
        "baseSha256": base_hash,
        "units": "m",
        "heightM": shell.height_mm / 1000,
        "levels": _levels_m(shell.levels),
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
        "derivedFrom": "frozen base DXF: boundary and column layers named in project.json",
    }
