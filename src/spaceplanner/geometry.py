"""Plan geometry helpers. All values are CAD millimetres unless named otherwise."""

from __future__ import annotations

import math
from dataclasses import dataclass

from shapely import affinity
from shapely.geometry import Polygon, box


@dataclass(frozen=True)
class Frame:
    """A local plan frame: u runs along `angle_deg`, v is 90 degrees anticlockwise."""

    origin: tuple[float, float]
    angle_deg: float

    @property
    def u(self) -> tuple[float, float]:
        a = math.radians(self.angle_deg)
        return (math.cos(a), math.sin(a))

    @property
    def v(self) -> tuple[float, float]:
        a = math.radians(self.angle_deg)
        return (-math.sin(a), math.cos(a))

    def to_world(self, u: float, v: float) -> tuple[float, float]:
        ux, uy = self.u
        vx, vy = self.v
        return (self.origin[0] + u * ux + v * vx, self.origin[1] + u * uy + v * vy)

    def to_local(self, x: float, y: float) -> tuple[float, float]:
        dx, dy = x - self.origin[0], y - self.origin[1]
        ux, uy = self.u
        vx, vy = self.v
        return (dx * ux + dy * uy, dx * vx + dy * vy)


def oriented_rect(centre: tuple[float, float], width: float, depth: float,
                  angle_deg: float) -> Polygon:
    """Rectangle `width` along the angle and `depth` across it, centred on `centre`."""
    rect = box(-width / 2, -depth / 2, width / 2, depth / 2)
    rect = affinity.rotate(rect, angle_deg, origin=(0, 0))
    return affinity.translate(rect, centre[0], centre[1])


def band(a: tuple[float, float], b: tuple[float, float], inward: tuple[float, float],
         along: tuple[float, float], across: tuple[float, float]) -> tuple[Polygon, Frame]:
    """A strip parallel to segment a-b, measured from a along the segment and inward from it."""
    dx, dy = b[0] - a[0], b[1] - a[1]
    angle = math.degrees(math.atan2(dy, dx))
    frame = Frame(a, angle)
    # Make v point inward so positive offsets move into the floor.
    if frame.v[0] * inward[0] + frame.v[1] * inward[1] < 0:
        frame = Frame(b, angle + 180)
        length = math.hypot(dx, dy)
        along = (length - along[1], length - along[0])
    corners = [frame.to_world(along[0], across[0]), frame.to_world(along[1], across[0]),
               frame.to_world(along[1], across[1]), frame.to_world(along[0], across[1])]
    local_origin = frame.to_world(along[0], across[0])
    return Polygon(corners), Frame(local_origin, frame.angle_deg)


def principal_frame(polygon: Polygon) -> Frame:
    """Frame aligned with the longest side of the minimum rotated rectangle."""
    rect = polygon.minimum_rotated_rectangle
    pts = list(rect.exterior.coords)[:4]
    sides = [(pts[i], pts[(i + 1) % 4]) for i in range(4)]
    a, b = max(sides, key=lambda s: math.dist(*s))
    angle = math.degrees(math.atan2(b[1] - a[1], b[0] - a[0])) % 180
    frame = Frame((0.0, 0.0), angle)
    locals_ = [frame.to_local(x, y) for x, y in polygon.exterior.coords]
    umin = min(p[0] for p in locals_)
    vmin = min(p[1] for p in locals_)
    return Frame(frame.to_world(umin, vmin), angle)


def segments(polygon: Polygon) -> list[tuple[tuple[float, float], tuple[float, float]]]:
    ring = list(polygon.exterior.coords)
    return [(ring[i], ring[i + 1]) for i in range(len(ring) - 1)]
