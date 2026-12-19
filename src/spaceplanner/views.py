"""Propose walkthrough viewpoints for an option (method section 6, step 5).

The method 1.2 viewpoints were chosen by an AI looking at the plan. This makes
the same kind of choice from the design itself, so a new site gets sensible
views without anyone placing them: arrival from the entrance, a look along
each main open zone, and a step inside each enclosed room. An option spec can
still list its own views; set `"views": "auto"` to use these.

Every point is checked against the shell, columns, partitions and furniture,
so the viewer can stand there at 1.65 m eye height.
"""

from __future__ import annotations

import math

from shapely.geometry import LineString, Point
from shapely.ops import unary_union

from .option import Design

OPEN_ORDER = ["work", "kitchen", "collaboration", "reception"]
ENCLOSED_ORDER = ["boardroom", "meeting", "quiet"]


def _blocked(design: Design):
    """Geometry the camera must keep clear of, mirroring the viewer's walk test."""
    shapes = [c.footprint(300) for c in design.shell.columns]
    shapes += [f.footprint.buffer(250) for f in design.furniture if f.elevation < 1200]
    shapes += [LineString([p.a, p.b]).buffer(250) for p in design.partitions]
    return unary_union(shapes)


def _free_near(design: Design, blocked, point: tuple[float, float], within=None,
               search_mm: float = 2000, step: float = 150) -> tuple[float, float] | None:
    """Nearest point to `point` that is inside the floor and clear of obstacles."""
    floor = design.shell.boundary.buffer(-350)
    region = floor if within is None else floor.intersection(within.buffer(-300))
    best, best_d = None, None
    n = int(search_mm // step)
    for i in range(-n, n + 1):
        for j in range(-n, n + 1):
            q = (point[0] + i * step, point[1] + j * step)
            d = math.hypot(i, j)
            if best_d is not None and d >= best_d:
                continue
            p = Point(q)
            if region.contains(p) and not blocked.contains(p):
                best, best_d = q, d
    return best


def _view(id_: str, name: str, detail: str, at, look) -> dict:
    return {"id": id_, "name": name, "detail": detail,
            "at": [round(at[0], 1), round(at[1], 1)], "look": [round(look[0], 1), round(look[1], 1)]}


def propose_views(design: Design, limit: int = 7) -> list[dict]:
    blocked = _blocked(design)
    shell = design.shell
    views: list[dict] = []
    entrance = next((o for o in shell.openings if o.type == "entrance"), None)
    open_rooms = sorted([r for r in design.rooms if r.enclosure == "open"
                         and r.function in OPEN_ORDER],
                        key=lambda r: (OPEN_ORDER.index(r.function), -r.polygon.area))
    centre = shell.boundary.representative_point()
    focus = open_rooms[0].polygon.representative_point() if open_rooms else centre

    if entrance:
        mid = ((entrance.a[0] + entrance.b[0]) / 2, (entrance.a[1] + entrance.b[1]) / 2)
        nx, ny = shell.inward_normal(entrance.a, entrance.b)
        for k in range(2, 13):
            probe = (mid[0] + nx * 500 * k, mid[1] + ny * 500 * k)
            p = Point(probe)
            if shell.boundary.contains(p) and shell.boundary.exterior.distance(p) >= 900 \
                    and not blocked.contains(p):
                views.append(_view("design-entry", "Arrival",
                                   f"From the {entrance.name.lower()} into the suite",
                                   probe, (focus.x, focus.y)))
                break

    start = Point(views[0]["at"]) if views else centre
    for room in open_rooms:
        frame = room.frame
        local = [frame.to_local(x, y) for x, y in room.polygon.exterior.coords]
        umin, umax = min(p[0] for p in local), max(p[0] for p in local)
        vmin, vmax = min(p[1] for p in local), max(p[1] for p in local)
        vm = (vmin + vmax) / 2
        ends = [frame.to_world(umin + 0.08 * (umax - umin), vm),
                frame.to_world(umax - 0.08 * (umax - umin), vm)]
        # Stand at the end nearer the arrival point and look along the zone.
        ends.sort(key=lambda p: start.distance(Point(p)))
        at = _free_near(design, blocked, ends[0], within=room.polygon)
        if at is None:
            continue
        label, detail = {
            "work": ("Along the desks", "Down the length of the desk banks"),
            "kitchen": ("Kitchen", "Kitchen and dining, end to end"),
            "collaboration": ("Collaboration", "Across the collaboration space"),
            "reception": ("Reception", "Reception, from the arrival side"),
        }[room.function]
        views.append(_view(f"design-{room.ref}", label, detail, at, ends[1]))

    enclosed = sorted([r for r in design.rooms if r.enclosure == "enclosed"
                       and r.function in ENCLOSED_ORDER],
                      key=lambda r: (ENCLOSED_ORDER.index(r.function), r.id))
    for room in enclosed:
        door = next((d for d in design.doors if d.room_id == room.id), None)
        if door is None:
            continue
        mid = ((door.a[0] + door.b[0]) / 2, (door.a[1] + door.b[1]) / 2)
        target = (mid[0] + door.inward[0] * 900, mid[1] + door.inward[1] * 900)
        at = _free_near(design, blocked, target, within=room.polygon)
        if at is None:
            continue
        look = room.polygon.centroid
        far = max(room.polygon.exterior.coords, key=lambda p: math.dist(p, at))
        look_at = ((look.x + far[0]) / 2, (look.y + far[1]) / 2)
        views.append(_view(f"design-{room.ref}", room.name, "Standing just inside the door",
                           at, look_at))
    return views[:limit]
