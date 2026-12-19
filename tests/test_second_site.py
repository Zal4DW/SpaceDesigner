"""A second, unrelated site proves nothing in the pipeline depends on Tanfield."""

import json
import math
import shutil

import ezdxf
import pytest
from shapely.geometry import Point

from spaceplanner.cli import build, bundle_command
from spaceplanner.shell import derive_shell
from spaceplanner.views import entrance_view, propose_views

from .conftest import ROOT, TANFIELD

NOTTINGHAM = ROOT / "projects" / "nottingham-chapel-quarter"


def _copy(tmp_path):
    work = tmp_path / "cq"
    shutil.copytree(NOTTINGHAM, work, ignore=shutil.ignore_patterns("outputs", "*.pdf"))
    project = json.loads((work / "project.json").read_text())
    project["viewerData"] = "viewer/nottingham-chapel-quarter"
    (work / "project.json").write_text(json.dumps(project))
    return work


def test_nottingham_builds_an_empty_shell_with_site_data(tmp_path):
    work = _copy(tmp_path)
    assert build(work, plan=False) == 0
    data = work / "viewer" / "nottingham-chapel-quarter"
    shell = json.loads((data / "shell.json").read_text())
    site = json.loads((data / "site.json").read_text())
    assert sum(e["type"] == "external-glazing" for e in shell["edges"]) == 2
    assert len(shell["columns"]) >= 15
    assert site["title"] == "Chapel Quarter" and site["views"]
    # The exterior and photographs travel with the data, and the panorama says it is generated.
    assert (data / site["context"]["image"]).stat().st_size > 100_000
    assert site["context"]["generated"] is True
    assert all((data / ph["file"]).exists() for ph in site["photos"])
    assert not (work / "options").exists()
    gate = json.loads((work / "outputs" / "entry_egress.json").read_text())
    assert gate["passed"] and {c["check"] for c in gate["checks"]} >= {"entrances", "egress doors"}


def test_shell_views_stand_somewhere_walkable(synthetic):
    project = json.loads((synthetic / "project.json").read_text())
    doc = ezdxf.readfile(synthetic / "source" / "base.dxf")
    interpretation = json.loads((synthetic / "interpretation.json").read_text())
    shell = derive_shell(doc, interpretation, boundary_layer="A-DEMISE-REF",
                         column_layer=project["baseDrawing"]["columnLayer"])
    views = propose_views(shell)
    names = [v["name"] for v in views]
    assert names[0] == "Arrival" and "South glazing windows" in names
    for v in views:
        p = Point(v["at"])
        assert shell.boundary.buffer(-800).contains(p), v
        assert all(c.footprint(400).disjoint(p) for c in shell.columns), v
        assert math.dist(v["at"], v["look"]) > 1000


def test_every_site_gets_a_main_entrance_view_from_outside(synthetic, tmp_path):
    project = json.loads((synthetic / "project.json").read_text())
    doc = ezdxf.readfile(synthetic / "source" / "base.dxf")
    interpretation = json.loads((synthetic / "interpretation.json").read_text())
    shell = derive_shell(doc, interpretation, boundary_layer="A-DEMISE-REF",
                         column_layer=project["baseDrawing"]["columnLayer"])
    view = entrance_view(shell)
    assert view["id"] == "main-entrance"
    # Standing outside the door, looking at a point inside the space.
    assert not shell.boundary.contains(Point(view["at"]))
    assert shell.boundary.contains(Point(view["look"]))
    # The build writes it for the viewer, for Nottingham as for any other site.
    work = _copy(tmp_path)
    assert build(work, plan=False) == 0
    views = json.loads((work / "viewer" / "nottingham-chapel-quarter" / "views.json").read_text())
    assert views["entrance"]["opening"] == "CQ5W-EX-O01"
    assert views["entrance"]["name"] == "Main entrance"


def test_bundle_holds_both_sites_with_a_picker_list(tmp_path):
    work = _copy(tmp_path)
    assert build(work, plan=False) == 0
    out = tmp_path / "dist"
    assert bundle_command([work, TANFIELD], out) == 0
    sites = json.loads((out / "data" / "sites.json").read_text())["sites"]
    assert [s["id"] for s in sites] == ["nottingham-chapel-quarter", "tanfield-f3"]
    index = (out / "index.html").read_text()
    assert '<meta name="spaceplanner-site" content="nottingham-chapel-quarter">' in index
    assert (out / "canonmills.webp").exists()
    assert (out / "data" / "nottingham-chapel-quarter" / "site.json").exists()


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
