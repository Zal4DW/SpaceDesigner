import json
from pathlib import Path

import pytest
from PIL import Image

from spaceplanner.levels import LevelsError, derive_levels
from spaceplanner.samples import cut_samples

ROOT = Path(__file__).resolve().parents[1]


def test_levels_default_to_a_typical_storey_and_say_so():
    lv = derive_levels({"heightMm": 2700})
    assert lv["slabToSlabSource"] == "typical"
    assert lv["slabToSlabMm"] == 3800 and lv["ceilingZoneMm"] == 3800 - 300 - 150 - 2700


def test_levels_must_add_up():
    with pytest.raises(LevelsError, match="ceiling zone"):
        derive_levels({"heightMm": 3000, "levels": {"slabToSlabMm": 3300,
                                                    "slabToSlabSource": "estimated"}})


@pytest.mark.parametrize("project", ["tanfield-f3", "nottingham-chapel-quarter"])
def test_both_sites_state_slab_to_slab_with_evidence(project):
    interp = json.loads((ROOT / "projects" / project / "interpretation.json").read_text())
    lv = derive_levels(interp)
    assert lv["slabToSlabSource"] in {"brochure", "estimated", "typical"}
    assert lv["evidence"]


def test_samples_take_colours_and_grain_from_photographs(tmp_path):
    # A chequer of two greys under a cool cast, and a white ceiling under the same cast.
    img = Image.new("RGB", (200, 120), (200, 205, 215))
    for x in range(0, 200, 10):
        for y in range(60, 120, 10):
            img.putpixel((x, y), (0, 0, 0))
            shade = (120, 122, 128) if ((x // 10 + y // 10) % 2) else (90, 92, 98)
            for dx in range(10):
                for dy in range(10):
                    img.putpixel((x + dx, y + dy), shade)
    (tmp_path / "photo.png").parent.mkdir(exist_ok=True)
    img.save(tmp_path / "photo.png")
    specs = [{"surface": "floor", "photo": "photo.png", "region": [0, 60, 200, 120],
              "pattern": "checker", "grain": True},
             {"surface": "ceiling", "photo": "photo.png", "region": [0, 0, 200, 50],
              "whiteReference": True}]
    out = cut_samples(tmp_path, specs, tmp_path)
    floor, ceiling = out
    assert ceiling["colour"] == "#eeeeee"
    light, dark = floor["tones"]
    assert light > dark  # lighter tone first
    # White balance removes the blue cast: corrected tones are neutral grey.
    r, _g, b = (int(dark[i:i + 2], 16) for i in (1, 3, 5))
    assert abs(r - b) <= 3
    assert (tmp_path / floor["grain"]).exists()
