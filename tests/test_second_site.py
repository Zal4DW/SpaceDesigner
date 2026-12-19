"""A second, unrelated building (Chapel Quarter, Nottingham) and the generic pieces it needed."""

import json
import math
import shutil

import pytest
from shapely.geometry import LineString, Point

from spaceplanner.cli import build
from spaceplanner.views import propose_views

from .conftest import ROOT, write_project

NOTTINGHAM = ROOT / "projects" / "nottingham-chapel-quarter"


def test_nottingham_builds_with_no_failed_checks(tmp_path):
    folder = tmp_path / "ntm"
    shutil.copytree(NOTTINGHAM, folder, ignore=shutil.ignore_patterns("outputs", "*.pdf"))
    project = json.loads((folder / "project.json").read_text())
    project["viewerData"] = "viewer"
    (folder / "project.json").write_text(json.dumps(project))
    assert build(folder, plan=False) == 0
    checks = json.loads((folder / "outputs" / "OPTION_A_R01" / "checks.json").read_text())
    assert checks["summary"]["fail"] == 0
    shell = json.loads((folder / "viewer" / "shell.json").read_text())
    assert {e["type"] for e in shell["edges"]} == {"wall", "external-glazing"}
    assert len(shell["columns"]) >= 10
    site = json.loads((folder / "viewer" / "site.json").read_text())
    assert site["title"] == "Chapel Quarter"
    design = json.loads((folder / "viewer" / "option-a.json").read_text())
    assert design["views"][0]["id"] == "design-entry"


def _angled_project(tmp_path):
    """A rectangle set at 30 degrees, with an enclosed room as a band off the glazing."""
    rooms = [{"ref": "meet", "name": "Meeting", "function": "meeting", "schedule": "meeting",
              "enclosure": "enclosed", "partition": "glazed", "capacity": 6,
              "band": {"run": "South glazing", "along": [17000, 22500], "across": [5000, 9500]},
              "door": {"side": "S", "at": 0.5},
              "kits": [{"kit": "meetingTable", "seats": 6, "strategy": "centre"}]},
             {"ref": "work", "name": "Desks", "function": "work", "schedule": "work",
              "band": {"run": "South glazing", "along": [1000, 14000], "across": [0, 6000]},
              "kits": [{"kit": "deskBank", "count": 2, "strategy": "rows", "marginMm": 900}]}]
    return write_project(tmp_path / "angled", rooms=rooms, rotate_deg=30)


def test_door_sits_on_its_own_room_edge_when_the_room_is_angled(tmp_path):
    import ezdxf

    from spaceplanner.option import build_option
    from spaceplanner.shell import derive_shell

    folder = _angled_project(tmp_path)
    doc = ezdxf.readfile(folder / "source" / "base.dxf")
    interpretation = json.loads((folder / "interpretation.json").read_text())
    shell = derive_shell(doc, interpretation, boundary_layer="A-DEMISE-REF",
                         column_layer="S-COLUMNS")
    spec = json.loads((folder / "options" / "option-a.json").read_text())
    design = build_option(spec, shell)
    room = next(r for r in design.rooms if r.ref == "meet")
    door = design.doors[0]
    mid = Point((door.a[0] + door.b[0]) / 2, (door.a[1] + door.b[1]) / 2)
    assert room.polygon.exterior.distance(mid) < 1
    assert math.dist(door.a, door.b) == pytest.approx(1000)
    probe = Point(mid.x + door.inward[0] * 300, mid.y + door.inward[1] * 300)
    assert room.polygon.contains(probe)
    assert door.host_wall_id is not None
    assert build(folder, plan=False) == 0


def test_auto_views_stand_somewhere_walkable(tmp_path):
    import ezdxf

    from spaceplanner.option import build_option
    from spaceplanner.shell import derive_shell

    folder = _angled_project(tmp_path)
    doc = ezdxf.readfile(folder / "source" / "base.dxf")
    interpretation = json.loads((folder / "interpretation.json").read_text())
    shell = derive_shell(doc, interpretation, boundary_layer="A-DEMISE-REF",
                         column_layer="S-COLUMNS")
    design = build_option(json.loads((folder / "options" / "option-a.json").read_text()), shell)
    views = propose_views(design)
    assert views and views[0]["id"] == "design-entry"
    for v in views:
        at = Point(v["at"])
        assert shell.boundary.contains(at)
        assert all(not f.footprint.contains(at) for f in design.furniture)
        assert all(LineString([p.a, p.b]).distance(at) > 200 for p in design.partitions)
        assert math.dist(v["at"], v["look"]) > 1000


def test_extract_recovers_scale_boundary_and_columns(tmp_path):
    pymupdf = pytest.importorskip("pymupdf")
    from spaceplanner.extract import extract

    # A 60 x 40 point demise (blue) and a second calibration demise, at 100 mm per point.
    doc = pymupdf.open()
    page = doc.new_page(width=300, height=200)
    blue = (0.0, 0.81, 1.0)
    demise = [(50, 50), (110, 50), (110, 90), (50, 90)]
    other = [(150, 50), (200, 50), (200, 100), (150, 100)]
    for poly in (demise, other):
        shape = page.new_shape()
        shape.draw_polyline(poly + [poly[0]])
        shape.finish(fill=blue, color=None, closePath=True)
        shape.commit()
    shape = page.new_shape()
    for a, b in zip(demise, demise[1:] + demise[:1]):
        shape.draw_line(a, b)
    shape.draw_rect(pymupdf.Rect(70, 60, 74.5, 64.5))  # a 450 mm column
    shape.finish(color=(0, 0, 0), width=0.2)
    shape.commit()
    (tmp_path / "source").mkdir()
    doc.save(tmp_path / "source" / "plan.pdf")
    cfg = {"pdf": "source/plan.pdf", "pageIndex": 0, "cropPt": [40, 40, 120, 100],
           "demise": {"fill": list(blue), "near": [50, 50]},
           "calibration": [{"label": "A", "fill": list(blue), "near": [50, 50], "areaM2": 24.0},
                           {"label": "B", "fill": list(blue), "near": [150, 50], "areaM2": 25.0}],
           "output": "source/base.dxf", "report": "source/extraction.json"}
    report = extract(tmp_path, cfg)
    assert report["scale"]["mmPerPt"] == pytest.approx(100, rel=1e-3)
    assert report["boundary"]["areaM2"] == pytest.approx(24.0, rel=1e-3)
    assert report["boundary"]["extentMm"] == [6000, 4000]
    cols = report["columnCandidates"]
    assert len(cols) == 1 and cols[0]["sideMm"] == pytest.approx(450, abs=5)
    # CAD origin is the crop's lower left, +Y page up.
    assert cols[0]["centre"] == pytest.approx([3225, 3775], abs=5)
    from spaceplanner.base import check_base
    base = check_base(tmp_path / "source" / "base.dxf", boundary_layer="A-DEMISE-REF",
                      expected_layers=["A-EXIST-PRIMARY", "S-COLUMNS", "A-DEMISE-REF"],
                      expected_area_m2=24.0)
    assert base["passed"], [c for c in base["checks"] if c["status"] != "pass"]
    assert json.loads((tmp_path / "source" / "extraction.json").read_text())["boundary"]["vertices"] == 4
