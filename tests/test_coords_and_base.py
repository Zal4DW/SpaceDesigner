import math
import shutil

import pytest

from spaceplanner.base import BaseDrawingError, check_base, freeze, sha256
from spaceplanner.brief import load_schedule
from spaceplanner.coords import Transform, m2_to_sqft, mm_per_point, sqft_to_m2

from .conftest import TANFIELD


def test_method_coordinate_contract():
    s = mm_per_point(200)
    assert s == pytest.approx(5080 / 72)
    t = Transform.from_pdf_points(crop_origin_pt=(190, 710), model_origin_pt=(500, 440),
                                  mm_per_point=s)
    # Method 5.2: X3D = (Xcad - 310 s)/1000 and Z3D = (270 s - Ycad)/1000.
    assert t.origin_x_mm == pytest.approx(310 * s)
    assert t.origin_y_mm == pytest.approx(270 * s)
    # A PDF point through both routes lands in the same place.
    x_pt, y_pt = 427, 441
    cad = ((x_pt - 190) * s, (710 - y_pt) * s)
    direct = ((x_pt - 500) * s / 1000, (y_pt - 440) * s / 1000)
    assert t.to_3d(*cad) == pytest.approx(direct)
    assert t.to_cad(*t.to_3d(*cad)) == pytest.approx(cad)
    assert 124.68 * s == pytest.approx(8796.87, abs=0.01)


def test_rotation_carries_across_the_y_flip():
    t = Transform(0, 0)
    for angle in (0, 30, 90, 135, -45):
        a = math.radians(angle)
        x, z = t.to_3d(math.cos(a) * 1000, math.sin(a) * 1000)
        phi = Transform.rotation_y(angle)
        # Three.js rotation.y maps local +X to (cos phi, -sin phi) in XZ.
        assert (x, z) == pytest.approx((math.cos(phi), -math.sin(phi)))


def test_area_units_and_schedule_totals():
    assert sqft_to_m2(1) == 0.09290304
    assert m2_to_sqft(sqft_to_m2(7062)) == pytest.approx(7062)
    schedule = load_schedule(TANFIELD / "areas.csv")
    assert schedule.initial_total == 4770
    assert schedule.generous_total == 6250
    assert schedule.summary()["generousM2"] == pytest.approx(580.64, abs=0.01)


def test_tanfield_base_checks_pass(tmp_path):
    frozen = freeze(TANFIELD / "source" / "Tanfield F3 - Existing outline plan.dxf", tmp_path,
                    frozen_name="BASE_R01.dxf", revision="R01",
                    expected_sha256="e9828ce42f8ceee8722b1137a5eb943324c2f51b80497ee035537fa6ec96bc95")
    result = check_base(frozen.path, boundary_layer="A-DEMISE-REF",
                        expected_layers=["A-EXIST-PRIMARY", "A-EXIST-FINE", "S-COLUMNS",
                                         "A-DEMISE-REF", "A-CORE-LABELS"],
                        expected_area_m2=656.19)
    assert result["passed"], result["checks"]
    assert result["boundary"]["vertices"] == 68
    assert result["boundary"]["areaM2"] == pytest.approx(656.19, abs=0.01)
    assert sum(result["entities"].values()) == 5108
    assert result["entitiesWithXdata"] == 0


def test_frozen_revision_is_never_overwritten(tmp_path):
    source = tmp_path / "a.dxf"
    shutil.copy(TANFIELD / "source" / "Tanfield F3 - Existing outline plan.dxf", source)
    frozen = freeze(source, tmp_path / "out", frozen_name="BASE_R01.dxf", revision="R01")
    assert frozen.sha256 == sha256(source)
    # The same content may be frozen again.
    freeze(source, tmp_path / "out", frozen_name="BASE_R01.dxf", revision="R01")
    source.write_bytes(source.read_bytes() + b"\n999\nchanged\n")
    with pytest.raises(BaseDrawingError):
        freeze(source, tmp_path / "out", frozen_name="BASE_R01.dxf", revision="R01")
    with pytest.raises(BaseDrawingError):
        freeze(source, tmp_path / "out2", frozen_name="BASE_R01.dxf", revision="R01",
                expected_sha256=frozen.sha256)
