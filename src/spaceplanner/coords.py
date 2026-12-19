"""Coordinate contract and unit conversion (method section 5, coordinate contract).

CAD model space is millimetres at 1:1 with +Y as page up. The viewer works in
metres with Y vertical, so a plan point (X, Y) maps to the 3D ground plane as
(X3D, Z3D). The CAD Y axis is flipped because the viewer's +Z runs page down.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

SQFT_TO_M2 = 0.09290304
M2_TO_SQFT = 1 / SQFT_TO_M2


def sqft_to_m2(value: float) -> float:
    return value * SQFT_TO_M2


def m2_to_sqft(value: float) -> float:
    return value * M2_TO_SQFT


@dataclass(frozen=True)
class Transform:
    """Plan millimetres to viewer metres.

    X3D = (Xcad - origin_x_mm) / 1000 and Z3D = (origin_y_mm - Ycad) / 1000.
    """

    origin_x_mm: float
    origin_y_mm: float

    @classmethod
    def from_pdf_points(cls, *, crop_origin_pt: tuple[float, float],
                        model_origin_pt: tuple[float, float], mm_per_point: float) -> Transform:
        """Build the transform from the PDF crop and viewer origins.

        For Tanfield the crop origin is (190, 710) and the viewer origin is
        (500, 440), which gives X3D = (Xcad - 310 s) / 1000 and
        Z3D = (270 s - Ycad) / 1000 with s = 5080 / 72.
        """
        dx = model_origin_pt[0] - crop_origin_pt[0]
        dy = crop_origin_pt[1] - model_origin_pt[1]
        return cls(dx * mm_per_point, dy * mm_per_point)

    def to_3d(self, x_mm: float, y_mm: float) -> tuple[float, float]:
        return ((x_mm - self.origin_x_mm) / 1000, (self.origin_y_mm - y_mm) / 1000)

    def to_cad(self, x_m: float, z_m: float) -> tuple[float, float]:
        return (x_m * 1000 + self.origin_x_mm, self.origin_y_mm - z_m * 1000)

    @staticmethod
    def rotation_y(angle_deg: float) -> float:
        """Viewer rotation about Y for a CAD angle measured anticlockwise from +X.

        The Y flip reverses handedness and Three.js rotation.y turns +X towards
        -Z, so the two reversals cancel and the angle carries across unchanged.
        """
        return math.radians(angle_deg)


def mm_per_point(scale: float) -> float:
    """Model millimetres per PDF point at a nominal drawing scale (1:scale)."""
    return scale * 25.4 / 72
