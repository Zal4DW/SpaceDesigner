"""A3 check plot of the derived shell over its frozen base (method Appendix A2 style).

It shows what the interpretation decided, so a person can review it: the
boundary read from the base, each edge's classification, the columns and the
exit openings.
"""

from __future__ import annotations

from pathlib import Path

import matplotlib
import numpy as np

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from ezdxf.document import Drawing
from matplotlib.collections import LineCollection
from matplotlib.patches import Polygon as PolygonPatch

from .shell import Shell

EDGE_STYLES = {
    "wall": ("#20252b", 1.6, "Wall"),
    "external-glazing": ("#2f7fb5", 2.2, "External glazing"),
    "atrium-glazing": ("#8e5bb5", 2.2, "Internal or atrium glazing"),
}

ENTRANCE_COLOUR = "#1e8449"
EXIT_COLOUR = "#c0392b"


def plot_shell(shell: Shell, base: Drawing, out_png: Path, out_pdf: Path | None, *,
               title: str, subtitle: str, footer: str, notes: list[str],
               travel_grid: dict | None = None) -> None:
    fig = plt.figure(figsize=(420 / 25.4, 297 / 25.4), facecolor="white")
    # Plot area right of the text column, 1:200 where the plan fits on A3.
    minx, miny, maxx, maxy = shell.boundary.bounds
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
    ax.add_collection(LineCollection(fine, colors="#d3d7db", linewidths=0.2, zorder=1))
    ax.add_collection(LineCollection(primary, colors="#9aa2a9", linewidths=0.4, zorder=2))
    ax.add_patch(PolygonPatch(list(shell.boundary.exterior.coords), closed=True,
                              facecolor="#eef3f1", edgecolor="none", zorder=1.5))

    for kind, (colour, weight, _) in EDGE_STYLES.items():
        segments = [[e["a"], e["b"]] for e in shell.edges if e["type"] == kind]
        if segments:
            ax.add_collection(LineCollection(segments, colors=colour, linewidths=weight,
                                             capstyle="butt", zorder=4))
    for opening, zone in shell.exit_zones():
        colour = ENTRANCE_COLOUR if opening.type.startswith("entrance") else EXIT_COLOUR
        for piece in getattr(zone, "geoms", [zone]):
            if piece.geom_type == "Polygon" and not piece.is_empty:
                ax.add_patch(PolygonPatch(list(piece.exterior.coords), closed=True,
                                          facecolor="none", edgecolor=colour, lw=0.5,
                                          hatch="////", zorder=3))
        ax.plot([opening.a[0], opening.b[0]], [opening.a[1], opening.b[1]], color=colour,
                lw=2.6, solid_capstyle="butt", zorder=5)
        mid = ((opening.a[0] + opening.b[0]) / 2, (opening.a[1] + opening.b[1]) / 2)
        ax.text(mid[0], mid[1], f" {opening.id.split('-')[-1]} {opening.name}", fontsize=5,
                color=colour, zorder=8)
    if travel_grid is not None:
        g = travel_grid
        finite = np.isfinite(g["nearest"])
        levels = np.arange(5, max(10, float(np.nanmax(g["nearest"][finite])) / 1000) + 5, 5)
        cs = ax.tricontour(g["x"][finite], g["y"][finite], g["nearest"][finite] / 1000,
                           levels=levels, colors="#7f8c8d", linewidths=0.4, zorder=2)
        ax.clabel(cs, fmt="%d m", fontsize=4.5)
        single = ~g["alternative"]
        ax.scatter(g["x"][single], g["y"][single], s=0.6, color="#e67e22", zorder=2.5,
                   linewidths=0)
    for column in shell.columns:
        ax.add_patch(PolygonPatch(list(column.footprint().exterior.coords), closed=True,
                                  facecolor="#87979d", edgecolor="#39424a", lw=0.3, zorder=6))
        ax.text(column.centre[0], column.centre[1], column.id.split("-")[-1], fontsize=4.5,
                ha="center", va="center", color="white", zorder=7)

    fig.text(0.04, 0.94, title, fontsize=20, fontweight="bold", color="#20252b")
    fig.text(0.04, 0.905, subtitle, fontsize=10.5, color="#536170")
    y = 0.85
    for line in notes:
        fig.text(0.04, y, line, fontsize=7.6, color="#20252b")
        y -= 0.022
    y -= 0.02
    for kind, (colour, _, label) in EDGE_STYLES.items():
        fig.add_artist(plt.Line2D([0.04, 0.07], [y + 0.004, y + 0.004], color=colour, lw=2.2))
        fig.text(0.078, y, label, fontsize=7.5, color="#536170")
        y -= 0.022
    for colour, label in ((ENTRANCE_COLOUR, "Entrance, with hatched clearance"),
                          (EXIT_COLOUR, "Fire exit, with hatched clearance")):
        fig.add_artist(plt.Line2D([0.04, 0.07], [y + 0.004, y + 0.004], color=colour, lw=2.6))
        fig.text(0.078, y, label, fontsize=7.5, color="#536170")
        y -= 0.022
    if travel_grid is not None:
        fig.add_artist(plt.Line2D([0.04, 0.07], [y + 0.004, y + 0.004], color="#7f8c8d", lw=0.6))
        fig.text(0.078, y, "Travel to the nearest exit, empty floor, 5 m contours", fontsize=7.5,
                 color="#536170")
        y -= 0.022
        fig.add_artist(plt.Line2D([0.055], [y + 0.004], color="#e67e22", marker="s",
                                  markersize=3, lw=0))
        fig.text(0.078, y, "One direction of escape only", fontsize=7.5, color="#536170")
        y -= 0.022

    fig.text(0.04, 0.17, f"5 m  (1:{scale:.0f} at A3)", fontsize=8, color="#536170")
    bar = fig.add_axes([0.04, 0.15, 5000 / scale / 420, 0.012])
    bar.set_xlim(0, 5)
    bar.set_ylim(0, 1)
    bar.axis("off")
    for i in range(5):
        bar.add_patch(plt.Rectangle((i, 0), 1, 1, facecolor="#20252b" if i % 2 == 0 else "white",
                                    edgecolor="#20252b", lw=0.6))
    fig.text(0.04, 0.045, footer, fontsize=7.5, color="#536170")
    fig.savefig(out_png, dpi=110, metadata={"Software": None})
    if out_pdf:
        fig.savefig(out_pdf, metadata={"CreationDate": None, "Producer": None, "Creator": None})
    plt.close(fig)
