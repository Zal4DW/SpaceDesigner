"""Finish samples cut from brochure photographs.

Each sample names a photograph, a pixel region on one surface (floor, wall,
ceiling, skirting, column) and, for a patterned floor, how many tones it has.
From the region we take:

* the surface colour (median), or two tones for a chequered carpet, split by
  brightness;
* a grain swatch: the region's fine detail with its shading removed, made to
  tile, for the viewer to lay over its own pattern.

Photographs are exposed for the view, not the paint, so colours are white
balanced against a reference sample the project marks as near white (usually
the ceiling). The raw and corrected values are both recorded.
"""

from __future__ import annotations

from pathlib import Path

from PIL import Image, ImageFilter, ImageOps

SURFACES = {"floor", "wall", "ceiling", "skirting", "column"}
SWATCH_PX = 256
# What a near-white reference (painted plaster, ceiling tile) is taken to be.
WHITE_TARGET = 238


class SampleError(ValueError):
    pass


def _hex(rgb) -> str:
    return "#" + "".join(f"{max(0, min(255, round(c))):02x}" for c in rgb)


def _median(pixels: list[tuple[int, int, int]]) -> tuple[float, float, float]:
    chans = list(zip(*pixels))
    return tuple(sorted(c)[len(c) // 2] for c in chans)


def _two_tones(pixels):
    """Split pixels into darker and lighter halves by luminance and take each median."""
    lum = sorted(pixels, key=lambda p: 0.2126 * p[0] + 0.7152 * p[1] + 0.0722 * p[2])
    n = len(lum)
    # Ignore the extreme tenth at each end (seams, specks, highlights).
    dark = lum[n // 10: n // 2]
    light = lum[n // 2: n - n // 10]
    return _median(light), _median(dark)


def _grain(region: Image.Image) -> Image.Image:
    """Fine texture only: divide out the blurred shading, centre on mid grey, tile."""
    grey = ImageOps.grayscale(region)
    side = max(SWATCH_PX, min(grey.size))
    grey = grey.resize((side, side), Image.Resampling.LANCZOS)
    blur = grey.filter(ImageFilter.GaussianBlur(radius=side / 24))
    detail = Image.new("L", grey.size)
    gp, bp = grey.load(), blur.load()
    dp = detail.load()
    for y in range(side):
        for x in range(side):
            dp[x, y] = max(0, min(255, round(128 + (gp[x, y] - bp[x, y]) * 1.6)))
    detail = detail.resize((SWATCH_PX, SWATCH_PX), Image.Resampling.LANCZOS)
    # Make it tile: blend with a half-shifted copy, weighted away from the seams.
    rolled = Image.new("L", detail.size)
    h = SWATCH_PX // 2
    rolled.paste(detail.crop((h, h, SWATCH_PX, SWATCH_PX)), (0, 0))
    rolled.paste(detail.crop((0, h, h, SWATCH_PX)), (h, 0))
    rolled.paste(detail.crop((h, 0, SWATCH_PX, h)), (0, h))
    rolled.paste(detail.crop((0, 0, h, h)), (h, h))
    mask = Image.new("L", detail.size)
    mp = mask.load()
    for y in range(SWATCH_PX):
        for x in range(SWATCH_PX):
            # 255 at the centre of the original, 0 at its edges.
            ex = min(x, SWATCH_PX - 1 - x) / h
            ey = min(y, SWATCH_PX - 1 - y) / h
            mp[x, y] = round(255 * min(ex, ey))
    return Image.composite(detail, rolled, mask)


def cut_samples(project_dir: Path, specs: list[dict], out_dir: Path) -> list[dict]:
    """Cut every sample, write grain swatches to out_dir, return the viewer records."""
    raw: list[dict] = []
    for spec in specs:
        surface = spec.get("surface")
        if surface not in SURFACES:
            raise SampleError(f"sample surface must be one of {sorted(SURFACES)}: {surface!r}")
        photo = project_dir / spec["photo"]
        if not photo.exists():
            raise SampleError(f"sample photo not found: {spec['photo']}")
        image = Image.open(photo).convert("RGB")
        x0, y0, x1, y1 = spec["region"]
        if not (0 <= x0 < x1 <= image.width and 0 <= y0 < y1 <= image.height):
            raise SampleError(f"{surface} region {spec['region']} lies outside {photo.name} "
                              f"({image.width} x {image.height})")
        region = image.crop((x0, y0, x1, y1))
        pixels = list(region.get_flattened_data()) if hasattr(region, "get_flattened_data") \
        else list(region.getdata())
        record = {"surface": surface, "photo": Path(spec["photo"]).name,
                  "page": spec.get("page"), "region": [x0, y0, x1, y1],
                  "pattern": spec.get("pattern", "plain"), "sizeM": spec.get("sizeM"),
                  "whiteReference": bool(spec.get("whiteReference")),
                  "note": spec.get("note", "")}
        if record["pattern"] == "checker":
            record["rawTones"] = [list(t) for t in _two_tones(pixels)]
        record["rawColour"] = list(_median(pixels))
        grain = spec.get("grain")
        if grain:
            # Grain can come from a closer, plainer patch of the same finish.
            src, box = image, (x0, y0, x1, y1)
            if isinstance(grain, dict):
                src = Image.open(project_dir / grain["photo"]).convert("RGB")
                box = tuple(grain["region"])
                record["grainFrom"] = {"photo": Path(grain["photo"]).name,
                                       "region": list(box)}
            name = f"sample-{surface}.webp"
            _grain(src.crop(box)).save(out_dir / name, "WEBP", quality=88)
            record["grain"] = name
        raw.append(record)

    ref = next((r for r in raw if r["whiteReference"]), None)
    gain = [1.0, 1.0, 1.0]
    if ref:
        gain = [WHITE_TARGET / max(1, c) for c in ref["rawColour"]]
    out = []
    for r in raw:
        def fix(rgb):
            return _hex([c * g for c, g in zip(rgb, gain)])
        rec = {k: v for k, v in r.items() if v is not None and v != ""}
        rec["colour"] = fix(r["rawColour"])
        rec["rawColour"] = _hex(r["rawColour"])
        if "rawTones" in r:
            rec["tones"] = [fix(t) for t in r["rawTones"]]
            rec["rawTones"] = [_hex(t) for t in r["rawTones"]]
        rec["whiteBalance"] = ({"reference": ref["surface"], "gain": [round(g, 3) for g in gain]}
                               if ref else None)
        out.append(rec)
    return out
