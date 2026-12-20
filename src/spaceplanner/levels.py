"""Storey heights: slab to slab, and the zones that make it up.

The viewer models the clear height (finished floor to underside of ceiling).
Flow, services and fire planning also need the slab to slab height, so every
project states it, with where it came from:

* ``brochure``: a figure printed in the marketing material;
* ``estimated``: measured from an exterior photograph (state the method and
  take the worst, that is lowest, reading);
* ``typical``: no evidence, so a typical UK office figure is assumed.

The zones must add up: slab + raised floor + clear height + ceiling zone =
slab to slab. A negative or very thin ceiling zone means the figures disagree
and the build stops.
"""

from __future__ import annotations

# Typical UK office figures, used only when a project gives none.
TYPICAL = {
    "slabToSlabMm": 3800,
    "slabMm": 300,
    "raisedFloorMm": 150,
    "doorHeadMm": 2100,
}
# A suspended ceiling with recessed lights needs at least this much depth.
MIN_CEILING_ZONE_MM = 150
SOURCES = {"brochure", "estimated", "typical"}


class LevelsError(ValueError):
    pass


def derive_levels(interpretation: dict) -> dict:
    spec = dict(interpretation.get("levels", {}))
    clear = float(interpretation.get("heightMm", 2700))
    out: dict = {"clearHeightMm": clear}
    for key, typical in TYPICAL.items():
        value = spec.get(key)
        out[key] = float(value if value is not None else typical)
    source = spec.get("slabToSlabSource", "typical" if "slabToSlabMm" not in spec else None)
    if source not in SOURCES:
        raise LevelsError(f"levels.slabToSlabSource must be one of {sorted(SOURCES)}")
    out["slabToSlabSource"] = source
    out["evidence"] = spec.get("evidence", "Typical UK office storey assumed; no evidence given"
                               if source == "typical" else "")
    if "range" in spec:
        out["slabToSlabRangeMm"] = [float(x) for x in spec["range"]]
    zone = out["slabToSlabMm"] - out["slabMm"] - out["raisedFloorMm"] - clear
    out["ceilingZoneMm"] = zone
    if zone < MIN_CEILING_ZONE_MM:
        raise LevelsError(
            f"slab to slab {out['slabToSlabMm']:.0f} mm leaves a ceiling zone of {zone:.0f} mm "
            f"after slab {out['slabMm']:.0f}, raised floor {out['raisedFloorMm']:.0f} and clear "
            f"height {clear:.0f} mm (need at least {MIN_CEILING_ZONE_MM} mm)")
    if out["doorHeadMm"] >= clear:
        raise LevelsError(f"door head {out['doorHeadMm']:.0f} mm is not below the clear height")
    return out
