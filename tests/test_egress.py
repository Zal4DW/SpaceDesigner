"""The entry and egress gate stops the build when a way in or out is missing."""

import json

import ezdxf
import pytest

from spaceplanner.cli import build
from spaceplanner.egress import (
    MARK_LAYER,
    TRAVEL_LAYER,
    exit_capacity,
    load_profile,
    required_exits,
)

ADB = load_profile("england-adb-vol2")


def _edit(folder, change):
    path = folder / "interpretation.json"
    data = json.loads(path.read_text())
    change(data)
    path.write_text(json.dumps(data))


def _report(folder):
    return json.loads((folder / "outputs" / "entry_egress.json").read_text())


def _failed(folder):
    report = _report(folder)
    assert not report["passed"]
    assert not (folder / "outputs" / "shell.json").exists()
    return {c["check"] for c in report["checks"] if c["status"] == "fail"}


def test_rule_tables():
    assert [required_exits(n, ADB) for n in (60, 61, 600, 601)] == [1, 2, 2, 3]
    assert [exit_capacity(w, ADB) for w in (700, 750, 849, 850, 1050, 1500)] == \
        [0, 60, 60, 110, 220, 300]


def test_synthetic_gate_passes_and_marks_a_copy_of_the_base(synthetic):
    assert build(synthetic, plan=False) == 0
    report = _report(synthetic)
    assert report["passed"]
    assert report["occupancy"] == {"design": 56, "byArea": 56, "employees": 8, "areaM2": 336.0}
    assert report["exitLabels"][0]["door"] == "EX-2"
    travel = report["travel"]
    assert 0 < travel["worstTravelM"] <= 45
    assert travel["worstDirectM"] <= travel["worstTravelM"] + 0.01
    marked = ezdxf.readfile(synthetic / "outputs" / "entry_egress.dxf")
    assert len(marked.modelspace().query(f'LINE[layer=="{MARK_LAYER}"]')) == 2
    assert TRAVEL_LAYER in marked.layers
    frozen = ezdxf.readfile(synthetic / "outputs" / "base" / "SYN_BASE_R01.dxf")
    assert MARK_LAYER not in frozen.layers
    release = json.loads((synthetic / "outputs" / "release.json").read_text())
    assert release["gates"] == {"base": True, "entryAndEgress": True}
    assert "entry_egress.dxf" in {f["path"] for f in release["files"]}


@pytest.mark.parametrize(("change", "failing"), [
    # No entrance.
    (lambda d: d["openings"][0].update(type="fire-exit"), {"entrances"}),
    # One exit left: the label is orphaned and the far corners have one direction only.
    (lambda d: d["openings"].pop(), {"exit labels matched", "one-direction travel",
                                     "one-direction direct distance"}),
    # A jamb off the boundary.
    (lambda d: d["openings"][1].update(points=[[500, 6000], [500, 7000]]), {"on boundary"}),
    # Too narrow.
    (lambda d: d["openings"][1].update(points=[[0, 6000], [0, 6600]]), {"clear width"}),
    # A plain door does not count as an exit.
    (lambda d: d["openings"][1].update(type="door"),
     {"exit labels matched", "one-direction travel", "one-direction direct distance"}),
    # Unknown type.
    (lambda d: d["openings"][1].update(type="hatch"),
     {"opening types", "exit labels matched", "one-direction travel",
      "one-direction direct distance"}),
    # More people than the exits can take with the widest discounted.
    (lambda d: d.setdefault("egress", {}).update(designOccupancy=200),
     {"exit capacity"}),
    # Over 600 people needs three exits.
    (lambda d: d.setdefault("egress", {}).update(designOccupancy=601),
     {"egress doors", "exit capacity"}),
])
def test_gate_failures_stop_the_build(synthetic, change, failing):
    _edit(synthetic, change)
    assert build(synthetic, plan=False) == 2
    assert _failed(synthetic) == failing


def test_travel_limits_fail_a_long_floor(tmp_path):
    from .conftest import write_project

    folder = write_project(tmp_path / "long", width_mm=80000)
    _edit(folder, lambda d: d["openings"][1].update(points=[[0, 6000], [0, 7000]]))
    assert build(folder, plan=False) == 2
    failed = _failed(folder)
    assert {"travel distance", "direct distance"} <= failed


def test_tanfield_entry_and_egress(tanfield_build):
    report = _report(tanfield_build)
    assert report["passed"], report["checks"]
    assert report["profile"]["name"] == "scotland-nondomestic"
    assert report["occupancy"]["design"] == 110
    doors = {d["id"]: d for d in report["doors"]}
    assert [i for i, d in doors.items() if d["type"] == "entrance-and-exit"] == ["F3-EX-O04"]
    # Every door's width now comes from its swing in the base drawing.
    assert {d["widthFrom"] for d in doors.values()} == {"door swing in the base"}
    assert doors["F3-EX-O04"]["leafMm"] == pytest.approx(950, abs=5)
    assert doors["F3-EX-O02"]["leafMm"] == pytest.approx(898, abs=5)
    assert sorted(lb["door"] for lb in report["exitLabels"]) == [
        "F3-EX-O01", "F3-EX-O02", "F3-EX-O03", "F3-EX-O04"]
    travel = report["travel"]
    assert travel["worstTravelM"] < 20
    assert travel["worstSingleDirectionM"] < 18
    # Only the unverified-profile warning remains; no assumed widths, positions or roles.
    assert len(report["warnings"]) == 1 and "not verified" in report["warnings"][0]


def test_sliver_behind_a_column_is_not_cut_off(synthetic):
    # A column 30 mm off the east wall leaves a gap no one can stand in.
    _edit(synthetic, lambda d: d.update(columns=[
        {"id": "C-EDGE", "centre": [23720, 7000], "shape": "round", "displayRadiusMm": 250,
         "evidence": "test"}]))
    assert build(synthetic, plan=False) == 0
    assert _report(synthetic)["travel"]["unreachableCells"] == 0
