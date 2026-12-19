"""Build a fit-out option from its spec on the frozen base (method sections 5.2 and 10).

The spec holds the judgement: which zones go where, and which kits each
needs. This module turns it into objects with stable IDs: rooms, partitions,
doors and furniture, all in base CAD millimetres.
"""

from __future__ import annotations

import itertools
import math
from dataclasses import dataclass, field

from shapely.geometry import LineString, MultiLineString, Point, Polygon, box
from shapely.ops import linemerge, unary_union

from .furniture import Packer, Placement, make_kit
from .geometry import Frame, band, principal_frame
from .shell import Shell

SIDES = {"N": (0, 1), "E": (1, 0), "S": (0, -1), "W": (-1, 0)}


@dataclass
class Room:
    id: str
    ref: str
    name: str
    function: str
    schedule: str
    enclosure: str
    partition: str | None
    capacity: int | None
    polygon: Polygon
    frame: Frame
    spec: dict

    @property
    def area_m2(self) -> float:
        return self.polygon.area / 1e6


@dataclass
class Partition:
    id: str
    a: tuple[float, float]
    b: tuple[float, float]
    type: str
    thickness: float
    rooms: list[str]

    @property
    def line(self) -> LineString:
        return LineString([self.a, self.b])


@dataclass
class Door:
    id: str
    opening_id: str
    room_id: str
    host_wall_id: str | None
    a: tuple[float, float]
    b: tuple[float, float]
    width: float
    swing: Polygon
    hinge: tuple[float, float]
    inward: tuple[float, float]


@dataclass
class FurnitureItem:
    id: str
    room_id: str
    kit_id: str
    type: str
    code: str
    layer: str
    centre: tuple[float, float]
    width: float
    depth: float
    height: float
    elevation: float
    angle: float
    footprint: Polygon
    seat: bool
    desk: bool


@dataclass
class Design:
    spec: dict
    shell: Shell
    rooms: list[Room] = field(default_factory=list)
    partitions: list[Partition] = field(default_factory=list)
    doors: list[Door] = field(default_factory=list)
    furniture: list[FurnitureItem] = field(default_factory=list)
    kits: list[tuple[str, str, Placement]] = field(default_factory=list)
    unplaced: list[dict] = field(default_factory=list)

    @property
    def prefix(self) -> str:
        return self.spec["idPrefix"]


def _room_geometry(spec: dict, shell: Shell) -> tuple[Polygon, Frame]:
    if "rect" in spec:
        x0, y0, x1, y1 = spec["rect"]
        return box(x0, y0, x1, y1), Frame((x0, y0), 0.0)
    if "polygon" in spec:
        polygon = Polygon(spec["polygon"])
        return polygon, principal_frame(polygon)
    if "band" in spec:
        run_name = spec["band"]["run"]
        edges = [e for e in shell.edges if e["run"] == run_name]
        if not edges:
            raise ValueError(f"No boundary edges classified as {run_name!r}")
        a, b = edges[0]["a"], edges[-1]["b"]
        polygon, frame = band(a, b, shell.inward_normal(a, b),
                              tuple(spec["band"]["along"]), tuple(spec["band"]["across"]))
        return polygon, frame
    raise ValueError(f"Room {spec.get('ref')} needs rect, polygon or band geometry")


def _partitions(rooms: list[Room], shell: Shell, prefix: str, thickness: float,
                snap: float) -> list[Partition]:
    """Partition runs are enclosed room edges that do not sit on the existing wall."""
    existing = shell.boundary.exterior.buffer(snap)
    pieces: list[tuple[LineString, Room]] = []
    for room in rooms:
        if room.enclosure != "enclosed":
            continue
        ring = list(room.polygon.exterior.coords)
        for a, b in itertools.pairwise(ring):
            remainder = LineString([a, b]).difference(existing)
            for part in getattr(remainder, "geoms", [remainder]):
                if not part.is_empty and part.length > 50:
                    pieces.append((part, room))
    # Merge shared edges between neighbouring rooms into one partition.
    merged = linemerge(unary_union([p for p, _ in pieces]))
    lines = list(merged.geoms) if isinstance(merged, MultiLineString) else [merged]
    straight = []
    for line in lines:
        coords = list(line.coords)
        for a, b in itertools.pairwise(coords):
            straight.append((a, b))
    straight.sort(key=lambda s: (round(min(s[0][0], s[1][0])), round(min(s[0][1], s[1][1]))))
    ring = shell.boundary.exterior

    def to_wall(p: tuple[float, float]) -> tuple[float, float]:
        # Run partition ends onto the existing wall they stop short of.
        point = Point(p)
        if ring.distance(point) <= snap + 1:
            q = ring.interpolate(ring.project(point))
            return (q.x, q.y)
        return p

    result = []
    for n, (a, b) in enumerate(straight, start=1):
        middle = LineString([a, b]).interpolate(0.5, normalized=True)
        hosts = sorted({r.id for p, r in pieces if p.distance(middle) < 1})
        kinds = {r.partition for p, r in pieces if r.id in hosts}
        kind = "glazed" if "glazed" in kinds else "solid"
        result.append(Partition(f"{prefix}-W{n:03d}", to_wall(a), to_wall(b), kind, thickness,
                                hosts))
    return result


def _door(room: Room, spec: dict, width: float, partitions: list[Partition],
          prefix: str, number: int) -> Door:
    # Sides are read in the room's own frame, so a room drawn at an angle (a band
    # along a facade, or a polygon) gets its door on its own edge. For a `rect`
    # room the frame is the plan axes and N, E, S and W are plan directions.
    side = SIDES[spec["side"]]
    frame = room.frame
    local = [frame.to_local(x, y) for x, y in room.polygon.exterior.coords]
    minx, maxx = min(p[0] for p in local), max(p[0] for p in local)
    miny, maxy = min(p[1] for p in local), max(p[1] for p in local)
    at = spec.get("at", 0.5)
    if side[0]:
        x = maxx if side[0] > 0 else minx
        centre_l = (x, miny + (maxy - miny) * at)
        a_l, b_l = (x, centre_l[1] - width / 2), (x, centre_l[1] + width / 2)
    else:
        y = maxy if side[1] > 0 else miny
        centre_l = (minx + (maxx - minx) * at, y)
        a_l, b_l = (centre_l[0] - width / 2, y), (centre_l[0] + width / 2, y)
    centre, a, b = frame.to_world(*centre_l), frame.to_world(*a_l), frame.to_world(*b_l)
    ux, uy = frame.u
    vx, vy = frame.v
    inward = (-(side[0] * ux + side[1] * vx), -(side[0] * uy + side[1] * vy))
    swing = Polygon([a, b, (b[0] + inward[0] * width, b[1] + inward[1] * width),
                     (a[0] + inward[0] * width, a[1] + inward[1] * width)])
    host = next((p.id for p in partitions if p.line.distance(Point(centre)) < 1), None)
    return Door(f"{prefix}-D{number:03d}", f"{prefix}-O{number:03d}", room.id, host,
                a, b, width, swing, a, inward)


def build_option(spec: dict, shell: Shell) -> Design:
    design = Design(spec, shell)
    defaults = spec.get("defaults", {})
    prefix = spec["idPrefix"]
    for n, room_spec in enumerate(spec["rooms"], start=1):
        drawn, frame = _room_geometry(room_spec, shell)
        # Rooms drawn to the existing wall line are clipped to the demise so a
        # room edge on the wall is recognised as existing construction.
        polygon = drawn.intersection(shell.boundary)
        if polygon.geom_type != "Polygon":
            polygon = max(getattr(polygon, "geoms", [polygon]), key=lambda g: g.area)
        room_spec = {**room_spec, "_clippedM2": (drawn.area - polygon.area) / 1e6}
        design.rooms.append(Room(
            f"{prefix}-R{n:03d}", room_spec["ref"], room_spec["name"], room_spec["function"],
            room_spec["schedule"], room_spec.get("enclosure", "open"),
            room_spec.get("partition"), room_spec.get("capacity"), polygon, frame, room_spec))

    design.partitions = _partitions(design.rooms, shell, prefix,
                                    defaults.get("partitionThicknessMm", 100),
                                    defaults.get("wallSnapMm", 300))
    door_width = defaults.get("doorWidthMm", 1000)
    for room in design.rooms:
        if room.enclosure == "enclosed" and "door" in room.spec:
            design.doors.append(_door(room, room.spec["door"], door_width, design.partitions,
                                      prefix, len(design.doors) + 1))

    exits = unary_union([zone for _, zone in shell.exit_zones()])
    columns = [c.footprint() for c in shell.columns]
    swings = [d.swing for d in design.doors]
    kit_number = item_number = 0
    for room in design.rooms:
        obstacles = [g for g in columns + swings + [exits] if g.intersects(room.polygon)]
        packer = Packer(room.polygon, room.frame, obstacles)
        for kit_spec in room.spec.get("kits", []):
            for _ in range(kit_spec.get("count", 1)):
                kit = make_kit(kit_spec)
                placement = packer.place(kit, kit_spec)
                if placement is None:
                    design.unplaced.append({"room": room.id, "kit": kit_spec["kit"]})
                    continue
                kit_number += 1
                kit_id = f"{prefix}-K{kit_number:03d}"
                design.kits.append((kit_id, room.id, placement))
                for item in kit.items:
                    item_number += 1
                    footprint = kit.item_footprint(item, placement.centre, placement.angle)
                    c = footprint.centroid
                    design.furniture.append(FurnitureItem(
                        f"{prefix}-F{item_number:03d}", room.id, kit_id, item.type, item.code,
                        item.layer, (c.x, c.y), item.width, item.depth, item.height,
                        item.elevation, (placement.angle + item.angle) % 360, footprint,
                        item.seat, item.desk))
    return design


def door_leaf(door: Door) -> tuple[tuple[float, float], tuple[float, float]]:
    """Leaf drawn open at 90 degrees from the hinge, into the room."""
    hx, hy = door.hinge
    return door.hinge, (hx + door.inward[0] * door.width, hy + door.inward[1] * door.width)


def swing_arc_angles(door: Door) -> tuple[float, float]:
    """Start and end angles (degrees) of the swing arc centred on the hinge."""
    to_strike = math.degrees(math.atan2(door.b[1] - door.a[1], door.b[0] - door.a[0]))
    to_open = math.degrees(math.atan2(door.inward[1], door.inward[0]))
    start, end = sorted([to_strike, to_open])
    if end - start > 180:
        start, end = end, start + 360
    return start, end
