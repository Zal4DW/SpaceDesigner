"""The entry and egress gate stops the build when a way in or out is missing."""

import json

import ezdxf
import pytest

from spaceplanner.cli import build
from spaceplanner.egress import (
    MARK_LAYER,
    TRAVEL_LAYER,
    door_minimum,
    exit_capacity,
    load_profile,
    required_exits,
)

ADB = load_profile("england-adb-vol2")
SCOT = load_profile("scotland-nondomestic")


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


def test_scottish_rules():
    assert [door_minimum(n, SCOT) for n in (40, 100, 101, 225)] == [800, 800, 850, 850]
    assert door_minimum(100, ADB) is None
    assert SCOT["directDistanceFactor"] is None and SCOT["divergencePerMetreDeg"] == 2.5


def test_divergence_allowance_shrinks_with_distance_travelled(synthetic):
    from spaceplanner.egress import travel_analysis
    from spaceplanner.shell import derive_shell

    interpretation = json.loads((synthetic / "interpretation.json").read_text())
    # Two exits side by side on one wall: from the far side they look the same way.
    interpretation["openings"][1].update(points=[[14000, 14000], [13000, 14000]])
    doc = ezdxf.readfile(synthetic / "source" / "base.dxf")
    shell = derive_shell(doc, interpretation, boundary_layer="A-DEMISE-REF",
                         column_layer="S-COLUMNS")
    doors = shell.openings
    # An exit within the one-direction limit always satisfies the rule, so shorten the
    # limit to bring the divergence test into play.
    base = {**SCOT, "travelOneDirectionM": 3}
    lenient = travel_analysis(shell, doors, {**base, "divergencePerMetreDeg": 2.5}, 400, 1200)
    strict = travel_analysis(shell, doors, {**base, "divergencePerMetreDeg": 60.0}, 400, 1200)
    assert strict["divergenceShortCells"] > lenient["divergenceShortCells"]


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
    # No assumed widths, positions or roles, and the Scottish figures are verified.
    assert report["warnings"] == []
    assert report["travel"]["minPassageMm"] == 1200  # Scottish escape route width
    widths = next(c for c in report["checks"] if c["check"] == "clear width")["detail"]
    assert "F3-EX-O02 823/800 mm" in widths


def test_sliver_behind_a_column_is_not_cut_off(synthetic):
    # A column tucked into a corner leaves a pocket no one can stand in.
    _edit(synthetic, lambda d: d.update(columns=[
        {"id": "C-EDGE", "centre": [23700, 300], "shape": "round", "displayRadiusMm": 250,
         "evidence": "test"}]))
    assert build(synthetic, plan=False) == 0
    assert _report(synthetic)["travel"]["unreachableCells"] == 0


def _add_arcs(folder, arcs):
    """Draw door swings into the source base and refresh its recorded hash."""
    from spaceplanner.base import sha256

    src = folder / "source" / "base.dxf"
    doc = ezdxf.readfile(src)
    for centre, radius, start, end in arcs:
        doc.modelspace().add_arc(centre, radius, start, end,
                                 dxfattribs={"layer": "A-EXIST-PRIMARY"})
    doc.saveas(src)
    project = json.loads((folder / "project.json").read_text())
    project["baseDrawing"]["sourceSha256"] = sha256(src)
    (folder / "project.json").write_text(json.dumps(project))


def test_pair_of_leaves_counts_both(synthetic):
    # A 1,600 mm opening on the west wall with two 800 mm leaves swinging outwards.
    _edit(synthetic, lambda d: d["openings"][1].update(points=[[0, 5600], [0, 7200]]))
    _add_arcs(synthetic, [((0, 5600), 800, 90, 180), ((0, 7200), 800, 180, 270)])
    assert build(synthetic, plan=False) == 0
    door = {d["id"]: d for d in _report(synthetic)["doors"]}["EX-2"]
    assert door["leaves"] == [800.0, 800.0]
    assert door["clearWidthMm"] == 1600 - 2 * 75


def test_entrance_only_below_exit_width_is_a_warning(synthetic):
    def change(d):
        d["openings"][0].update(type="entrance", points=[[11000, 14000], [10300, 14000]])
        d["openings"].append({"id": "EX-3", "type": "fire-exit", "name": "East exit",
                              "points": [[24000, 6000], [24000, 7000]], "evidence": "test"})
    _edit(synthetic, change)
    assert build(synthetic, plan=False) == 0
    assert any("entrance only, 700 mm" in w for w in _report(synthetic)["warnings"])


def test_a_swing_belongs_to_one_opening_only(synthetic):
    # EX-2 is a pair of leaves given by points; EX-3 is placed from a label beside it
    # and must not borrow one of EX-2's leaves.
    def change(d):
        d["openings"][1].update(points=[[0, 5600], [0, 7200]])
        d["openings"].append({"id": "EX-3", "type": "door", "name": "Store",
                              "label": [300, 8200], "widthMm": 900, "widthAssumed": True,
                              "evidence": "test"})
    _edit(synthetic, change)
    _add_arcs(synthetic, [((0, 5600), 800, 90, 180), ((0, 7200), 800, 180, 270)])
    assert build(synthetic, plan=False) == 0
    doors = {d["id"]: d for d in _report(synthetic)["doors"]}
    assert doors["EX-2"]["leaves"] == [800.0, 800.0]
    assert doors["EX-3"]["leaves"] == []
    assert [d["id"] for d in _report(synthetic)["doors"]] == ["EX-1", "EX-2", "EX-3"]


def test_plan_draws_a_clearance_zone_cut_in_two(synthetic, tmp_path, monkeypatch):
    import ezdxf as dxf
    from shapely.geometry import MultiPolygon, box

    from spaceplanner.plan import plot_shell
    from spaceplanner.shell import Shell, derive_shell

    interpretation = json.loads((synthetic / "interpretation.json").read_text())
    doc = dxf.readfile(synthetic / "source" / "base.dxf")
    shell = derive_shell(doc, interpretation, boundary_layer="A-DEMISE-REF",
                         column_layer="S-COLUMNS")
    split = MultiPolygon([box(9000, 12500, 10000, 14000), box(10500, 12500, 11500, 14000)])
    monkeypatch.setattr(Shell, "exit_zones", lambda self: [(self.openings[0], split)])
    plot_shell(shell, doc, tmp_path / "p.png", None, title="T", subtitle="S", footer="F",
               notes=[])
    assert (tmp_path / "p.png").exists()
