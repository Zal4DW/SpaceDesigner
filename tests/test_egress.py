"""The entry and egress gate stops the build when a way in or out is missing."""

import json

import ezdxf
import pytest

from spaceplanner.cli import build
from spaceplanner.egress import MARK_LAYER


def _edit_openings(folder, change):
    path = folder / "interpretation.json"
    data = json.loads(path.read_text())
    change(data["openings"])
    path.write_text(json.dumps(data))


def _failed(folder):
    report = json.loads((folder / "outputs" / "entry_egress.json").read_text())
    assert not report["passed"]
    assert not (folder / "outputs" / "shell.json").exists()
    return {c["check"] for c in report["checks"] if c["status"] == "fail"}


def test_synthetic_gate_passes_and_marks_a_copy_of_the_base(synthetic):
    assert build(synthetic, plan=False) == 0
    report = json.loads((synthetic / "outputs" / "entry_egress.json").read_text())
    assert report["passed"]
    assert report["exitLabels"][0]["door"] == "EX-2"
    marked = ezdxf.readfile(synthetic / "outputs" / "entry_egress.dxf")
    assert len(marked.modelspace().query(f'LINE[layer=="{MARK_LAYER}"]')) == 2
    frozen = ezdxf.readfile(synthetic / "outputs" / "base" / "SYN_BASE_R01.dxf")
    assert MARK_LAYER not in frozen.layers


@pytest.mark.parametrize(("change", "failing"), [
    (lambda o: o[0].update(type="fire-exit"), {"entrances"}),
    (lambda o: o.pop(), {"egress doors", "exit labels matched"}),
    (lambda o: o[1].update(points=[[500, 6000], [500, 7000]]), {"on boundary"}),
    (lambda o: o[1].update(points=[[0, 6000], [0, 6600]]), {"clear width"}),
    (lambda o: o[1].update(type="door"), {"opening types", "egress doors",
                                          "exit labels matched"}),
])
def test_gate_failures_stop_the_build(synthetic, change, failing):
    _edit_openings(synthetic, change)
    assert build(synthetic, plan=False) == 2
    assert _failed(synthetic) == failing


def test_tanfield_entry_and_egress(tanfield_build):
    report = json.loads((tanfield_build / "outputs" / "entry_egress.json").read_text())
    assert report["passed"]
    assert [d["id"] for d in report["doors"] if d["type"] == "entrance-and-exit"] == ["F3-EX-O04"]
    assert sorted(lb["door"] for lb in report["exitLabels"]) == [
        "F3-EX-O01", "F3-EX-O02", "F3-EX-O03", "F3-EX-O04"]
    assert any("role as entrance-and-exit is assumed" in w for w in report["warnings"])
