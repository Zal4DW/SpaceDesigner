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


def _walls(design: Design):
    """Everything that stops a sightline: the demise edges and the partitions."""
    lines = [LineString(design.shell.boundary.exterior.coords)]
    lines += [LineString([p.a, p.b]) for p in design.partitions]
    glazing = [LineString([e["a"], e["b"]]) for e in design.shell.edges
               if e["type"] == "external-glazing"]
    return unary_union(lines), unary_union(glazing) if glazing else None


def _score(at, yaw, walls, glazing, items, room_poly, fov=60.0, rays=9) -> float:
    """How good a view is: open depth across the field of view, the room's own
    furniture in frame at a comfortable distance, and a window in sight. A
    nearby obstruction straight ahead costs heavily."""
    depth, sees_glass = 0.0, False
    for k in range(rays):
        a = math.radians(yaw - fov / 2 + fov * k / (rays - 1))
        end = (at[0] + math.cos(a) * 25000, at[1] + math.sin(a) * 25000)
        ray = LineString([at, end])
        hit = ray.intersection(walls)
        d = 25000.0 if hit.is_empty else Point(at).distance(hit)
        depth += min(d, 14000) / 1000
        if glazing is not None and not sees_glass:
            g = ray.intersection(glazing)
            if not g.is_empty and Point(at).distance(g) <= d + 50:
                sees_glass = True
    depth /= rays
    in_frame, close = 0, 0.0
    for c in items:
        dx, dy = c[0] - at[0], c[1] - at[1]
        dist = math.hypot(dx, dy)
        off = (math.degrees(math.atan2(dy, dx)) - yaw + 180) % 360 - 180
        if abs(off) <= fov / 2:
            if 1300 <= dist <= 12000:
                in_frame += 1
            elif dist < 1100 and abs(off) < 20:
                close += 1
    return depth + 2.5 * min(in_frame, 12) / 12 + (1.0 if sees_glass else 0.0) - 3.0 * close


def _best_view(design, blocked, walls, glazing, room, prefer=None):
    """Search standing points near the room's edges and headings every 15 degrees."""
    poly = room.polygon
    floor = design.shell.boundary.buffer(-400)
    region = floor.intersection(poly.buffer(-450))
    if region.is_empty:
        return None
    items = [f.centre for f in design.furniture if f.room_id == room.id]
    if not items:
        c = poly.centroid
        items = [(c.x, c.y)]
    minx, miny, maxx, maxy = poly.bounds
    clear = blocked.buffer(350)
    best = None
    step = 500.0
    x = minx
    while x <= maxx:
        y = miny
        while y <= maxy:
            p = Point(x, y)
            # Stand near the edge of the zone, looking in, as a person would.
            if region.contains(p) and not clear.contains(p) and \
                    poly.exterior.distance(p) <= 2200:
                heart = poly.representative_point()
                to_heart = math.degrees(math.atan2(heart.y - y, heart.x - x))
                for yaw in range(0, 360, 15):
                    # Keep the zone itself in the middle of the frame.
                    if abs((to_heart - yaw + 180) % 360 - 180) > 25:
                        continue
                    score = _score((x, y), yaw, walls, glazing, items, poly)
                    if prefer is not None:
                        score -= Point(prefer).distance(p) / 20000
                    if best is None or score > best[0]:
                        best = (score, (x, y), yaw)
            y += step
        x += step
    if best is None:
        return None
    _, at, yaw = best
    look = (at[0] + math.cos(math.radians(yaw)) * 4000, at[1] + math.sin(math.radians(yaw)) * 4000)
    return at, look


def propose_views(design: Design, limit: int = 7) -> list[dict]:
    blocked = _blocked(design)
    walls, glazing = _walls(design)
    shell = design.shell
    views: list[dict] = []
    entrance = next((o for o in shell.openings if o.type == "entrance"), None)
    open_rooms = sorted([r for r in design.rooms if r.enclosure == "open"
                         and r.function in OPEN_ORDER],
                        key=lambda r: (OPEN_ORDER.index(r.function), -r.polygon.area))
    centre = shell.boundary.representative_point()

    if entrance:
        mid = ((entrance.a[0] + entrance.b[0]) / 2, (entrance.a[1] + entrance.b[1]) / 2)
        nx, ny = shell.inward_normal(entrance.a, entrance.b)
        for k in range(2, 13):
            probe = (mid[0] + nx * 500 * k, mid[1] + ny * 500 * k)
            p = Point(probe)
            if shell.boundary.contains(p) and shell.boundary.exterior.distance(p) >= 900 \
                    and not blocked.contains(p):
                every = [f.centre for f in design.furniture] or [(centre.x, centre.y)]
                yaw = max(range(0, 360, 15), key=lambda a: _score(
                    probe, a, walls, glazing, every, shell.boundary))
                look = (probe[0] + math.cos(math.radians(yaw)) * 4000,
                        probe[1] + math.sin(math.radians(yaw)) * 4000)
                views.append(_view("design-entry", "Arrival",
                                   f"From the {entrance.name.lower()} into the suite",
                                   probe, look))
                break

    labels = {"work": ("Along the desks", "The desk banks by the windows"),
              "kitchen": ("Kitchen", "Kitchen and dining"),
              "collaboration": ("Collaboration", "The collaboration space"),
              "reception": ("Reception", "Reception, where visitors arrive")}
    for room in open_rooms:
        found = _best_view(design, blocked, walls, glazing, room)
        if found:
            label, detail = labels[room.function]
            views.append(_view(f"design-{room.ref}", label, detail, *found))

    enclosed = sorted([r for r in design.rooms if r.enclosure == "enclosed"
                       and r.function in ENCLOSED_ORDER],
                      key=lambda r: (ENCLOSED_ORDER.index(r.function), r.id))
    for room in enclosed:
        door = next((d for d in design.doors if d.room_id == room.id), None)
        prefer = None
        if door:
            prefer = ((door.a[0] + door.b[0]) / 2, (door.a[1] + door.b[1]) / 2)
        found = _best_view(design, blocked, walls, glazing, room, prefer)
        if found:
            views.append(_view(f"design-{room.ref}", room.name, "From the corner of the room",
                               *found))
    return views[:limit]
