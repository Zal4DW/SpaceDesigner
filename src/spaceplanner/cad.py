"""Option drawing, layer register and object register (method sections 5.2 and 5.3).

The option DXF is a controlled copy of the frozen base. The five existing
layers are locked, proposals go on named layers, and every proposal entity
carries its project ID as XDATA so it can be linked back to objects.json.
"""

from __future__ import annotations

import collections
import csv
from pathlib import Path

import ezdxf
from ezdxf.enums import TextEntityAlignment

from .base import fingerprints, sha256
from .option import Design, door_leaf, swing_arc_angles

APP_ID = "SPACEPLANNER"

PROPOSAL_LAYERS = {
    # name: (colour, lineweight, purpose)
    "A-ROOM": (3, 13, "Closed room and zone polygons"),
    "A-PARTITION": (7, 35, "Internal partitions, solid and glazed"),
    "A-GLAZING": (5, 25, "Glazed partitions"),
    "A-DOOR": (2, 18, "Doors, leaves and swings"),
    "I-FURNITURE": (6, 13, "Loose furniture"),
    "I-JOINERY": (30, 18, "Fitted furniture and joinery"),
    "A-CLEARANCE": (1, 9, "Exit clearance zones used by the checks"),
    "A-NOTES": (8, 13, "Room labels"),
}

IFC_CLASS = {"room": "IfcSpace", "partition": "IfcWall", "door": "IfcDoor",
             "opening": "IfcOpeningElement", "furniture": "IfcFurniture"}


def _xdata(entity, object_id: str, cls: str, option: str, revision: str) -> None:
    entity.set_xdata(APP_ID, [(1000, object_id), (1000, cls), (1000, option),
                              (1000, revision)])


def write_option_dxf(design: Design, frozen_base: Path, out: Path) -> Path:
    spec = design.spec
    option, revision = spec["option"], spec["revision"]
    doc = ezdxf.readfile(frozen_base)
    if APP_ID not in doc.appids:
        doc.appids.new(APP_ID)
    for layer in doc.layers:
        if layer.dxf.name not in PROPOSAL_LAYERS and layer.dxf.name not in {"0", "Defpoints"}:
            layer.lock()
    for name, (colour, weight, _) in PROPOSAL_LAYERS.items():
        if name not in doc.layers:
            doc.layers.new(name, dxfattribs={"color": colour, "lineweight": weight})
    msp = doc.modelspace()

    def tag(entity, object_id: str, cls: str) -> None:
        _xdata(entity, object_id, cls, option, revision)

    for room in design.rooms:
        poly = msp.add_lwpolyline(list(room.polygon.exterior.coords)[:-1], close=True,
                                  dxfattribs={"layer": "A-ROOM"})
        tag(poly, room.id, IFC_CLASS["room"])
        point = room.polygon.representative_point()
        text = msp.add_text(f"{room.name} {room.area_m2:.1f} m2", height=250,
                            dxfattribs={"layer": "A-NOTES"})
        text.set_placement((point.x, point.y), align=TextEntityAlignment.MIDDLE_CENTER)
        tag(text, room.id, "label")

    for partition in design.partitions:
        outline = partition.line.buffer(partition.thickness / 2, cap_style="flat")
        layer = "A-GLAZING" if partition.type == "glazed" else "A-PARTITION"
        poly = msp.add_lwpolyline(list(outline.exterior.coords)[:-1], close=True,
                                  dxfattribs={"layer": layer})
        tag(poly, partition.id, IFC_CLASS["partition"])

    for door in design.doors:
        hinge, leaf_end = door_leaf(door)
        leaf = msp.add_line(hinge, leaf_end, dxfattribs={"layer": "A-DOOR"})
        tag(leaf, door.id, IFC_CLASS["door"])
        start, end = swing_arc_angles(door)
        arc = msp.add_arc(hinge, door.width, start, end, dxfattribs={"layer": "A-DOOR"})
        tag(arc, door.id, IFC_CLASS["door"])
        opening = msp.add_line(door.a, door.b, dxfattribs={"layer": "A-DOOR", "color": 8})
        tag(opening, door.opening_id, IFC_CLASS["opening"])

    for item in design.furniture:
        poly = msp.add_lwpolyline(list(item.footprint.exterior.coords)[:-1], close=True,
                                  dxfattribs={"layer": item.layer})
        tag(poly, item.id, IFC_CLASS["furniture"])

    for opening, zone in design.shell.exit_zones():
        poly = msp.add_lwpolyline(list(zone.exterior.coords)[:-1], close=True,
                                  dxfattribs={"layer": "A-CLEARANCE"})
        tag(poly, opening.id + "-CLEAR", "clearance")

    out.parent.mkdir(parents=True, exist_ok=True)
    doc.saveas(out)
    return out


def object_register(design: Design, base_revision: str, base_hash: str) -> dict:
    spec = design.spec
    common = {"baseRevision": base_revision, "option": spec["option"],
              "revision": spec["revision"], "status": spec.get("status", "proposed")}
    objects = []
    for room in design.rooms:
        objects.append({**common, "id": room.id, "class": IFC_CLASS["room"], "layer": "A-ROOM",
                        "name": room.name, "function": room.function,
                        "schedule": room.schedule, "enclosure": room.enclosure,
                        "capacity": room.capacity, "areaM2": round(room.area_m2, 2),
                        "areaBasis": "zone boundary in the CAD base, not a measured NIA",
                        "polygonMm": [[round(x, 1), round(y, 1)]
                                      for x, y in list(room.polygon.exterior.coords)[:-1]],
                        "evidence": "Design proposal"})
    for p in design.partitions:
        objects.append({**common, "id": p.id, "class": IFC_CLASS["partition"],
                        "layer": "A-GLAZING" if p.type == "glazed" else "A-PARTITION",
                        "type": p.type, "thicknessMm": p.thickness, "heightMm":
                        design.shell.height_mm, "startMm": [round(v, 1) for v in p.a],
                        "endMm": [round(v, 1) for v in p.b], "boundsRooms": p.rooms,
                        "evidence": "Design assumption. Thickness to be confirmed."})
    for d in design.doors:
        objects.append({**common, "id": d.opening_id, "class": IFC_CLASS["opening"],
                        "layer": "A-DOOR", "hostWallId": d.host_wall_id,
                        "startMm": [round(v, 1) for v in d.a],
                        "endMm": [round(v, 1) for v in d.b]})
        objects.append({**common, "id": d.id, "class": IFC_CLASS["door"], "layer": "A-DOOR",
                        "openingId": d.opening_id, "hostWallId": d.host_wall_id,
                        "roomId": d.room_id, "widthMm": d.width, "swing": "into room",
                        "evidence": "Design assumption. Width to be confirmed."})
    for f in design.furniture:
        objects.append({**common, "id": f.id, "class": IFC_CLASS["furniture"],
                        "layer": f.layer, "type": f.type, "productId": f.code,
                        "kitId": f.kit_id, "roomId": f.room_id,
                        "centreMm": [round(v, 1) for v in f.centre],
                        "widthMm": f.width, "depthMm": f.depth, "heightMm": f.height,
                        "elevationMm": f.elevation, "angleDeg": round(f.angle, 3),
                        "evidence": "Generic size. Product to be selected."})
    return {"baseRevision": base_revision, "baseSha256": base_hash, "option": spec["option"],
            "revision": spec["revision"], "units": "mm", "objects": objects}


def write_layer_register(path: Path, existing_layers: list[str]) -> None:
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(["layer", "kind", "locked", "purpose"])
        for name in existing_layers:
            writer.writerow([name, "existing", "yes", "Frozen base revision"])
        for name, (_, _, purpose) in PROPOSAL_LAYERS.items():
            writer.writerow([name, "proposal", "no", purpose])


def verify_option_dxf(option_dxf: Path, frozen_base: Path, register: dict,
                      existing_layers: list[str]) -> list[dict]:
    """Section 5.2 step 5: hide proposals and compare with the frozen base."""
    base = ezdxf.readfile(frozen_base)
    doc = ezdxf.readfile(option_dxf)
    out = []
    audit = doc.audit()
    out.append({"check": "option DXF audit", "status": "pass" if not audit.errors else "fail",
                "detail": f"{len(audit.errors)} errors, {len(audit.fixes)} fixes"})
    same = fingerprints(base) == fingerprints(doc, set(existing_layers))
    extra = [] if same else [e for e in doc.modelspace() if e.dxf.layer in existing_layers]
    out.append({"check": "hiding proposals restores the base",
                "status": "pass" if same else "fail",
                "detail": "existing-layer entities match the frozen base exactly" if same else
                f"existing layers differ from the frozen base ({len(extra)} entities)"})
    header_same = all(base.header.get(k) == doc.header.get(k)
                      for k in ("$INSUNITS", "$INSBASE", "$MEASUREMENT"))
    out.append({"check": "units and origin unchanged", "status": "pass" if header_same else "fail",
                "detail": f"$INSUNITS={doc.header.get('$INSUNITS')}, "
                          f"$INSBASE={tuple(doc.header.get('$INSBASE'))}"})
    unlocked = [n for n in existing_layers if not doc.layers.get(n).is_locked()]
    out.append({"check": "existing layers locked", "status": "fail" if unlocked else "pass",
                "detail": ", ".join(unlocked) or ", ".join(existing_layers)})
    on_base = [e.dxf.layer for e in doc.modelspace()
               if e.dxf.layer in existing_layers and e.has_xdata(APP_ID)]
    out.append({"check": "no proposals on existing layers",
                "status": "fail" if on_base else "pass",
                "detail": f"{len(on_base)} tagged entities on existing layers"})
    tagged = collections.Counter()
    for e in doc.modelspace():
        if e.has_xdata(APP_ID):
            tagged[e.get_xdata(APP_ID)[0].value] += 1
    missing = [o["id"] for o in register["objects"] if tagged.get(o["id"], 0) == 0]
    out.append({"check": "object references resolve", "status": "fail" if missing else "pass",
                "detail": (f"{len(missing)} objects without geometry: " + ", ".join(missing[:8]))
                if missing else f"{len(register['objects'])} register objects found in the DXF "
                                "by XDATA ID after reopening"})
    ids = [o["id"] for o in register["objects"]]
    dupes = [i for i, n in collections.Counter(ids).items() if n > 1]
    out.append({"check": "object IDs unique", "status": "fail" if dupes else "pass",
                "detail": ", ".join(dupes) or f"{len(ids)} unique IDs"})
    out.append({"check": "option DXF hash", "status": "info", "detail": sha256(option_dxf)})
    return out
