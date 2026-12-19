import json
import re

import ezdxf
import pytest
from shapely.geometry import Polygon

from spaceplanner.checks import geometry_checks
from spaceplanner.cli import build
from spaceplanner.option import build_option
from spaceplanner.shell import derive_shell

from .conftest import TANFIELD, write_project


def _checks(folder, option="OPTION_A_R01"):
    return json.loads((folder / "outputs" / option / "checks.json").read_text())


def test_synthetic_project_builds_clean(synthetic):
    assert build(synthetic, plan=False) == 0
    result = _checks(synthetic)
    failed = [c for c in result["checks"] if c["status"] == "fail"]
    assert not failed, failed
    objects = json.loads((synthetic / "outputs" / "OPTION_A_R01" / "objects.json").read_text())
    classes = {o["class"] for o in objects["objects"]}
    assert {"IfcSpace", "IfcWall", "IfcDoor", "IfcOpeningElement", "IfcFurniture"} <= classes
    shell = json.loads((synthetic / "outputs" / "shell.json").read_text())
    assert len(shell["columns"]) == 2  # detected circles
    assert {e["type"] for e in shell["edges"]} == {"wall", "external-glazing"}
    # With no PDF contract the viewer origin is the centre of the boundary.
    xs = [p[0] for p in shell["boundary"]]
    assert min(xs) == pytest.approx(-max(xs))


def test_overlapping_rooms_and_blocked_exit_fail(tmp_path):
    rooms = [
        {"ref": "a", "name": "A", "function": "meeting", "schedule": "meeting",
         "enclosure": "enclosed", "partition": "solid", "capacity": 6,
         "rect": [8000, 9000, 14000, 14000], "door": {"side": "S", "at": 0.5}},
        {"ref": "b", "name": "B", "function": "work", "schedule": "work",
         "rect": [12000, 2000, 20000, 10000]},
    ]
    folder = write_project(tmp_path / "bad", rooms=rooms)
    assert build(folder, plan=False) == 1
    status = {c["check"]: c["status"] for c in _checks(folder)["checks"]}
    assert status["rooms do not overlap"] == "fail"
    assert status["exit clearance kept"] == "fail"
    assert status["enclosed rooms clear of columns"] == "pass"


def test_unplaceable_kit_is_reported(tmp_path):
    rooms = [{"ref": "tiny", "name": "Tiny", "function": "meeting", "schedule": "meeting",
              "enclosure": "enclosed", "partition": "glazed", "capacity": 12,
              "rect": [18000, 10000, 21000, 13000], "door": {"side": "W", "at": 0.5},
              "kits": [{"kit": "meetingTable", "seats": 12, "strategy": "centre"}]}]
    folder = write_project(tmp_path / "tiny", rooms=rooms)
    assert build(folder, plan=False) == 1
    status = {c["check"]: c for c in _checks(folder)["checks"]}
    assert status["all kits placed"]["status"] == "fail"
    assert status["capacity Tiny"]["status"] == "fail"


@pytest.fixture(scope="module")
def tanfield_build(tmp_path_factory):
    folder = tmp_path_factory.mktemp("tanfield")
    import shutil
    for name in ["project.json", "brief.json", "areas.csv", "interpretation.json"]:
        shutil.copy(TANFIELD / name, folder / name)
    shutil.copytree(TANFIELD / "source", folder / "source")
    shutil.copytree(TANFIELD / "options", folder / "options")
    project = json.loads((folder / "project.json").read_text())
    project.pop("viewerData")
    (folder / "project.json").write_text(json.dumps(project))
    assert build(folder, plan=False) == 0
    return folder


def test_tanfield_option_a_passes(tanfield_build):
    result = _checks(tanfield_build)
    assert result["summary"]["fail"] == 0
    status = {c["check"]: c["status"] for c in result["checks"]}
    for name in ["hiding proposals restores the base", "object references resolve",
                 "route from entrance", "work points", "exit clearance kept"]:
        assert status[name] == "pass", name
    warned = [c["check"] for c in result["checks"] if c["status"] == "warn"]
    assert warned == ["schedule: Circulation and partitions"]


def test_tanfield_shell_matches_the_base_and_viewer(tanfield_build):
    shell = json.loads((tanfield_build / "outputs" / "shell.json").read_text())
    boundary = Polygon(shell["boundary"])
    assert boundary.area == pytest.approx(656.19, abs=0.01)
    # The method 1.2 viewer footprint is a simplified rendering face of 660.30 m2.
    app = (TANFIELD.parents[1] / "viewer" / "app.js").read_text()
    pts = re.search(r"const floorPts=.*?arr\(\[(.*?)\]\);", app).group(1)
    s = 200 * 25.4 / 72 / 1000
    viewer = Polygon([((float(x) - 500) * s, (float(y) - 440) * s)
                      for x, y in re.findall(r"\[([\d.]+),([\d.]+)\]", pts)])
    assert viewer.area == pytest.approx(660.30, abs=0.05)
    # The viewer bridges the 1.27 m deep column recesses in the core wall.
    assert boundary.hausdorff_distance(viewer) < 1.3
    kinds = [e["type"] for e in shell["edges"]]
    assert kinds.count("external-glazing") == 4
    assert kinds.count("atrium-glazing") == 14


def test_option_dxf_layers_and_xdata(tanfield_build):
    doc = ezdxf.readfile(tanfield_build / "outputs" / "OPTION_A_R01" / "OPTION_A_R01.dxf")
    for name in ["A-EXIST-PRIMARY", "A-EXIST-FINE", "S-COLUMNS", "A-DEMISE-REF",
                 "A-CORE-LABELS"]:
        assert doc.layers.get(name).is_locked()
    tagged = [e for e in doc.modelspace() if e.has_xdata("SPACEPLANNER")]
    assert tagged and all(e.dxf.layer not in {"A-EXIST-PRIMARY", "S-COLUMNS"} for e in tagged)


def test_geometry_checks_catch_a_column_clash():
    doc = ezdxf.readfile(TANFIELD / "source" / "Tanfield F3 - Existing outline plan.dxf")
    interpretation = json.loads((TANFIELD / "interpretation.json").read_text())
    shell = derive_shell(doc, interpretation, boundary_layer="A-DEMISE-REF",
                         column_layer="S-COLUMNS")
    spec = json.loads((TANFIELD / "options" / "option-a.json").read_text())
    # Pull client room 1 east onto the column in the east wall.
    for room in spec["rooms"]:
        if room["ref"] == "meet1":
            room["rect"] = [33700, 18100, 40362, 22000]
            room["kits"] = []
    design = build_option(spec, shell)
    status = {c["check"]: c["status"] for c in geometry_checks(design)}
    assert status["enclosed rooms clear of columns"] == "fail"
