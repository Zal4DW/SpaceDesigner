"""Furniture kits and a deterministic packer.

A kit is a group of items placed together, such as a desk bank with its four
chairs. Each kit has a body (the item footprints) and an envelope (the body
plus its own clearance). A new kit's envelope must avoid other kits' bodies,
and its body must avoid other kits' envelopes, so clearance zones may be
shared but nothing sits in another kit's clearance.

Sizes are generic until products are chosen. Product codes starting GEN- are
placeholders to be mapped to catalogue items later.
"""

from __future__ import annotations

import itertools
import math
from dataclasses import dataclass, field

from shapely.geometry import Point, Polygon
from shapely.ops import unary_union
from shapely.prepared import prep

from .geometry import Frame, oriented_rect


@dataclass
class Item:
    """One piece in a kit, positioned in kit coordinates.

    Convention for the viewer: a desk's user side and a chair's back are on the
    item's +v side; a sofa's back is on its -v side.
    """

    type: str
    code: str
    width: float
    depth: float
    height: float
    u: float = 0.0
    v: float = 0.0
    angle: float = 0.0  # degrees, relative to the kit
    elevation: float = 0.0
    layer: str = "I-FURNITURE"
    seat: bool = False
    desk: bool = False


@dataclass
class Kit:
    name: str
    items: list[Item]
    envelope: tuple[float, float, float, float]  # umin, vmin, umax, vmax in kit coordinates
    orientations: tuple[float, ...] = (0.0, 90.0)
    wall_backed: bool = False

    def body(self, centre: tuple[float, float], angle: float) -> Polygon:
        return unary_union([self.item_footprint(i, centre, angle) for i in self.items
                            if i.elevation < 1200])

    def envelope_polygon(self, centre: tuple[float, float], angle: float) -> Polygon:
        frame = Frame(centre, angle)
        umin, vmin, umax, vmax = self.envelope
        return Polygon([frame.to_world(umin, vmin), frame.to_world(umax, vmin),
                        frame.to_world(umax, vmax), frame.to_world(umin, vmax)])

    def item_footprint(self, item: Item, centre: tuple[float, float], angle: float) -> Polygon:
        frame = Frame(centre, angle)
        return oriented_rect(frame.to_world(item.u, item.v), item.width, item.depth,
                             angle + item.angle)


def _chair(u: float, v: float, facing_deg: float) -> Item:
    """A task chair. Its back is on the item's +v side, so the sitter faces -v."""
    return Item("chair", "GEN-CHAIR-TASK", 600, 600, 900, u, v, facing_deg, seat=True)


def desk_bank(desks: int = 4) -> Kit:
    cols = math.ceil(desks / 2)
    # The chair zone is shared between neighbouring banks, so 1150 mm gives
    # 1800 mm between desk edges where chairs sit back to back.
    width, depth, chair_zone = 1600.0, 800.0, 1150.0
    items: list[Item] = []
    for c in range(cols):
        u = (c - (cols - 1) / 2) * width
        for side in (-1, 1):
            if len(items) // 2 >= desks:
                break
            items.append(Item("desk", "GEN-DESK-1600x800", width, depth, 730, u,
                              side * depth / 2, 0 if side > 0 else 180, desk=True))
            items.append(_chair(u, side * (depth + 350), 0 if side > 0 else 180))
    half_u = cols * width / 2
    return Kit("deskBank", items, (-half_u, -depth - chair_zone, half_u, depth + chair_zone),
               orientations=(90.0, 0.0))


def meeting_table(seats: int) -> Kit:
    per_side = math.ceil((seats - 2) / 2)
    length = per_side * 750 + 300
    width = 1200.0 if seats <= 8 else 1300.0
    items = [Item("table", f"GEN-TABLE-{int(length)}x{int(width)}", length, width, 740)]
    for i in range(per_side):
        u = -length / 2 + 150 + 375 + i * 750
        items.append(_chair(u, width / 2 + 300, 0))
        items.append(_chair(u, -width / 2 - 300, 180))
    for side in (-1, 1):
        items.append(_chair(side * (length / 2 + 300), 0, -90 * side))
    return Kit("meetingTable", items, (-length / 2 - 800, -width / 2 - 1000,
                                       length / 2 + 800, width / 2 + 1000))


def credenza() -> Kit:
    return Kit("credenza", [Item("credenza", "GEN-CREDENZA-1800", 1800, 450, 750, 0, -300,
                                 layer="I-JOINERY"),
                            Item("screen", "GEN-SCREEN-75IN", 1700, 60, 980, 0, -490,
                                 elevation=1000, layer="I-JOINERY")],
               (-900, -525, 900, 225), wall_backed=True)


def reception_desk() -> Kit:
    return Kit("receptionDesk",
               [Item("reception-desk", "GEN-RECEPTION-2000", 2000, 800, 1050, 0, -150),
                _chair(0, -900, 180)],
               (-1000, -1250, 1000, 1450), wall_backed=True)


def sofa_set() -> Kit:
    items = [Item("sofa", "GEN-SOFA-3", 2000, 850, 780, 0, 1175, 180, seat=True),
             Item("sofa", "GEN-SOFA-3", 2000, 850, 780, 0, -1175, 0, seat=True),
             Item("coffee-table", "GEN-COFFEE-1200", 1200, 600, 400)]
    return Kit("sofaSet", items, (-1400, -2000, 1400, 2000))


def high_bench() -> Kit:
    items = [Item("high-table", "GEN-HIGHBENCH-2400", 2400, 900, 1050)]
    for i in range(3):
        u = -800 + i * 800
        items.append(Item("stool", "GEN-STOOL", 400, 400, 750, u, 750, seat=True))
        items.append(Item("stool", "GEN-STOOL", 400, 400, 750, u, -750, seat=True))
    return Kit("highBench", items, (-1600, -1250, 1600, 1250))


def whiteboard() -> Kit:
    return Kit("whiteboard", [Item("whiteboard", "GEN-WHITEBOARD-MOBILE", 1800, 600, 1900)],
               (-1000, -1200, 1000, 1200))


def lounge_chair() -> Kit:
    return Kit("loungeChair", [Item("lounge-chair", "GEN-LOUNGE-CHAIR", 800, 800, 750,
                                    seat=True),
                               Item("side-table", "GEN-SIDE-TABLE", 450, 450, 500, 650, 0)],
               (-700, -700, 1100, 700))


def quiet_desk() -> Kit:
    return Kit("quietDesk", [Item("desk", "GEN-DESK-1400x700", 1400, 700, 730, 0, -550,
                                  desk=True),
                             _chair(0, 150, 0)],
               (-750, -900, 750, 900), wall_backed=True)


def kitchen_run(length: float) -> Kit:
    items = [Item("counter", f"GEN-KITCHEN-RUN-{int(length)}", length, 650, 900, 0, -275,
                  layer="I-JOINERY"),
             Item("wall-cabinet", f"GEN-WALL-UNITS-{int(length)}", length, 350, 700, 0, -425,
                  elevation=1450, layer="I-JOINERY")]
    return Kit("kitchenRun", items, (-length / 2, -600, length / 2, 1800), wall_backed=True)


def island() -> Kit:
    return Kit("island", [Item("island", "GEN-ISLAND-2400", 2400, 1000, 900, layer="I-JOINERY")],
               (-2200, -1500, 2200, 1500))


def dining_table() -> Kit:
    items = [Item("table", "GEN-DINING-1800x900", 1800, 900, 740)]
    for i in range(3):
        u = -600 + i * 600
        items.append(_chair(u, 750, 0))
        items.append(_chair(u, -750, 180))
    return Kit("diningTable", items, (-1200, -1300, 1200, 1300))


def shelving() -> Kit:
    return Kit("shelving", [Item("shelving", "GEN-SHELVING-1000", 1000, 450, 2000, 0, -225,
                                 layer="I-JOINERY")],
               (-500, -450, 500, 450), wall_backed=True)


def comms_rack() -> Kit:
    return Kit("commsRack", [Item("comms-rack", "GEN-RACK-42U", 600, 1000, 2000, 0, -450)],
               (-300, -950, 300, 950), wall_backed=True)


def printer() -> Kit:
    return Kit("printer", [Item("printer", "GEN-MFD", 1200, 700, 1100, 0, -150)],
               (-600, -500, 600, 1500), wall_backed=True)


def make_kit(spec: dict) -> Kit:
    match spec["kit"]:
        case "deskBank":
            return desk_bank(spec.get("desks", 4))
        case "meetingTable":
            return meeting_table(spec["seats"])
        case "credenza":
            return credenza()
        case "receptionDesk":
            return reception_desk()
        case "sofaSet":
            return sofa_set()
        case "highBench":
            return high_bench()
        case "whiteboard":
            return whiteboard()
        case "loungeChair":
            return lounge_chair()
        case "quietDesk":
            return quiet_desk()
        case "kitchenRun":
            return kitchen_run(spec.get("lengthMm", 4800))
        case "island":
            return island()
        case "diningTable":
            return dining_table()
        case "shelving":
            return shelving()
        case "commsRack":
            return comms_rack()
        case "printer":
            return printer()
    raise ValueError(f"Unknown kit {spec['kit']!r}")


@dataclass
class Placement:
    kit: Kit
    centre: tuple[float, float]
    angle: float
    body: Polygon
    envelope: Polygon
    spec: dict


@dataclass
class Packer:
    """Places kits in one room against fixed obstacles and earlier placements."""

    room: Polygon
    frame: Frame
    obstacles: list[Polygon]
    step_mm: float = 100.0
    placed: list[Placement] = field(default_factory=list)

    def __post_init__(self) -> None:
        self._room = prep(self.room.buffer(1))
        self._obstacles = prep(unary_union(self.obstacles)) if self.obstacles else None

    def fits(self, kit: Kit, centre: tuple[float, float], angle: float
             ) -> tuple[Polygon, Polygon] | None:
        envelope = kit.envelope_polygon(centre, angle)
        if not self._room.contains(envelope):
            return None
        if self._obstacles and self._obstacles.intersects(envelope):
            return None
        body = kit.body(centre, angle)
        for other in self.placed:
            if envelope.intersection(other.body).area > 1 or \
                    body.intersection(other.envelope).area > 1:
                return None
        return body, envelope

    def _local_grid(self) -> list[tuple[float, float]]:
        locals_ = [self.frame.to_local(x, y) for x, y in self.room.exterior.coords]
        umin, umax = round(min(p[0] for p in locals_)), max(p[0] for p in locals_)
        vmin, vmax = round(min(p[1] for p in locals_)), max(p[1] for p in locals_)
        points = []
        v = vmin
        while v <= vmax:
            u = umin
            while u <= umax:
                points.append((round(u, 3), round(v, 3)))
                u += self.step_mm
            v += self.step_mm
        return points

    def candidates(self, kit: Kit, spec: dict):
        strategy = spec.get("strategy", "grid")
        if strategy == "wall":
            yield from self._wall_candidates(kit, spec)
            return
        grid = self._local_grid()
        if strategy == "centre":
            c = self.room.centroid
            cu, cv = self.frame.to_local(c.x, c.y)
            grid.sort(key=lambda p: (round(math.hypot(p[0] - cu, p[1] - cv)), p[1], p[0]))
        elif strategy == "rows":
            margin = spec.get("marginMm", 0)
            grid = [p for p in grid if p[1] >= margin + self._half_depth(kit)]
            grid.sort(key=lambda p: (p[1], p[0]))
        else:
            grid.sort(key=lambda p: (p[1], p[0]))
        if strategy == "centre":
            # Nearest the centre wins, in whichever orientation fits.
            for u, v in grid:
                for rel in kit.orientations:
                    yield self.frame.to_world(u, v), self.frame.angle_deg + rel
        else:
            # Rows and grids keep the preferred orientation wherever it fits.
            for rel in kit.orientations:
                for u, v in grid:
                    yield self.frame.to_world(u, v), self.frame.angle_deg + rel

    @staticmethod
    def _half_depth(kit: Kit) -> float:
        return (kit.envelope[3] - kit.envelope[1]) / 2 if kit.orientations[0] == 0 else \
            (kit.envelope[2] - kit.envelope[0]) / 2

    def _wall_candidates(self, kit: Kit, spec: dict):
        """Back of the kit against the named room side, centred first then sliding."""
        side = {"N": (0, 1), "E": (1, 0), "S": (0, -1), "W": (-1, 0)}.get(spec.get("wall", ""))
        # Sides are in the room's frame, so "N" on a room set at an angle means its
        # own far side. For a `rect` room the frame is the plan axes.
        target = None
        if side:
            (ux0, uy0), (vx0, vy0) = self.frame.u, self.frame.v
            target = (side[0] * ux0 + side[1] * vx0, side[0] * uy0 + side[1] * vy0)
        ring = list(self.room.exterior.coords)
        edges = []
        for a, b in itertools.pairwise(ring):
            length = math.dist(a, b)
            if length < 1:
                continue
            ux, uy = (b[0] - a[0]) / length, (b[1] - a[1]) / length
            nx, ny = -uy, ux  # left normal
            mid = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
            if not self.room.contains(Point(mid[0] + nx * 10, mid[1] + ny * 10)):
                nx, ny = -nx, -ny
            outward = (-nx, -ny)
            score = (outward[0] * target[0] + outward[1] * target[1]) if target else 0
            edges.append((-score, -length, a, (ux, uy), (nx, ny), length))
        edges.sort(key=lambda e: (e[0], e[1]))
        back = -kit.envelope[1]
        for _, _, a, (ux, uy), (nx, ny), length in edges:
            angle = math.degrees(math.atan2(ny, nx)) - 90
            steps = int(length // self.step_mm)
            if spec.get("count", 1) > 1:
                order = list(range(steps + 1))  # pack repeated kits from the corner
            else:
                order = sorted(range(steps + 1), key=lambda i: abs(i * self.step_mm - length / 2))
            for i in order:
                t = i * self.step_mm
                centre = (a[0] + ux * t + nx * back, a[1] + uy * t + ny * back)
                yield centre, angle

    def place(self, kit: Kit, spec: dict) -> Placement | None:
        for centre, angle in self.candidates(kit, spec):
            result = self.fits(kit, centre, angle)
            if result:
                placement = Placement(kit, centre, angle % 360, result[0], result[1], spec)
                self.placed.append(placement)
                return placement
        return None
