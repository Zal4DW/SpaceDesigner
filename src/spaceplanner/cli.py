"""Command line: run the deterministic stages for a project.

    python -m spaceplanner build projects/tanfield-f3

Stages, in method section 10 order: freeze and check the base, derive the
shell, build each option, write the option DXF and registers, run the checks,
then write the plan preview and the viewer data. A failed base check stops
the run, because nothing should be designed on an unchecked base.
"""

from __future__ import annotations

import argparse
import html
import json
import re
import shutil
import sys
from pathlib import Path

import ezdxf

from .base import BaseDrawingError, boundary_polygon, check_base, freeze
from .brief import load_brief, load_schedule
from .cad import object_register, verify_option_dxf, write_layer_register, write_option_dxf
from .checks import capacity_checks, geometry_checks, route_checks, schedule_checks
from .coords import Transform, mm_per_point
from .option import build_option
from .plan import plot_option
from .shell import derive_shell
from .viewer_data import design_json, shell_json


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


def build(project_dir: Path, *, plan: bool = True) -> int:
    project = json.loads((project_dir / "project.json").read_text(encoding="utf-8"))
    base_cfg = project["baseDrawing"]
    out = project_dir / project.get("outputs", "outputs")
    out.mkdir(parents=True, exist_ok=True)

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
    shell_data = shell_json(shell, transform, base_revision=frozen.revision,
                            base_hash=frozen.sha256)
    _write_json(out / "shell.json", shell_data)

    brief = load_brief(project_dir / project["brief"])
    schedule = load_schedule(project_dir / project["areaSchedule"])
    viewer_dir = (project_dir / project["viewerData"]).resolve() \
        if project.get("viewerData") else None
    presentation = project.get("presentation", {})
    status = 0
    for option_path in project.get("options", []):
        spec = json.loads((project_dir / option_path).read_text(encoding="utf-8"))
        name = f"OPTION_{spec['option']}_{spec['revision']}"
        option_dir = out / name
        option_dir.mkdir(parents=True, exist_ok=True)
        design = build_option(spec, shell)

        dxf = write_option_dxf(design, frozen.path, option_dir / f"{name}.dxf")
        register = object_register(design, frozen.revision, frozen.sha256)
        _write_json(option_dir / "objects.json", register)
        write_layer_register(option_dir / "layers.csv", base_cfg["existingLayers"])

        schedule_rows, schedule_results = schedule_checks(design, schedule)
        results = (geometry_checks(design) + capacity_checks(design, brief) +
                   schedule_results + route_checks(design) +
                   verify_option_dxf(dxf, frozen.path, register, base_cfg["existingLayers"]))
        failed = [r for r in results if r["status"] == "fail"]
        warned = [r for r in results if r["status"] == "warn"]
        summary = {"passed": not failed, "fail": len(failed), "warn": len(warned),
                   "pass": sum(r["status"] == "pass" for r in results)}
        _write_json(option_dir / "checks.json", {"option": spec["option"],
                                                 "revision": spec["revision"],
                                                 "summary": summary, "schedule": schedule_rows,
                                                 "checks": results})
        print(f"{name}: {summary['pass']} pass, {summary['warn']} warn, {summary['fail']} fail")
        for r in failed + warned:
            print(f"  {r['status'].upper()} {r['check']}: {r['detail']}")
        if failed:
            status = 1

        viewer = design_json(design, transform, base_revision=frozen.revision,
                             base_hash=frozen.sha256, checks_summary=summary)
        _write_json(option_dir / "design.json", viewer)

        if plan:
            lines = [f"{'Zone':<38}{'sq ft':>7}{'target':>15}"]
            for row in schedule_rows:
                if row["key"] == "total":
                    continue
                flag = "" if row["status"] == "pass" else " *"
                lines.append(f"{row['activity'][:37]:<38}{row['areaSqFt']:>7,}"
                             f"{row['initialSqFt']:>8,}-{row['generousSqFt']:<6,}{flag}")
            suite = schedule_rows[-1]
            lines += ["", f"Suite boundary {suite['areaM2']} m² ({suite['areaSqFt']:,} sq ft)",
                      (f"{sum(1 for f in design.furniture if f.desk)} desks, "
                       f"{len(design.furniture)} items, {len(design.partitions)} partitions"),
                      (f"Checks: {summary['pass']} pass, {summary['warn']} warn, "
                       f"{summary['fail']} fail"), "* outside the brief's allowance range"]
            plot_option(design, base_doc, option_dir / f"{name}_plan.png",
                        option_dir / f"{name}_plan.pdf",
                        title=f"{presentation.get('title', project['project'].upper())}"
                              f"  /  OPTION {spec['option']}",
                        subtitle=f"{spec['title']}  |  {spec['issueStatus']}  |  "
                                 f"base {frozen.revision}",
                        footer="Concept design only. "
                               f"{presentation.get('sourceNote', '')} Areas by zone boundary, "
                               f"not NIA.  {spec['revision']}",
                        schedule_lines=lines)

        if viewer_dir:
            viewer_dir.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(option_dir / "design.json",
                            viewer_dir / f"option-{spec['option'].lower()}.json")
    if viewer_dir:
        _write_json(viewer_dir / "shell.json", shell_data)
        if "viewer" in project:
            _write_json(viewer_dir / "site.json", site_json(project, base_checks))
    return status


def site_json(project: dict, base_checks: dict) -> dict:
    """Page wording for a generic site in the viewer, from the project record."""
    v = project["viewer"]
    area = base_checks["boundary"]
    return {
        "title": v["title"], "subtitle": v.get("subtitle", ""), "mark": v.get("mark", ""),
        "startupTitle": v.get("startupTitle", v["title"].upper()),
        "description": v.get("description", ""),
        "areaLabel": v.get("areaLabel", f"{area['areaSqFt']:,} sq ft"),
        "about": v.get("about", {}),
        "floorLevelM": v.get("floorLevelM", 10),
        "baseRevision": base_checks.get("revision"), "baseSha256": base_checks["sha256"],
    }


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


VIEWER_FILES = ["index.html", "style.css", "startup.js", "app.js", "design.js", "finishes.js",
                "site.js", "software-renderer.js", "panorama.js", "three.module.js",
                "THREE-LICENSE.txt"]


def bundle_command(project_dir: Path, out: Path) -> int:
    """Copy the viewer with one site's data into a folder that can be hosted
    as it is, with that site chosen in index.html (no query string needed)."""
    project = json.loads((project_dir / "project.json").read_text(encoding="utf-8"))
    data = (project_dir / project["viewerData"]).resolve()
    slug = data.name
    viewer = Path(__file__).resolve().parents[2] / "viewer"
    for name in ["shell.json", "option-a.json", "site.json"]:
        if not (data / name).exists():
            print(f"{data / name} is missing: run build first", file=sys.stderr)
            return 2
    if out.exists():
        shutil.rmtree(out)
    (out / "data" / slug).mkdir(parents=True)
    for name in VIEWER_FILES:
        shutil.copyfile(viewer / name, out / name)
    for f in data.glob("*.json"):
        shutil.copyfile(f, out / "data" / slug / f.name)
    site = json.loads((data / "site.json").read_text(encoding="utf-8"))
    index = (out / "index.html").read_text(encoding="utf-8")
    index = index.replace('<meta name="spaceplanner-site" content="">',
                          f'<meta name="spaceplanner-site" content="{slug}">', 1)
    title = f"{site['title']} | Space Designer"
    index = re.sub(r"<title>.*?</title>",
                   f"<title>{html.escape(title)}</title><meta name=\"claude:search\" content=\""
                   f"{html.escape(site.get('description', ''))} A walkable 3D office model "
                   "with a fit-out layer, viewpoints, a floor plan and an overview mode.\">",
                   index, count=1)
    (out / "index.html").write_text(index, encoding="utf-8")
    print(f"Bundled {slug} into {out}")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="spaceplanner", description=__doc__.splitlines()[0])
    sub = parser.add_subparsers(dest="command", required=True)
    b = sub.add_parser("build", help="run every stage for a project folder")
    b.add_argument("project", type=Path)
    b.add_argument("--no-plan", action="store_true", help="skip the A3 plan preview")
    p = sub.add_parser("bundle", help="copy the viewer and one site's data for hosting")
    p.add_argument("project", type=Path)
    p.add_argument("--out", type=Path, required=True)
    e = sub.add_parser("extract", help="recover the base DXF from the project's vector PDF plan")
    e.add_argument("project", type=Path)
    args = parser.parse_args(argv)
    if args.command == "bundle":
        return bundle_command(args.project, args.out)
    if args.command == "extract":
        return extract_command(args.project)
    try:
        return build(args.project, plan=not args.no_plan)
    except BaseDrawingError as error:
        print(f"Base drawing error: {error}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
