"""Propose walkthrough viewpoints for an empty shell (method section 8).

The method 1.2 viewpoints for Tanfield were chosen by an AI looking at the
plan. This makes the same kind of choice from the shell itself, so a new site
gets sensible views without anyone placing them: arrival from the entrance, a
look along each run of windows, the windows seen from deep in the floor, and
the longest view across it.

A view is scored by how far you can see across a 60 degree field, whether a
window is in sight, and how close a column sits in front of you. Every point
keeps clear of the columns and the demise edge, as the viewer's walk test does.
Points are in plan millimetres; the caller converts them for the viewer.
"""

from __future__ import annotations

import math
from collections import defaultdict

from shapely.geometry import LineString, Point
from shapely.ops import unary_union

from .shell import Shell


def _view(id_: str, name: str, detail: str, at, yaw: float) -> dict:
    look = (at[0] + math.cos(math.radians(yaw)) * 4000, at[1] + math.sin(math.radians(yaw)) * 4000)
    return {"id": id_, "name": name, "detail": detail, "at": at, "look": look}


class _Scene:
    def __init__(self, shell: Shell):
        self.shell = shell
        self.walls = LineString(shell.boundary.exterior.coords)
        glazing = [LineString([e["a"], e["b"]]) for e in shell.edges
                   if e["type"] == "external-glazing"]
        self.glazing = unary_union(glazing) if glazing else None
        self.columns = unary_union([c.footprint(0) for c in shell.columns]) \
            if shell.columns else None
        blocked = [c.footprint(450) for c in shell.columns]
        self.blocked = unary_union(blocked) if blocked else None
        self.floor = shell.boundary.buffer(-900)

    def standable(self, p: tuple[float, float]) -> bool:
        q = Point(p)
        return self.floor.contains(q) and (self.blocked is None or not self.blocked.contains(q))

    def score(self, at, yaw: float, fov: float = 60.0, rays: int = 9) -> float:
        depth, glass, close = 0.0, 0, 0
        stops = self.walls if self.columns is None else unary_union([self.walls, self.columns])
        for k in range(rays):
            a = math.radians(yaw - fov / 2 + fov * k / (rays - 1))
            ray = LineString([at, (at[0] + math.cos(a) * 40000, at[1] + math.sin(a) * 40000)])
            hit = ray.intersection(stops)
            d = 40000.0 if hit.is_empty else Point(at).distance(hit)
            depth += min(d, 16000) / 1000
            if abs(k - rays // 2) <= 1 and d < 1500:
                close += 1
            if abs(k - rays // 2) <= 1 and d < 4500:
                close += 0.5
            if self.glazing is not None:
                g = ray.intersection(self.glazing)
                if not g.is_empty and Point(at).distance(g) <= d + 50:
                    glass += 1
        return depth / rays + 3.0 * glass / rays - 4.0 * close

    def best_heading(self, at, within: tuple[float, float] | None = None) -> tuple[float, float]:
        """Best heading at a point, optionally within a range of headings."""
        options = range(0, 360, 10)
        if within:
            lo, hi = within
            options = [a for a in options if (a - lo) % 360 <= (hi - lo) % 360]
        best = max(options, key=lambda a: self.score(at, a))
        return best, self.score(at, best)


def _runs(shell: Shell) -> dict[str, list[dict]]:
    runs: dict[str, list[dict]] = defaultdict(list)
    for e in shell.edges:
        if e["type"] == "external-glazing":
            runs[e["run"] or "Windows"].append(e)
    return runs


def main_entrance(shell: Shell):
    """The main entrance: the first opening typed entrance, else entrance-and-exit."""
    for kind in ("entrance", "entrance-and-exit"):
        found = next((o for o in shell.openings if o.type == kind), None)
        if found:
            return found
    return None


def entrance_view(shell: Shell, back_mm: float = 1200, ahead_mm: float = 6000) -> dict | None:
    """Standing just outside the main entrance, door open, looking into the space.

    Every site gets this as its first viewpoint. The point is outside the demise,
    so the viewer lets you start there and walk in, but not wander off outside.
    """
    door = main_entrance(shell)
    if door is None:
        return None
    mid = ((door.a[0] + door.b[0]) / 2, (door.a[1] + door.b[1]) / 2)
    nx, ny = shell.inward_normal(door.a, door.b)
    at = (mid[0] - nx * back_mm, mid[1] - ny * back_mm)
    look = (mid[0] + nx * ahead_mm, mid[1] + ny * ahead_mm)
    return {"id": "main-entrance", "name": "Main entrance",
            "detail": f"Just outside the {door.name.lower()}, door open, looking in",
            "at": at, "look": look, "door": [door.a, door.b], "into": (nx, ny),
            "opening": door.id}


def propose_views(shell: Shell, limit: int = 6) -> list[dict]:
    scene = _Scene(shell)
    views: list[dict] = []
    taken: list[tuple[float, float]] = []

    def far_from_others(p, gap=4000.0):
        return all(math.dist(p, q) >= gap for q in taken)

    entrance = next((o for o in shell.openings if o.type in ("entrance", "entrance-and-exit")), None)
    if entrance:
        mid = ((entrance.a[0] + entrance.b[0]) / 2, (entrance.a[1] + entrance.b[1]) / 2)
        nx, ny = shell.inward_normal(entrance.a, entrance.b)
        for k in range(2, 16):
            probe = (mid[0] + nx * 500 * k, mid[1] + ny * 500 * k)
            if scene.standable(probe):
                yaw, _ = scene.best_heading(probe)
                views.append(_view("arrival", "Arrival",
                                   f"From the {entrance.name.lower()} into the floor", probe, yaw))
                taken.append(probe)
                break

    for name, edges in sorted(_runs(shell).items(), key=lambda kv: -sum(
            math.dist(e["a"], e["b"]) for e in kv[1])):
        line = LineString([edges[0]["a"]] + [e["b"] for e in edges])
        if line.length < 3000:
            continue
        nx, ny = shell.inward_normal(edges[0]["a"], edges[0]["b"])
        along = math.degrees(math.atan2(line.coords[-1][1] - line.coords[0][1],
                                        line.coords[-1][0] - line.coords[0][0]))
        best = None
        if line.length < 10000:
            # A short run of windows reads best seen square on from a few metres back.
            mid = line.interpolate(0.5, normalized=True)
            for inset in (4000, 5000, 6000, 7000):
                p = (mid.x + nx * inset, mid.y + ny * inset)
                if not scene.standable(p) or not far_from_others(p):
                    continue
                facing = math.degrees(math.atan2(-ny, -nx))
                yaw, s = scene.best_heading(p, (facing - 30, facing + 30))
                if best is None or s > best[0]:
                    best = (s, p, yaw)
        for end, heading in ((0.12, along), (0.88, along + 180)) if best is None else ():
            base = line.interpolate(end, normalized=True)
            for inset in (1800, 2400, 3000, 3600):
                p = (base.x + nx * inset, base.y + ny * inset)
                if not scene.standable(p) or not far_from_others(p):
                    continue
                # Look along the windows, turned a little towards them.
                yaw, s = scene.best_heading(p, (heading - 35, heading + 35))
                if best is None or s > best[0]:
                    best = (s, p, yaw)
        if best:
            _, p, yaw = best
            short = name.removesuffix(" window wall").removesuffix(" windows")
            views.append(_view(f"along-{len(views)}", f"{short} windows",
                               f"{'Towards' if line.length < 10000 else 'Along'} the {name.lower()}",
                               p, yaw))
            taken.append(p)

    # The windows from deep in the floor, and the longest view across it.
    minx, miny, maxx, maxy = shell.boundary.bounds
    grid = [(x, y) for x in range(int(minx), int(maxx), 1000)
            for y in range(int(miny), int(maxy), 1000) if scene.standable((x, y))]
    if scene.glazing is not None and grid:
        deep = max((p for p in grid if far_from_others(p)),
                   key=lambda p: Point(p).distance(scene.glazing), default=None)
        if deep:
            yaw, _ = scene.best_heading(deep)
            views.append(_view("towards-windows", "Towards the windows",
                               "Across the floor to the glazing", deep, yaw))
            taken.append(deep)
    scored = []
    for p in grid[::2]:
        if far_from_others(p, 6000):
            yaw, s = scene.best_heading(p)
            scored.append((s, p, yaw))
    if scored:
        _, p, yaw = max(scored)
        views.append(_view("across", "Across the floor", "The longest view in the suite", p, yaw))
    return views[:limit]
