import json
import re
import shutil

import pytest
from shapely.geometry import Polygon

from spaceplanner.cli import build

from .conftest import TANFIELD


def test_synthetic_project_builds_its_shell(synthetic):
    assert build(synthetic, plan=False) == 0
    shell = json.loads((synthetic / "outputs" / "shell.json").read_text())
    assert len(shell["columns"]) == 2  # circles detected on the column layer
    assert {e["type"] for e in shell["edges"]} == {"wall", "external-glazing"}
    assert Polygon(shell["boundary"]).area == pytest.approx(336.0)
    # With no PDF contract the viewer origin is the centre of the boundary.
    xs = [p[0] for p in shell["boundary"]]
    assert min(xs) == pytest.approx(-max(xs))
    schedule = json.loads((synthetic / "outputs" / "schedule.json").read_text())
    assert schedule["suiteSqFt"] == round(336.0 / 0.09290304)


def test_failed_base_check_stops_the_run(synthetic):
    project = json.loads((synthetic / "project.json").read_text())
    project["baseDrawing"]["expectedAreaM2"] = 400.0
    (synthetic / "project.json").write_text(json.dumps(project))
    assert build(synthetic, plan=False) == 2
    assert not (synthetic / "outputs" / "shell.json").exists()


@pytest.fixture(scope="module")
def tanfield_build(tmp_path_factory):
    folder = tmp_path_factory.mktemp("tanfield")
    for name in ["project.json", "brief.json", "areas.csv", "interpretation.json"]:
        shutil.copy(TANFIELD / name, folder / name)
    shutil.copytree(TANFIELD / "source", folder / "source")
    project = json.loads((folder / "project.json").read_text())
    project.pop("viewerData")
    (folder / "project.json").write_text(json.dumps(project))
    assert build(folder) == 0
    return folder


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
    assert len(shell["columns"]) == 8
    assert (tanfield_build / "outputs" / "shell_plan.png").exists()


def test_tanfield_schedule_headroom(tanfield_build):
    schedule = json.loads((tanfield_build / "outputs" / "schedule.json").read_text())
    # Method section 2: the suite is about 812 sq ft above the revised target.
    assert schedule["headroomOverGenerousSqFt"] == pytest.approx(812, abs=1)
