"""A3 plan preview of an option over its base (method Appendix A2 style)."""

from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from ezdxf.document import Drawing
from matplotlib.collections import LineCollection
from matplotlib.patches import Arc
from matplotlib.patches import Polygon as PolygonPatch

from .option import Design, swing_arc_angles

COLOURS = {
    "work": "#dce9e1", "boardroom": "#d9e3f0", "meeting": "#d9e3f0", "reception": "#f2e6d0",
    "kitchen": "#f4dcd3", "collaboration": "#e8e0f0", "quiet": "#e3ecd2", "support": "#e6e6e6",
}


def _poly(ax, polygon, **style) -> None:
    ax.add_patch(PolygonPatch(list(polygon.exterior.coords), closed=True, **style))


def plot_option(design: Design, base: Drawing, out_png: Path, out_pdf: Path | None,
                *, title: str, subtitle: str, footer: str, schedule_lines: list[str]) -> None:
    fig = plt.figure(figsize=(420 / 25.4, 297 / 25.4), facecolor="white")
    # Plot area right of the text column, 1:200 where the plan fits on A3.
    minx, miny, maxx, maxy = design.shell.boundary.bounds
    area_w, area_h = 255.0, 250.0  # paper millimetres
    scale = max(200.0, (maxx - minx + 4000) / area_w, (maxy - miny + 4000) / area_h)
    width, height = area_w * scale, area_h * scale
    cx, cy = (minx + maxx) / 2, (miny + maxy) / 2
    ax = fig.add_axes([150 / 420, 25 / 297, area_w / 420, area_h / 297])
    ax.set_xlim(cx - width / 2, cx + width / 2)
    ax.set_ylim(cy - height / 2, cy + height / 2)
    ax.set_aspect("equal")
    ax.axis("off")

    fine, primary = [], []
    for e in base.modelspace().query("LINE"):
        seg = [(e.dxf.start.x, e.dxf.start.y), (e.dxf.end.x, e.dxf.end.y)]
        (primary if e.dxf.layer in {"A-EXIST-PRIMARY", "S-COLUMNS"} else fine).append(seg)
    ax.add_collection(LineCollection(fine, colors="#c9ced3", linewidths=0.2, zorder=1))
    ax.add_collection(LineCollection(primary, colors="#5b646c", linewidths=0.45, zorder=2))
    ring = list(design.shell.boundary.exterior.coords)
    ax.plot([p[0] for p in ring], [p[1] for p in ring], color="#069b95", lw=0.7, ls="--",
            zorder=3)

    for opening, zone in design.shell.exit_zones():
        _poly(ax, zone, facecolor="none", edgecolor="#c0392b", lw=0.5, hatch="////",
              zorder=3)
    for room in design.rooms:
        _poly(ax, room.polygon, facecolor=COLOURS.get(room.function, "#eeeeee"),
              edgecolor="#6b7780" if room.enclosure == "open" else "none",
              lw=0.4, ls=(0, (4, 3)), zorder=2.5, alpha=0.9)
        c = room.polygon.representative_point()
        ax.text(c.x, c.y, f"{room.name}\n{room.area_m2:.1f} m²", ha="center", va="center",
                fontsize=5.2, color="#20252b", zorder=8,
                bbox={"facecolor": "white", "alpha": 0.7, "pad": 0.8, "lw": 0})
    for item in design.furniture:
        if item.elevation >= 1200:
            continue
        _poly(ax, item.footprint, facecolor="white", edgecolor="#39424a", lw=0.3, zorder=5)
    for partition in design.partitions:
        colour = "#2f7fb5" if partition.type == "glazed" else "#20252b"
        ax.plot([partition.a[0], partition.b[0]], [partition.a[1], partition.b[1]],
                color=colour, lw=1.8 if partition.type == "solid" else 1.3,
                solid_capstyle="butt", zorder=6)
    for door in design.doors:
        ax.plot([door.a[0], door.b[0]], [door.a[1], door.b[1]], color="white", lw=2.2, zorder=7)
        start, end = swing_arc_angles(door)
        ax.add_patch(Arc(door.hinge, 2 * door.width, 2 * door.width, theta1=start, theta2=end,
                         color="#20252b", lw=0.4, zorder=7))
        hx, hy = door.hinge
        ax.plot([hx, hx + door.inward[0] * door.width], [hy, hy + door.inward[1] * door.width],
                color="#20252b", lw=0.6, zorder=7)
    for column in design.shell.columns:
        _poly(ax, column.footprint(), facecolor="#87979d", edgecolor="#39424a", lw=0.3,
              zorder=6)

    fig.text(0.04, 0.94, title, fontsize=20, fontweight="bold", color="#20252b")
    fig.text(0.04, 0.905, subtitle, fontsize=10.5, color="#536170")
    y = 0.85
    for line in schedule_lines:
        fig.text(0.04, y, line, fontsize=7.4, color="#20252b", family="monospace")
        y -= 0.021
    fig.text(0.04, 0.17, f"5 m  (1:{scale:.0f} at A3)", fontsize=8, color="#536170")
    bar = fig.add_axes([0.04, 0.15, 5000 / scale / 420, 0.012])
    bar.set_xlim(0, 5)
    bar.set_ylim(0, 1)
    bar.axis("off")
    for i in range(5):
        bar.add_patch(plt.Rectangle((i, 0), 1, 1, facecolor="#20252b" if i % 2 == 0 else "white",
                                    edgecolor="#20252b", lw=0.6))
    fig.text(0.04, 0.11, "Blue: glazed partition   Black: solid partition   "
             "Hatched red: exit clearance", fontsize=7.5, color="#536170")
    fig.text(0.04, 0.045, footer, fontsize=7.5, color="#536170")
    fig.savefig(out_png, dpi=110)
    if out_pdf:
        fig.savefig(out_pdf)
    plt.close(fig)
