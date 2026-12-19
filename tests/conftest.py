"""Shared fixtures: a small synthetic project proves the pipeline is not Tanfield-specific."""

from __future__ import annotations

import json
from pathlib import Path

import ezdxf
import pytest

ROOT = Path(__file__).resolve().parents[1]
TANFIELD = ROOT / "projects" / "tanfield-f3"


def make_base_dxf(path: Path) -> None:
    """A 24 x 14 m rectangular floor with one glazed side and two round columns."""
    doc = ezdxf.new("R2018", setup=True)
    doc.header["$INSUNITS"] = 4
    for name in ["A-EXIST-PRIMARY", "S-COLUMNS", "A-DEMISE-REF"]:
        doc.layers.new(name)
    msp = doc.modelspace()
    corners = [(0, 0), (24000, 0), (24000, 14000), (0, 14000)]
    for a, b in zip(corners, corners[1:] + corners[:1]):
        msp.add_line(a, b, dxfattribs={"layer": "A-EXIST-PRIMARY"})
    msp.add_lwpolyline(corners, close=True, dxfattribs={"layer": "A-DEMISE-REF"})
    msp.add_circle((8000, 7000), 300, dxfattribs={"layer": "S-COLUMNS"})
    msp.add_circle((16000, 7000), 300, dxfattribs={"layer": "S-COLUMNS"})
    doc.saveas(path)


def write_project(folder: Path, *, rooms: list[dict] | None = None) -> Path:
    (folder / "source").mkdir(parents=True)
    (folder / "options").mkdir()
    dxf = folder / "source" / "base.dxf"
    make_base_dxf(dxf)
    from spaceplanner.base import sha256

    project = {
        "project": "Synthetic", "brief": "brief.json", "areaSchedule": "areas.csv",
        "baseDrawing": {"source": "source/base.dxf", "sourceSha256": sha256(dxf),
                        "revision": "R01", "frozenName": "SYN_BASE_R01.dxf",
                        "status": "Provisional concept", "responsible": "test",
                        "existingLayers": ["A-EXIST-PRIMARY", "S-COLUMNS", "A-DEMISE-REF"],
                        "boundaryLayer": "A-DEMISE-REF", "columnLayer": "S-COLUMNS",
                        "expectedAreaM2": 336.0},
        "geometry": {"heightM": 2.7},
        "interpretation": "interpretation.json",
        "options": ["options/option-a.json"],
        "outputs": "outputs",
        "presentation": {"title": "SYNTHETIC"},
    }
    interpretation = {
        "heightMm": 2700, "detectColumns": True,
        "edgeRuns": [{"type": "external-glazing", "name": "South glazing",
                      "points": [[0, 0], [24000, 0]]}],
        "openings": [{"id": "EX-1", "type": "entrance", "name": "Entrance",
                      "points": [[11000, 14000], [10000, 14000]], "evidence": "test"}],
    }
    brief = {"employees": 8, "workPoints": 8,
             "rooms": [{"function": "meeting", "count": 1, "capacity": 6}]}
    areas = ("key,activity,initial_sqft,generous_sqft\n"
             "work,Work area,600,900\nmeeting,Meeting,150,260\n"
             "circulation,Circulation,500,3000\n")
    option = {
        "option": "A", "revision": "R01", "idPrefix": "SYN-A", "title": "Test option",
        "issueStatus": "Provisional concept",
        "rooms": rooms or [
            {"ref": "work", "name": "Desks", "function": "work", "schedule": "work",
             "band": {"run": "South glazing", "along": [500, 15000], "across": [0, 6500]},
             "kits": [{"kit": "deskBank", "count": 2, "strategy": "rows", "marginMm": 900}]},
            {"ref": "meet", "name": "Meeting", "function": "meeting", "schedule": "meeting",
             "enclosure": "enclosed", "partition": "glazed", "capacity": 6,
             "rect": [18000, 9000, 24000, 14000], "door": {"side": "W", "at": 0.3},
             "kits": [{"kit": "meetingTable", "seats": 6, "strategy": "centre"}]},
        ],
        "views": [{"id": "v1", "name": "Desks", "detail": "", "at": [12000, 9000],
                   "look": [4000, 3000]}],
    }
    for name, data in [("project.json", project), ("interpretation.json", interpretation),
                       ("brief.json", brief), ("options/option-a.json", option)]:
        (folder / name).write_text(json.dumps(data), encoding="utf-8")
    (folder / "areas.csv").write_text(areas, encoding="utf-8")
    return folder


@pytest.fixture
def synthetic(tmp_path: Path) -> Path:
    return write_project(tmp_path / "synthetic")
