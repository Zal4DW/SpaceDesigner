"""Shared fixtures: a small synthetic project proves the pipeline is not Tanfield-specific."""

from __future__ import annotations

import json
import shutil
from pathlib import Path

import ezdxf
import pytest

ROOT = Path(__file__).resolve().parents[1]
TANFIELD = ROOT / "projects" / "tanfield-f3"


def make_base_dxf(path: Path, width_mm: float = 24000) -> None:
    """A 24 x 14 m floor: one glazed side, two round columns and a FIRE EXIT label."""
    doc = ezdxf.new("R2018", setup=True)
    doc.header["$INSUNITS"] = 4
    for name in ["A-EXIST-PRIMARY", "S-COLUMNS", "A-DEMISE-REF"]:
        doc.layers.new(name)
    msp = doc.modelspace()
    corners = [(0, 0), (width_mm, 0), (width_mm, 14000), (0, 14000)]
    for a, b in zip(corners, corners[1:] + corners[:1]):
        msp.add_line(a, b, dxfattribs={"layer": "A-EXIST-PRIMARY"})
    msp.add_lwpolyline(corners, close=True, dxfattribs={"layer": "A-DEMISE-REF"})
    msp.add_circle((8000, 7000), 300, dxfattribs={"layer": "S-COLUMNS"})
    msp.add_circle((width_mm - 8000, 7000), 300, dxfattribs={"layer": "S-COLUMNS"})
    msp.add_text("FIRE EXIT", dxfattribs={"layer": "A-EXIST-PRIMARY", "height": 250,
                                         "insert": (600, 6400)})
    doc.saveas(path)


def write_project(folder: Path, width_mm: float = 24000) -> Path:
    (folder / "source").mkdir(parents=True)
    dxf = folder / "source" / "base.dxf"
    make_base_dxf(dxf, width_mm)
    from spaceplanner.base import sha256

    project = {
        "project": "Synthetic", "brief": "brief.json", "areaSchedule": "areas.csv",
        "baseDrawing": {"source": "source/base.dxf", "sourceSha256": sha256(dxf),
                        "revision": "R01", "frozenName": "SYN_BASE_R01.dxf",
                        "status": "Provisional concept", "responsible": "test",
                        "existingLayers": ["A-EXIST-PRIMARY", "S-COLUMNS", "A-DEMISE-REF"],
                        "boundaryLayer": "A-DEMISE-REF", "columnLayer": "S-COLUMNS",
                        "expectedAreaM2": width_mm * 14000 / 1e6},
        "geometry": {"heightM": 2.7},
        "interpretation": "interpretation.json",
        "outputs": "outputs",
        "presentation": {"title": "SYNTHETIC"},
    }
    interpretation = {
        "heightMm": 2700, "detectColumns": True,
        "edgeRuns": [{"type": "external-glazing", "name": "South glazing",
                      "points": [[0, 0], [width_mm, 0]]}],
        "openings": [{"id": "EX-1", "type": "entrance-and-exit", "name": "Entrance",
                      "points": [[11000, 14000], [10000, 14000]], "evidence": "test"},
                     {"id": "EX-2", "type": "fire-exit", "name": "West fire exit",
                      "points": [[0, 6000], [0, 7000]], "evidence": "test"}],
        "egress": {"labelLayer": "A-EXIST-PRIMARY"},
    }
    brief = {"employees": 8, "workPoints": 8,
             "rooms": [{"function": "meeting", "count": 1, "capacity": 6}]}
    areas = ("key,activity,initial_sqft,generous_sqft\n"
             "work,Work area,600,900\nmeeting,Meeting,150,260\n"
             "circulation,Circulation,500,3000\n")
    for name, data in [("project.json", project), ("interpretation.json", interpretation),
                       ("brief.json", brief)]:
        (folder / name).write_text(json.dumps(data), encoding="utf-8")
    (folder / "areas.csv").write_text(areas, encoding="utf-8")
    return folder


@pytest.fixture
def synthetic(tmp_path: Path) -> Path:
    return write_project(tmp_path / "synthetic")


@pytest.fixture(scope="session")
def tanfield_build(tmp_path_factory):
    folder = tmp_path_factory.mktemp("tanfield")
    for name in ["project.json", "brief.json", "areas.csv", "interpretation.json"]:
        shutil.copy(TANFIELD / name, folder / name)
    shutil.copytree(TANFIELD / "source", folder / "source")
    project = json.loads((folder / "project.json").read_text())
    project.pop("viewerData")
    (folder / "project.json").write_text(json.dumps(project))
    from spaceplanner.cli import build

    assert build(folder) == 0
    return folder
