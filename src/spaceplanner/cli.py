"""Command line: run the deterministic shell stages for a project.

    python -m spaceplanner build projects/tanfield-f3

Stages, in method section 10 order: reconcile the area schedule, freeze and
check the base, derive the empty shell from it, pass the entry and egress
gate, then write the shell check plot and the viewer data. A failed base
check or a failed gate stops the run, because nothing should be built on an
unchecked base or a shell with no checked way in and out.
"""

from __future__ import annotations

import argparse
import collections
import html
import json
import re
import shutil
import sys
from pathlib import Path

import ezdxf

from .base import BaseDrawingError, boundary_polygon, check_base, freeze
from .brief import load_brief, load_schedule
from .coords import Transform, m2_to_sqft, mm_per_point
from .egress import check_entry_egress, write_marked_dxf
from .plan import plot_shell
from .shell import derive_shell
from .viewer_data import shell_json
from .views import propose_views


def _write_json(path: Path, data: dict) -> None:
    path.write_text(json.dumps(data, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")


def viewer_transform(project: dict, base_doc, boundary_layer: str) -> Transform:
    """Plan millimetres to viewer metres for this project.

    Use `geometry.originMm` where the project sets one, the PDF point contract
    where the base was traced from a PDF (as for Tanfield), and otherwise the
    centre of the demise boundary.
    """
    geo = project.get("geometry", {})
    if "originMm" in geo:
        return Transform(*geo["originMm"])
    if "cropOriginPt" in geo and "pdfOriginPt" in geo:
        return Transform.from_pdf_points(
            crop_origin_pt=tuple(geo["cropOriginPt"]), model_origin_pt=tuple(geo["pdfOriginPt"]),
            mm_per_point=mm_per_point(project["source"]["nominalScale"]))
    minx, miny, maxx, maxy = boundary_polygon(base_doc, boundary_layer).bounds
    return Transform((minx + maxx) / 2, (miny + maxy) / 2)


def _write_release(project_dir: Path, out: Path, frozen, base_checks: dict, gate: dict) -> None:
    """Release manifest (method section 10, release): every output with its SHA-256."""
    from . import __version__
    from .base import sha256

    files = sorted(p for p in out.rglob("*") if p.is_file() and p.name != "release.json")
    manifest = {
        "project": project_dir.name, "spaceplanner": __version__,
        "baseRevision": frozen.revision, "baseSha256": frozen.sha256,
        "gates": {"base": base_checks["passed"], "entryAndEgress": gate["passed"]},
        "egressRules": gate["profile"]["name"]
        + ("" if gate["profile"].get("verified") else " (not verified)"),
        "warnings": gate["warnings"],
        "files": [{"path": p.relative_to(out).as_posix(), "bytes": p.stat().st_size,
                   "sha256": sha256(p)} for p in files],
    }
    _write_json(out / "release.json", manifest)


def build(project_dir: Path, *, plan: bool = True) -> int:
    project = json.loads((project_dir / "project.json").read_text(encoding="utf-8"))
    base_cfg = project["baseDrawing"]
    out = project_dir / project.get("outputs", "outputs")
    out.mkdir(parents=True, exist_ok=True)

    schedule = load_schedule(project_dir / project["areaSchedule"])
    brief = load_brief(project_dir / project["brief"])

    frozen = freeze(project_dir / base_cfg["source"], out / "base",
                    frozen_name=base_cfg["frozenName"], revision=base_cfg["revision"],
                    expected_sha256=base_cfg.get("sourceSha256"))
    base_checks = check_base(frozen.path, boundary_layer=base_cfg["boundaryLayer"],
                             expected_layers=base_cfg["existingLayers"],
                             expected_area_m2=base_cfg.get("expectedAreaM2"),
                             area_tolerance_m2=base_cfg.get("areaToleranceM2", 0.5))
    base_checks["revision"] = frozen.revision
    base_checks["issueStatus"] = base_cfg["status"]
    base_checks["responsible"] = base_cfg.get("responsible")
    _write_json(out / "base" / "checks.json", base_checks)
    print(f"Base {frozen.path.name} {frozen.sha256[:12]}: "
          f"{'passed' if base_checks['passed'] else 'FAILED'}")
    if not base_checks["passed"]:
        for c in base_checks["checks"]:
            if c["status"] != "pass":
                print(f"  {c['check']}: {c['detail']}")
        return 2

    base_doc = ezdxf.readfile(frozen.path)
    transform = viewer_transform(project, base_doc, base_cfg["boundaryLayer"])
    interpretation = json.loads((project_dir / project["interpretation"]).read_text("utf-8"))
    shell = derive_shell(base_doc, interpretation, boundary_layer=base_cfg["boundaryLayer"],
                         column_layer=base_cfg["columnLayer"])

    # Entry and egress gate: flow and fire planning depend on it, so a shell
    # without checked entrances and exits is not written.
    gate, travel_grid = check_entry_egress(shell, interpretation, base_doc,
                                           employees=brief.get("employees"))
    _write_json(out / "entry_egress.json", gate)
    write_marked_dxf(frozen.path, shell, out / "entry_egress.dxf", travel_grid)
    print(f"Entry and egress gate: {'passed' if gate['passed'] else 'FAILED'}")
    for c in gate["checks"]:
        if c["status"] != "pass":
            print(f"  {c['check']}: {c['detail']}")
    for w in gate["warnings"]:
        print(f"  warning: {w}")
    if not gate["passed"]:
        return 2

    from .levels import LevelsError, derive_levels

    try:
        shell.levels = derive_levels(interpretation)
    except LevelsError as error:
        print(f"Storey heights: {error}", file=sys.stderr)
        return 2
    lv = shell.levels
    print(f"Storey: slab to slab {lv['slabToSlabMm'] / 1000:.2f} m ({lv['slabToSlabSource']}), "
          f"clear {lv['clearHeightMm'] / 1000:.2f} m, ceiling zone {lv['ceilingZoneMm']:.0f} mm")

    shell_data = shell_json(shell, transform, base_revision=frozen.revision,
                            base_hash=frozen.sha256)
    _write_json(out / "shell.json", shell_data)

    suite_m2 = shell.boundary.area / 1e6
    summary = schedule.summary()
    fit = {
        "suiteM2": round(suite_m2, 2), "suiteSqFt": round(m2_to_sqft(suite_m2)),
        **{k: round(v, 2) for k, v in summary.items()},
        "headroomOverGenerousSqFt": round(m2_to_sqft(suite_m2) - summary["generousSqFt"]),
        "employees": brief.get("employees"),
        "note": "Area check only. A test fit is a separate design stage.",
    }
    _write_json(out / "schedule.json", fit)
    edge_counts = collections.Counter(e["type"] for e in shell.edges)
    print(f"Shell: {len(shell.edges)} edges {dict(edge_counts)}, {len(shell.columns)} columns, "
          f"{len(shell.openings)} openings, {suite_m2:.2f} m2 "
          f"({fit['headroomOverGenerousSqFt']:+,} sq ft against the generous schedule)")

    if plan:
        presentation = project.get("presentation", {})
        notes = [f"Base {frozen.revision}  {frozen.sha256[:16]}",
                 f"Issue status: {base_cfg['status']}",
                 (f"Boundary {suite_m2:.2f} m² ({fit['suiteSqFt']:,} sq ft), "
                  f"{len(shell.edges)} edges"),
                 f"Schedule {schedule.initial_total:,} to {schedule.generous_total:,} sq ft",
                 f"{len(shell.columns)} columns, {len(shell.openings)} openings",
                 (f"Clear height {shell.height_mm / 1000:.2f} m, slab to slab "
                  f"{lv['slabToSlabMm'] / 1000:.2f} m ({lv['slabToSlabSource']})"),
                 (f"Entry and egress gate passed: {gate['occupancy']['design']} people, "
                  f"{sum(d['type'] in ('fire-exit', 'entrance-and-exit') for d in gate['doors'])}"
                  " exits"),
                 (f"Worst travel {gate['travel']['worstTravelM']} m "
                  f"(limit {gate['travel']['limits']['moreThanOneDirectionM']} m), "
                  f"one direction {gate['travel']['worstSingleDirectionM']} m "
                  f"(limit {gate['travel']['limits']['oneDirectionM']} m)"),
                 f"Rules: {gate['profile']['name']}"
                 + ("" if gate["profile"].get("verified") else " (not yet verified)")]
        plot_shell(shell, base_doc, out / "shell_plan.png", out / "shell_plan.pdf",
                   title=presentation.get("title", project["project"].upper()),
                   subtitle="Empty shell derived from the frozen base  |  check plot",
                   footer="Concept design only. "
                          f"{presentation.get('sourceNote', '')} Edge types, openings and "
                          "columns are interpretations for review.",
                   notes=notes, travel_grid=travel_grid)

    _write_release(project_dir, out, frozen, base_checks, gate)

    if project.get("viewerData"):
        viewer_dir = (project_dir / project["viewerData"]).resolve()
        viewer_dir.mkdir(parents=True, exist_ok=True)
        _write_json(viewer_dir / "shell.json", shell_data)
        _write_json(viewer_dir / "views.json", views_json(shell, transform))
        if "viewer" in project:
            _write_json(viewer_dir / "site.json",
                        site_json(project, project_dir, base_checks, shell, transform, viewer_dir))
    return 0


def views_json(shell, transform: Transform) -> dict:
    """Viewpoints the pipeline sets for every site, in viewer metres."""
    from .views import entrance_view

    def xz(p):
        x, z = transform.to_3d(*p)
        return [round(x, 3), round(z, 3)]

    view = entrance_view(shell)
    if view is None:
        return {"entrance": None}
    # Direction into the space, in viewer axes (Z runs down the page).
    into = [round(view["into"][0], 4), round(-view["into"][1], 4)]
    return {"entrance": {**view, "at": xz(view["at"]), "look": xz(view["look"]),
                         "door": [xz(view["door"][0]), xz(view["door"][1])], "into": into}}


def site_json(project: dict, project_dir: Path, base_checks: dict, shell, transform: Transform,
              viewer_dir: Path) -> dict:
    """Page wording, viewpoints, exterior and finishes for a site in the viewer.

    Images named in the project (the context panorama and brochure photographs)
    are copied beside the data so the viewer can load them.
    """
    v = project["viewer"]
    area = base_checks["boundary"]

    def xz(p):
        x, z = transform.to_3d(*p)
        return [round(x, 2), round(z, 2)]

    views = [{**w, "at": xz(w["at"]), "look": xz(w["look"])} for w in propose_views(shell)]
    data = {
        "title": v["title"], "subtitle": v.get("subtitle", ""), "mark": v.get("mark", ""),
        "place": v.get("place", ""),
        "startupTitle": v.get("startupTitle", v["title"].upper()),
        "description": v.get("description", ""),
        "areaLabel": v.get("areaLabel", f"{area['areaSqFt']:,} sq ft"),
        "about": v.get("about", {}),
        "floorLevelM": v.get("floorLevelM", 10),
        "views": views,
        "baseRevision": base_checks.get("revision"), "baseSha256": base_checks["sha256"],
    }
    for key in ("context", "finishes", "photos"):
        if key in v:
            data[key] = v[key]
    files = [v["context"]["source"]] if "context" in v else []
    files += [ph["source"] for ph in v.get("photos", [])]
    for rel in files:
        src = project_dir / rel
        shutil.copyfile(src, viewer_dir / src.name)
    if "context" in v:
        data["context"] = {k: val for k, val in v["context"].items() if k != "source"}
        data["context"]["image"] = Path(v["context"]["source"]).name
    if "photos" in v:
        data["photos"] = [{"file": Path(ph["source"]).name, "caption": ph.get("caption", ""),
                           "alt": ph.get("alt", "")} for ph in v["photos"]]
    if v.get("finishes", {}).get("samples"):
        from .samples import cut_samples

        samples = cut_samples(project_dir, v["finishes"]["samples"], viewer_dir)
        finishes = {**v["finishes"], "samples": samples}
        floor = next((s for s in samples if s["surface"] == "floor"), None)
        if floor and "tones" in floor:
            finishes["floorTones"] = floor["tones"]
        data["finishes"] = finishes
    return data


def extract_command(project_dir: Path) -> int:
    from .extract import ExtractionError, extract

    project = json.loads((project_dir / "project.json").read_text(encoding="utf-8"))
    if "extraction" not in project:
        print("project.json has no extraction block", file=sys.stderr)
        return 2
    try:
        report = extract(project_dir, project["extraction"])
    except ExtractionError as error:
        print(f"Extraction error: {error}", file=sys.stderr)
        return 2
    scale = report["scale"]
    print(f"Scale {scale['mmPerPt']} mm per point ({scale['nominal']})")
    for c in scale["calibration"]:
        print(f"  {c['label']}: {c['mmPerPt']} mm/pt, residual {c['linearResidualPct']}%, "
              f"{c['areaAtCommonScaleM2']} m2 against {c['areaM2']} m2")
    b = report["boundary"]
    print(f"Boundary {b['vertices']} vertices, {b['areaM2']} m2, extent {b['extentMm']} mm")
    print(f"{report['linework']['keptLines']} lines kept, "
          f"{len(report['columnCandidates'])} column candidates")
    print(f"Wrote {report['output']} sha256 {report['outputSha256']}")
    return 0


VIEWER_DIR = Path(__file__).resolve().parents[2] / "viewer"
# The method 1.2 explorer itself, plus the Tanfield images it loads directly.
VIEWER_FILES = ["index.html", "style.css", "startup.js", "app.js", "finishes.js", "site.js",
                "software-renderer.js", "panorama.js", "three.module.js", "THREE-LICENSE.txt",
                "canonmills.webp", "first-floor.jpeg", "atrium.jpeg", "data/shell.json",
                "data/views.json"]


def bundle_command(projects: list[Path], out: Path) -> int:
    """Copy the viewer with one or more sites into a folder that can be hosted as
    it is. The first project opens by default; with more than one, a site picker
    in the header switches between them. Tanfield F3 is the explorer's own
    baseline, so it needs no site data of its own."""
    entries, copies = [], []
    for project_dir in projects:
        project = json.loads((project_dir / "project.json").read_text(encoding="utf-8"))
        data = (project_dir / project["viewerData"]).resolve()
        if data == (VIEWER_DIR / "data").resolve():
            entries.append({"id": "tanfield-f3",
                            "title": project.get("presentation", {}).get("site", "Tanfield F3"),
                            "place": project.get("presentation", {}).get("place", "Edinburgh")})
            continue
        site_file = data / "site.json"
        if not site_file.exists():
            print(f"{site_file} is missing: run build first", file=sys.stderr)
            return 2
        site = json.loads(site_file.read_text(encoding="utf-8"))
        entries.append({"id": data.name, "title": site["title"], "place": site.get("place", "")})
        copies.append(data)
    if out.exists():
        shutil.rmtree(out)
    (out / "data").mkdir(parents=True)
    for name in VIEWER_FILES:
        shutil.copyfile(VIEWER_DIR / name, out / name)
    for data in copies:
        shutil.copytree(data, out / "data" / data.name)
    _write_json(out / "data" / "sites.json", {"sites": entries})
    first = entries[0]["id"]
    index = (out / "index.html").read_text(encoding="utf-8")
    index = index.replace('<meta name="spaceplanner-site" content="">',
                          f'<meta name="spaceplanner-site" content="{first}">', 1)
    names = " and ".join(e["title"] for e in entries)
    index = re.sub(r"<title>.*?</title>",
                   f"<title>{html.escape(names)} | Shell Explorer</title>"
                   "<meta name=\"claude:search\" content=\"Walkable 3D models of empty office "
                   f"shells: {html.escape(names)}, with exterior panoramas, existing finishes, "
                   "viewpoints, a floor plan and an overview mode.\">", index, count=1)
    (out / "index.html").write_text(index, encoding="utf-8")
    print(f"Bundled {', '.join(e['id'] for e in entries)} into {out}")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="spaceplanner", description=__doc__.splitlines()[0])
    sub = parser.add_subparsers(dest="command", required=True)
    b = sub.add_parser("build", help="run every shell stage for a project folder")
    b.add_argument("project", type=Path)
    b.add_argument("--no-plan", action="store_true", help="skip the A3 check plot")
    p = sub.add_parser("bundle", help="copy the viewer and one or more sites for hosting")
    p.add_argument("projects", type=Path, nargs="+")
    p.add_argument("--out", type=Path, required=True)
    e = sub.add_parser("extract", help="recover the base DXF from the project's vector PDF plan")
    e.add_argument("project", type=Path)
    args = parser.parse_args(argv)
    if args.command == "bundle":
        return bundle_command(args.projects, args.out)
    if args.command == "extract":
        return extract_command(args.project)
    try:
        return build(args.project, plan=not args.no_plan)
    except BaseDrawingError as error:
        print(f"Base drawing error: {error}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
