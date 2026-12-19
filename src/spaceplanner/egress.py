"""Entry and egress gate (a design gate before any flow or fire planning).

Every shell must say where people come in and how they get out. The gate
checks the openings in the interpretation against the frozen base: enough
entrances and egress doors, each wide enough and on the demise boundary, and
every exit label in the base drawing matched by an egress door. A failed gate
stops the build, as a failed base check does.

The base drawing stays frozen. The openings are marked on a separate DXF, a
copy of the base with one added layer, so the marks can be reviewed in CAD.
"""

from __future__ import annotations

import math
import re
from pathlib import Path

import ezdxf
from shapely.geometry import Point

from .shell import Shell

ENTRANCE_TYPES = {"entrance", "entrance-and-exit"}
EGRESS_TYPES = {"fire-exit", "entrance-and-exit"}
OPENING_TYPES = ENTRANCE_TYPES | EGRESS_TYPES
MARK_LAYER = "A-ENTRY-EGRESS"

DEFAULTS = {
    "minEntrances": 1,
    "minEgress": 2,
    "minClearWidthMm": 750,
    "onBoundaryToleranceMm": 150,
    "labelLayer": None,
    "exitLabelPattern": "FIRE EXIT",
    "labelMatchMm": 2500,
}


def _labels(doc, layer: str, pattern: str) -> list[tuple[str, tuple[float, float]]]:
    found = []
    regex = re.compile(pattern, re.IGNORECASE)
    for e in doc.modelspace().query(f'TEXT MTEXT[layer=="{layer}"]'):
        text = e.dxf.text if e.dxftype() == "TEXT" else e.plain_text()
        if regex.search(text):
            found.append((text.strip(), (e.dxf.insert.x, e.dxf.insert.y)))
    return found


def check_entry_egress(shell: Shell, interpretation: dict, base_doc) -> dict:
    """Run the gate. Returns a report with `passed`, `checks` and `warnings`."""
    rules = {**DEFAULTS, **interpretation.get("egress", {})}
    specs = {s["id"]: s for s in interpretation.get("openings", [])}
    ring = shell.boundary.exterior
    checks: list[dict] = []
    warnings: list[str] = []

    def record(name: str, ok: bool, detail: str) -> None:
        checks.append({"check": name, "status": "pass" if ok else "fail", "detail": detail})

    doors = []
    for o in shell.openings:
        spec = specs.get(o.id, {})
        mid = ((o.a[0] + o.b[0]) / 2, (o.a[1] + o.b[1]) / 2)
        # Both jambs must sit on the boundary. The middle may not: a demise
        # line sometimes follows the door leaves into a recess.
        off = max(ring.distance(Point(o.a)), ring.distance(Point(o.b)))
        recess = ring.distance(Point(mid))
        doors.append({"id": o.id, "type": o.type, "name": o.name,
                      "widthMm": round(o.width_mm), "offBoundaryMm": round(off),
                      "recessMm": round(recess),
                      "midpoint": [round(mid[0], 1), round(mid[1], 1)],
                      "widthAssumed": bool(spec.get("widthAssumed")),
                      "positionAssumed": bool(spec.get("positionAssumed")),
                      "roleAssumed": bool(spec.get("roleAssumed"))})
        if recess > rules["onBoundaryToleranceMm"]:
            warnings.append(f"{o.id} spans a recess {round(recess)} mm deep in the demise "
                            "line (often the door leaves drawn into the boundary)")
        if spec.get("widthAssumed"):
            warnings.append(f"{o.id} width {round(o.width_mm)} mm is assumed")
        if spec.get("positionAssumed"):
            warnings.append(f"{o.id} position is assumed")
        if spec.get("roleAssumed"):
            warnings.append(f"{o.id} role as {o.type} is assumed")

    unknown = [d["id"] for d in doors if d["type"] not in OPENING_TYPES]
    record("opening types", not unknown,
           f"unknown type on {', '.join(unknown)}" if unknown
           else f"{len(doors)} openings typed as {', '.join(sorted(OPENING_TYPES))}")

    entrances = [d for d in doors if d["type"] in ENTRANCE_TYPES]
    egress = [d for d in doors if d["type"] in EGRESS_TYPES]
    record("entrances", len(entrances) >= rules["minEntrances"],
           f"{len(entrances)} found, {rules['minEntrances']} required: "
           f"{', '.join(d['id'] for d in entrances) or 'none'}")
    record("egress doors", len(egress) >= rules["minEgress"],
           f"{len(egress)} found, {rules['minEgress']} required: "
           f"{', '.join(d['id'] for d in egress) or 'none'}")

    narrow = [d for d in doors if d["widthMm"] < rules["minClearWidthMm"]]
    record("clear width", not narrow,
           ", ".join(f"{d['id']} is {d['widthMm']} mm" for d in narrow)
           + f" (minimum {rules['minClearWidthMm']} mm)" if narrow
           else f"all at least {rules['minClearWidthMm']} mm")

    off = [d for d in doors if d["offBoundaryMm"] > rules["onBoundaryToleranceMm"]]
    record("on boundary", not off,
           ", ".join(f"{d['id']} jamb is {d['offBoundaryMm']} mm off" for d in off) if off
           else f"all jambs within {rules['onBoundaryToleranceMm']} mm of the demise boundary")

    labels = []
    if rules["labelLayer"]:
        for text, pos in _labels(base_doc, rules["labelLayer"], rules["exitLabelPattern"]):
            near = min(egress, default=None,
                       key=lambda d, p=pos: math.dist(d["midpoint"], p))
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

    return {"gate": "entry and egress", "passed": all(c["status"] == "pass" for c in checks),
            "rules": rules, "checks": checks, "warnings": warnings,
            "doors": doors, "exitLabels": labels,
            "note": "Concept design gate. Not a fire strategy, travel distance or "
                    "building regulations assessment."}


def write_marked_dxf(frozen_base: Path, shell: Shell, out_path: Path) -> None:
    """Copy of the frozen base with entry and egress marked on one added layer."""
    doc = ezdxf.readfile(frozen_base)
    if MARK_LAYER not in doc.layers:
        doc.layers.add(MARK_LAYER, color=1)
    msp = doc.modelspace()
    zones = {o.id: z for o, z in shell.exit_zones()}
    for o in shell.openings:
        attribs = {"layer": MARK_LAYER, "lineweight": 50}
        msp.add_line(o.a, o.b, dxfattribs=attribs)
        zone = zones.get(o.id)
        if zone is not None and not zone.is_empty and zone.geom_type == "Polygon":
            msp.add_lwpolyline(list(zone.exterior.coords), close=True,
                               dxfattribs={"layer": MARK_LAYER})
        nx, ny = shell.inward_normal(o.a, o.b)
        mid = ((o.a[0] + o.b[0]) / 2 + nx * 600, (o.a[1] + o.b[1]) / 2 + ny * 600)
        msp.add_text(f"{o.id} {o.type.upper()} {round(o.width_mm)}",
                     dxfattribs={"layer": MARK_LAYER, "height": 250}).set_placement(
            mid, align=ezdxf.enums.TextEntityAlignment.MIDDLE_CENTER)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    doc.saveas(out_path)
