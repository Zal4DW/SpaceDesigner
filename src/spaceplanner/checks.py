"""Design checks for an option (method sections 5.2 step 5 and 9).

Each check returns pass, warn or fail with the evidence. The route check is a
navigation aid on a coarse grid. It cannot certify an accessible route or
compliance with fire regulations.
"""

from __future__ import annotations

import collections
import math
from collections import deque

from shapely.geometry import Point
from shapely.ops import unary_union
from shapely.prepared import prep

from .brief import Schedule
from .coords import m2_to_sqft
from .option import Design

AREA_TOLERANCE_M2 = 0.01


def _result(name: str, status: str, detail: str, **extra) -> dict:
    return {"check": name, "status": status, "detail": detail, **extra}


def geometry_checks(design: Design) -> list[dict]:
    shell = design.shell
    out = []
    boundary = shell.boundary.buffer(20)
    # A room may be drawn past an existing wall on purpose ("toWall": true), for
    # example to meet a wall that is not square to the room grid. It is then
    # clipped to the demise, and only unintended clipping fails.
    outside = [r.id for r in design.rooms
               if not boundary.contains(r.polygon) or
               (r.spec.get("_clippedM2", 0) > 0.1 and not r.spec.get("toWall"))]
    to_wall = [r.id for r in design.rooms if r.spec.get("toWall")]
    out.append(_result("rooms inside demise", "fail" if outside else "pass",
                       "outside or clipped by more than 0.1 m2: " + ", ".join(outside)
                       if outside else f"{len(design.rooms)} rooms inside the base boundary"
                       + (f" ({len(to_wall)} drawn to an existing wall)" if to_wall else "")))

    overlaps = []
    for i, a in enumerate(design.rooms):
        for b in design.rooms[i + 1:]:
            if a.polygon.intersection(b.polygon).area / 1e6 > AREA_TOLERANCE_M2:
                overlaps.append(f"{a.id}/{b.id}")
    out.append(_result("rooms do not overlap", "fail" if overlaps else "pass",
                       ", ".join(overlaps) or "no overlaps"))

    clashes = [f"{r.id}/{c.id}" for r in design.rooms for c in shell.columns
               if r.enclosure == "enclosed" and r.polygon.intersection(c.footprint()).area > 1]
    out.append(_result("enclosed rooms clear of columns", "fail" if clashes else "pass",
                       ", ".join(clashes) or "no column inside an enclosed room"))

    clashes = [f"{p.id}/{c.id}" for p in design.partitions for c in shell.columns
               if p.line.buffer(p.thickness / 2).intersects(c.footprint())]
    out.append(_result("partitions clear of columns", "fail" if clashes else "pass",
                       ", ".join(clashes) or "no partition crosses a column footprint"))

    exits = shell.exit_zones()
    blocked = [f"{r.id}/{o.id}" for r in design.rooms for o, z in exits
               if r.enclosure == "enclosed" and r.polygon.intersection(z).area > 1]
    blocked += [f"{f.id}/{o.id}" for f in design.furniture for o, z in exits
                if f.elevation < 1200 and f.footprint.intersection(z).area > 1]
    out.append(_result("exit clearance kept", "fail" if blocked else "pass",
                       ", ".join(blocked) or
                       f"{len(exits)} openings keep a {shell.exit_clearance_mm:.0f} mm clear zone"))

    rooms = {r.id: r for r in design.rooms}
    stray = [f.id for f in design.furniture
             if not rooms[f.room_id].polygon.buffer(2).contains(f.footprint)]
    out.append(_result("furniture inside its room", "fail" if stray else "pass",
                       ", ".join(stray) or f"{len(design.furniture)} items inside their rooms"))

    on_columns = [f.id for f in design.furniture for c in shell.columns
                  if f.footprint.intersection(c.footprint()).area > 1]
    out.append(_result("furniture clear of columns", "fail" if on_columns else "pass",
                       ", ".join(on_columns) or "no item on a column"))

    floor_items = [f for f in design.furniture if f.elevation < 1200]
    overlapping = []
    for i, a in enumerate(floor_items):
        for b in floor_items[i + 1:]:
            if a.kit_id != b.kit_id and a.footprint.intersection(b.footprint).area > 1:
                overlapping.append(f"{a.id}/{b.id}")
    out.append(_result("furniture does not overlap", "fail" if overlapping else "pass",
                       ", ".join(overlapping) or "no overlaps between kits"))

    swing_hits = [f"{d.id}/{f.id}" for d in design.doors for f in floor_items
                  if d.swing.intersection(f.footprint).area > 1]
    out.append(_result("door swings clear", "fail" if swing_hits else "pass",
                       ", ".join(swing_hits) or f"{len(design.doors)} door swings clear"))

    unhosted = [d.id for d in design.doors if d.host_wall_id is None]
    out.append(_result("doors hosted by partitions", "fail" if unhosted else "pass",
                       ", ".join(unhosted) or "every door has a host partition"))

    out.append(_result("all kits placed", "fail" if design.unplaced else "pass",
                       "; ".join(f"{u['kit']} in {u['room']}" for u in design.unplaced)
                       or f"{len(design.kits)} kits placed"))
    return out


def capacity_checks(design: Design, brief: dict) -> list[dict]:
    out = []
    desks = sum(1 for f in design.furniture
                if f.desk and next(r for r in design.rooms if r.id == f.room_id).function == "work")
    target = brief.get("workPoints", brief.get("employees", 0))
    out.append(_result("work points", "pass" if desks >= target else "fail",
                       f"{desks} desks in the workspace for {target} required"))
    seats = collections.Counter(f.room_id for f in design.furniture if f.seat)
    for room in design.rooms:
        if room.capacity:
            n = seats.get(room.id, 0)
            out.append(_result(f"capacity {room.name}", "pass" if n >= room.capacity else "fail",
                               f"{n} seats for {room.capacity} required"))
    for need in brief.get("rooms", []):
        found = [r for r in design.rooms
                 if r.function == need["function"] and (r.capacity or 0) >= need["capacity"]]
        out.append(_result(f"brief: {need['count']} x {need['capacity']}-person {need['function']}",
                           "pass" if len(found) >= need["count"] else "fail",
                           f"{len(found)} provided"))
    return out


def schedule_checks(design: Design, schedule: Schedule) -> tuple[list[dict], list[dict]]:
    """Compare zone areas with the brief's two allowances. Areas are by zone boundary."""
    totals = collections.defaultdict(float)
    for room in design.rooms:
        totals[room.schedule] += room.area_m2
    suite = design.shell.boundary.area / 1e6
    totals["circulation"] = suite - sum(totals.values())
    rows, checks = [], []
    for line in schedule.lines:
        area = totals.get(line.key, 0.0)
        sqft = m2_to_sqft(area)
        if sqft < line.initial_sqft or sqft > line.generous_sqft:
            status = "warn"
        else:
            status = "pass"
        note = ("below initial allowance" if sqft < line.initial_sqft else
                "above generous allowance" if sqft > line.generous_sqft else "within allowances")
        rows.append({"key": line.key, "activity": line.activity, "areaM2": round(area, 2),
                     "areaSqFt": round(sqft), "initialSqFt": line.initial_sqft,
                     "generousSqFt": line.generous_sqft, "status": status, "note": note})
        checks.append(_result(f"schedule: {line.activity}", status,
                              f"{sqft:,.0f} sq ft ({area:.1f} m2), {note} "
                              f"({line.initial_sqft:,} to {line.generous_sqft:,})"))
    unknown = sorted(set(totals) - {line.key for line in schedule.lines})
    if unknown:
        checks.append(_result("schedule keys", "fail", "not in schedule: " + ", ".join(unknown)))
    rows.append({"key": "total", "activity": "Suite (CAD boundary)", "areaM2": round(suite, 2),
                 "areaSqFt": round(m2_to_sqft(suite)), "initialSqFt": schedule.initial_total,
                 "generousSqFt": schedule.generous_total, "status": "info",
                 "note": "circulation is the remainder of the boundary"})
    return rows, checks


def route_checks(design: Design, grid_mm: float = 150.0, clear_width_mm: float = 900.0
                 ) -> list[dict]:
    """Coarse grid search for a clear path from the entrance to every door and exit.

    Obstacles are columns, partitions (with door gaps) and furniture below
    1.2 m. The path keeps half the clear width from every obstacle.
    """
    shell = design.shell
    half = clear_width_mm / 2
    partitions = []
    for p in design.partitions:
        line = p.line
        for d in design.doors:
            if d.host_wall_id == p.id:
                line = line.difference(Point(
                    (d.a[0] + d.b[0]) / 2, (d.a[1] + d.b[1]) / 2).buffer(d.width / 2 + 1))
        partitions.append(line.buffer(p.thickness / 2))
    solids = [c.footprint() for c in shell.columns] + partitions + \
        [f.footprint for f in design.furniture if f.elevation < 1200]
    # Door leaves stand open into rooms, so the swing area stays passable.
    free = shell.boundary.buffer(-half)
    blocked = prep(unary_union(solids).buffer(half))
    free_prep = prep(free)
    minx, miny, maxx, maxy = shell.boundary.bounds
    nx, ny = int((maxx - minx) / grid_mm) + 1, int((maxy - miny) / grid_mm) + 1

    def ok(i: int, j: int) -> bool:
        p = Point(minx + i * grid_mm, miny + j * grid_mm)
        return free_prep.contains(p) and not blocked.contains(p)

    cells = {(i, j) for i in range(nx) for j in range(ny) if ok(i, j)}

    def nearest(point: tuple[float, float]) -> tuple[int, int] | None:
        best, best_d = None, math.inf
        ci, cj = round((point[0] - minx) / grid_mm), round((point[1] - miny) / grid_mm)
        for i in range(ci - 8, ci + 9):
            for j in range(cj - 8, cj + 9):
                if (i, j) in cells:
                    d = math.hypot(i - ci, j - cj)
                    if d < best_d:
                        best, best_d = (i, j), d
        return best

    entrance = next((o for o in shell.openings if o.type == "entrance"), None)
    if entrance is None:
        return [_result("route", "warn", "no entrance defined in the interpretation")]
    n = shell.inward_normal(entrance.a, entrance.b)
    mid = ((entrance.a[0] + entrance.b[0]) / 2 + n[0] * 600,
           (entrance.a[1] + entrance.b[1]) / 2 + n[1] * 600)
    start = nearest(mid)
    seen = {start} if start else set()
    queue = deque(seen)
    while queue:
        i, j = queue.popleft()
        for di, dj in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            q = (i + di, j + dj)
            if q in cells and q not in seen:
                seen.add(q)
                queue.append(q)

    targets = []
    for d in design.doors:
        inward = d.inward
        centre = ((d.a[0] + d.b[0]) / 2, (d.a[1] + d.b[1]) / 2)
        outside = (centre[0] - inward[0] * 600, centre[1] - inward[1] * 600)
        targets.append((f"door {d.id}", outside))
    for o in shell.openings:
        if o.type != "entrance":
            n = shell.inward_normal(o.a, o.b)
            targets.append((f"exit {o.id}", ((o.a[0] + o.b[0]) / 2 + n[0] * 600,
                                             (o.a[1] + o.b[1]) / 2 + n[1] * 600)))
    unreachable = []
    for name, point in targets:
        cell = nearest(point)
        if cell is None or cell not in seen:
            unreachable.append(name)
    return [_result("route from entrance", "fail" if unreachable or not start else "pass",
                    ("unreachable: " + ", ".join(unreachable)) if unreachable else
                    f"{len(targets)} doors and exits reachable with {clear_width_mm:.0f} mm "
                    "clear width (navigation aid only, not an accessibility or fire "
                    "certification)")]
