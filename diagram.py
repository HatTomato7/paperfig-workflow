"""Checkpoint a source-grounded diagram workflow. The host performs visual work."""
import argparse
from datetime import datetime, timezone
import os
from pathlib import Path
import re
import shutil
import subprocess
from tempfile import TemporaryDirectory

from PIL import Image

from paperfig import digest, rasterize, read, write
from visio import draw, reopen


LIBRARY = Path(__file__).parent / "workflow/references"
REQUIRED_REFERENCE = ("id", "type", "structure", "method", "caption", "image", "source", "scope", "style")


def require(condition, message):
    if not condition:
        raise ValueError(message)


def prose(path):
    value = path.read_text(encoding="utf-8-sig").strip()
    require(value, f"Empty file: {path}")
    return value


def checkpoint(path, data):
    require(not path.exists(), f"Checkpoint already exists: {path.name}. Use a new run to revise it.")
    write(path, data)


def init(args, run):
    source = {name: prose(getattr(args, name)) for name in ("method", "caption")}
    require(not run.exists() or (run.is_dir() and not any(run.iterdir())),
            "Use a new or empty run directory")
    run.mkdir(parents=True, exist_ok=True)
    for name, value in source.items():
        (run / f"{name}.md").write_text(value + "\n", encoding="utf-8")


def tokens(text):
    return set(re.findall(r"[^\W_]+", text.casefold()))


def retrieve(args, run):
    brief = read(args.brief)
    require(all(isinstance(brief.get(key), str) and brief[key].strip()
                for key in ("type", "structure", "rationale")), "Provide type, structure and rationale")
    rows = [(row, LIBRARY) for row in read(LIBRARY / "catalog.json")]
    if args.reference:
        rows.insert(0, (read(args.reference), args.reference.resolve().parent))
    terms = tokens(prose(run / "method.md") + " " + prose(run / "caption.md"))
    scored = []
    seen = set()
    for index, (row, root) in enumerate(rows):
        require(all(row.get(key) for key in REQUIRED_REFERENCE), "Reference metadata is incomplete")
        ref_id = row["id"]
        require(re.fullmatch(r"[a-z0-9][a-z0-9-]*", ref_id) and ref_id not in seen, f"Invalid reference ID: {ref_id}")
        seen.add(ref_id)
        explicit = args.reference is not None and index == 0
        same_structure = row["structure"] == brief["structure"]
        same_type = row["type"] == brief["type"]
        overlap = sorted(terms & tokens(row["method"] + " " + row["caption"]))
        key = (explicit, same_structure, same_type, len(overlap))
        reason = ("User-specified reference. " if explicit else "") + (
            f"Topology {'matches' if same_structure else 'differs'} ({row['structure']}); "
            f"diagram type {'matches' if same_type else 'differs'} ({row['type']}); "
            f"{len(overlap)} shared terms."
        )
        scored.append((key, row, root, reason, overlap))
    result = []
    assets = run / "references"
    assets.mkdir()
    for rank, (_, row, root, reason, overlap) in enumerate(sorted(scored, key=lambda item: item[0], reverse=True), 1):
        src = root / row["image"]
        dst = assets / f"{row['id']}.png"
        with Image.open(src) as image:
            image.convert("RGB").save(dst)
        result.append({**row, "image": dst.relative_to(run).as_posix(), "rank": rank,
                       "reason": reason, "shared_terms": overlap})
    write(run / "retrieval.json", {"brief": brief, "selected": result[0]["id"], "candidates": result})


def plan(args, run):
    retrieval = read(run / "retrieval.json")
    data = read(args.file)
    for key in ("objective", "layout"):
        require(isinstance(data.get(key), str) and data[key].strip(), f"Missing {key}")
    for key in ("facts", "visual_choices"):
        require(isinstance(data.get(key), list) and data[key], f"Missing {key}")
    labels = data["labels"]
    require(labels and all(re.fullmatch(r"[A-Za-z][A-Za-z0-9_]*", key) and isinstance(label, str)
                           and label.strip() for key, label in labels.items()), "Invalid node IDs or labels")
    require(data["edges"] and all(len(edge) == 2 and edge[0] != edge[1] and all(n in labels for n in edge)
                                  for edge in data["edges"]), "Edges must connect distinct known nodes")
    require(len({tuple(edge) for edge in data["edges"]}) == len(data["edges"]), "Duplicate directed edges")
    require(len(data["canvas"]) == 2 and all(type(n) is int and n > 0 for n in data["canvas"]), "Invalid canvas")
    checkpoint(run / "plan.json", {**data, "reference": retrieval["selected"]})


def style(args, run):
    planned = read(run / "plan.json")
    data = read(args.file)
    for key in ("palette", "shapes", "typography", "arrows", "spacing", "reference_application", "composition"):
        require(isinstance(data.get(key), str) and data[key].strip(), f"Missing style field: {key}")
    checkpoint(run / "style.json", {**data, "reference": planned["reference"]})


def round_dir(run, number):
    require(number > 0, "Round numbers begin at 1")
    return run / f"round-{number:02}"


def prompt(args, run):
    planned = read(run / "plan.json")
    styled = read(run / "style.json")
    base = (
        f"Generate one academic method illustration on white. Canvas ratio {planned['canvas'][0]}:{planned['canvas'][1]}.\n"
        f"Objective: {planned['objective']}\nLayout: {planned['layout']}\n"
        + "\n".join(f"{key.replace('_', ' ').title()}: {value}" for key, value in styled.items() if key != "reference")
        + "\nExact required labels: " + ", ".join(f"{key} = «{value}»" for key, value in planned["labels"].items())
        + "\nOnly these directed arrows: " + ", ".join(" → ".join(edge) for edge in planned["edges"])
        + "\nUse the attached selected reference for form. Keep its subject, labels and extra routes out of this image.\n"
    )
    if args.round > 1:
        previous = round_dir(run, args.round - 1)
        verified_review(previous)
        changes = read(previous / "critique.json")["revision"]
        require(changes.strip(), "A prior visual critique with actionable revision is required")
        base += f"Revise the attached previous candidate using the independent visual review.\n{changes}\n"
    folder = round_dir(run, args.round)
    folder.mkdir()
    (folder / "prompt.txt").write_text(base, encoding="utf-8")


def candidate(args, run):
    folder = round_dir(run, args.round)
    prompt_file = folder / "prompt.txt"
    require(prompt_file.is_file(), "Prepare the round prompt first")
    require(not (folder / "candidate.json").exists(), "Candidate already recorded; use the next round")
    require(args.entry.strip() and args.model.strip() and args.evidence.strip(), "Record tool, model and evidence")
    target = folder / "candidate.png"
    with Image.open(args.image) as image:
        image.convert("RGB").save(target)
    write(folder / "candidate.json", {"entry": args.entry, "model": args.model, "evidence": args.evidence,
          "utc": datetime.now(timezone.utc).isoformat(), "image_sha256": digest(target),
          "prompt_sha256": digest(prompt_file), "original_sha256": digest(args.image)})


def verify_candidate(folder):
    registered = read(folder / "candidate.json")
    require(registered["image_sha256"] == digest(folder / "candidate.png")
            and registered["prompt_sha256"] == digest(folder / "prompt.txt"), "Candidate or prompt changed")


def critique(args, run):
    folder = round_dir(run, args.round)
    verify_candidate(folder)
    data = read(args.file)
    planned = read(run / "plan.json")
    for key in ("reviewer", "revision"):
        require(isinstance(data.get(key), str), f"Missing {key}")
    require(data["reviewer"].strip(), "Identify the visual reviewer")
    for key, required in (("nodes", set(planned["labels"])), ("arrows", {" -> ".join(edge) for edge in planned["edges"]})):
        require(set(data[key]) == required, f"Critique must inspect each planned {key} exactly once")
    for key in ("extraneous", "column_readability"):
        require(isinstance(data.get(key), str) and data[key].strip(), f"Missing visual check: {key}")
    for item in list(data["nodes"].values()) + list(data["arrows"].values()):
        require(item.get("status") in {"pass", "fail", "unclear"} and item.get("observation", "").strip(),
                "Every visual check requires status and observation")
    checkpoint(folder / "critique.json", {**data, "candidate_sha256": digest(folder / "candidate.png"),
          "method_sha256": digest(run / "method.md"), "caption_sha256": digest(run / "caption.md")})


def verified_review(folder):
    verify_candidate(folder)
    review = read(folder / "critique.json")
    require(review["candidate_sha256"] == digest(folder / "candidate.png")
            and review["method_sha256"] == digest(folder.parent / "method.md")
            and review["caption_sha256"] == digest(folder.parent / "caption.md"), "Review inputs changed")


def select(args, run):
    rounds = sorted(run.glob("round-*"))
    require(len(rounds) >= 2, "Generate and critique at least two candidates")
    for folder in rounds:
        verified_review(folder)
    folder = round_dir(run, args.round)
    require(folder in rounds and args.reason.strip(), "Select a reviewed round and give the rationale")
    write(run / "selection.json", {"round": args.round, "reason": args.reason,
          "candidate_sha256": digest(folder / "candidate.png"), "critique_sha256": digest(folder / "critique.json")})


def validate_native(planned, composition):
    require(composition["canvas"] == planned["canvas"], "Native canvas differs from plan")
    boxes = {item["id"]: item for item in composition["boxes"]}
    require(len(boxes) == len(composition["boxes"])
            and {key: box["text"] for key, box in boxes.items()} == planned["labels"], "Native labels differ from plan")
    require(sorted([edge["from"], edge["to"]] for edge in composition["edges"]) == sorted(planned["edges"]),
            "Native directed routes differ from plan")
    w, h = composition["canvas"]
    for box in boxes.values():
        l, t, r, b = box["box"]
        require(0 <= l < r <= w and 0 <= t < b <= h, f"Invalid box for {box['id']}")
    names = set(boxes)
    for item in composition.get("underlays", []) + composition.get("illustrations", []):
        name = item["id"]
        require(re.fullmatch(r"[A-Za-z][A-Za-z0-9_]*", name) and name not in names,
                f"Invalid or duplicate illustration ID: {name}")
        if "points" in item:
            require(len(item["points"]) >= 2 and all(0 <= x <= w and 0 <= y <= h for x,y in item["points"]),
                    f"Invalid illustration path for {name}")
        else:
            l, t, r, b = item["box"]
            require(0 <= l < r <= w and 0 <= t < b <= h, f"Invalid illustration bounds for {name}")
        names.add(name)
    for edge in composition["edges"]:
        points = edge["points"]
        require(len(points) >= 2 and all(0 <= x <= w and 0 <= y <= h for x, y in points), "Invalid edge path")
        for name, (x, y) in ((edge["from"], points[0]), (edge["to"], points[-1])):
            l, t, r, b = boxes[name]["box"]
            require(l <= x <= r and t <= y <= b and (x in (l, r) or y in (t, b)), f"Edge misses {name}")


def column_comparison(candidate_image, figure, target, width=350):
    panels = []
    for path in (candidate_image, figure):
        with Image.open(path) as source:
            size = (width, round(width * source.height / source.width))
            panels.append(source.convert("RGB").resize(size, Image.Resampling.LANCZOS))
    image = Image.new("RGB", (2 * width + 18, max(p.height for p in panels)), "#e6ebef")
    for x, panel in zip((0, width + 18), panels):
        image.paste(panel, (x, (image.height - panel.height) // 2))
    image.save(target, dpi=(width * 25.4 / 89,) * 2)


def print_comparison(candidate_image, figure, target, column_mm=89):
    import fitz

    col = column_mm / 25.4 * 72
    gap, margin = 12, 15
    paths = (candidate_image, figure)
    heights = []
    for path in paths:
        with Image.open(path) as image:
            heights.append(col * image.height / image.width)
    with fitz.open() as doc:
        page = doc.new_page(width=2 * col + gap + 2 * margin, height=max(heights) + 52)
        for i, (label, path, height) in enumerate(zip(("Selected candidate", "Native Visio"), paths, heights)):
            x = margin + i * (col + gap)
            page.insert_text((x, 17), label, fontsize=9)
            page.insert_image(fitz.Rect(x, 25, x + col, 25 + height), filename=str(path))
        page.insert_text((margin, page.rect.height - 10), f"Each panel is {column_mm} mm wide at 100% print scale.", fontsize=8)
        doc.save(target)


def export_vector_pdf(out, canvas, embedded=0):
    """Keep Visio's vector PDF when available; print its SVG if Visio flattened."""
    import fitz

    pdf_path = out / "figure.pdf"
    with fitz.open(pdf_path) as doc:
        if len(doc) == 1 and doc[0].get_drawings() and (embedded or not doc[0].get_images()):
            return "Visio fixed format"
    edge = shutil.which("msedge")
    if not edge:
        edge = next((Path(os.environ[key]) / "Microsoft/Edge/Application/msedge.exe"
                     for key in ("ProgramFiles(x86)", "ProgramFiles", "LOCALAPPDATA")
                     if key in os.environ
                     and (Path(os.environ[key]) / "Microsoft/Edge/Application/msedge.exe").is_file()), None)
    require(edge, "Microsoft Edge is needed to print Visio's SVG as a vector PDF")
    width, height = (value / 100 for value in canvas)
    svg = (out / "figure.svg").read_text(encoding="utf-8-sig")
    with TemporaryDirectory(prefix="svg-print-") as tmp:
        temporary = Path(tmp)
        html = temporary / "page.html"
        html.write_text(
            '<!doctype html><meta charset="utf-8"><style>'
            f'@page{{size:{width}in {height}in;margin:0}}body{{margin:0}}svg{{display:block}}</style>'
            + svg[svg.index("<svg "):], encoding="utf-8",
        )
        rendered = temporary / "page.pdf"
        subprocess.run([str(edge), "--headless", "--disable-extensions", "--disable-gpu",
                        "--disable-background-networking", "--no-first-run", "--no-pdf-header-footer",
                        f"--user-data-dir={temporary / 'profile'}", f"--print-to-pdf={rendered}",
                        html.as_uri()], check=True, capture_output=True, timeout=60,
                       creationflags=subprocess.CREATE_NO_WINDOW)
        with fitz.open(rendered) as doc:
            require(len(doc) == 1 and doc[0].get_drawings() and (embedded or not doc[0].get_images()),
                    "Expected a single page with vector content")
        shutil.copy2(rendered, pdf_path)
    return "Visio SVG printed through local Microsoft Edge"


def build(args, run):
    selection = read(run / "selection.json")
    folder = round_dir(run, selection["round"])
    verified_review(folder)
    candidate_image = folder / "candidate.png"
    require(selection["candidate_sha256"] == digest(candidate_image)
            and selection["critique_sha256"] == digest(folder / "critique.json"), "Selected evidence changed")
    composition = read(args.file)
    planned = read(run / "plan.json")
    require(composition.get("candidate_sha256") == selection["candidate_sha256"], "Bind redraw to the selected raster")
    require(composition.get("redraw_notes", "").strip(), "Explain measured layout and corrections")
    validate_native(planned, composition)
    out = run / "native"
    require(not out.exists(), "Native output already exists")
    with TemporaryDirectory(prefix=".build-", dir=run) as folder:
        stage = Path(folder) / "native"
        stage.mkdir()
        shutil.copy2(args.file, stage / "geometry.json")
        draw(composition, stage, reference=candidate_image, asset_root=run)
        reopen(stage / "figure.vsdx", stage, args.probe, inspect_native=True)
        audit = read(stage / "visio-check.json")
        assets = sum("file" in item for item in composition.get("illustrations", []) + composition.get("underlays", []))
        require(audit["pages"] == 2 and audit["foreign_shapes"] == assets and audit["reference_foreign_shapes"] == 1,
                "Unexpected raster or page count")
        for index, edge in enumerate(composition["edges"], 1):
            expected = sorted((edge["from"], edge["to"])) if len(edge["points"]) == 2 or edge.get("glue") else []
            require(sorted(audit["edge_glue"][f"Edge{index}"]) == expected, f"Unexpected glue on Edge{index}")
        audit["pdf_export"] = export_vector_pdf(stage, composition["canvas"], assets)
        write(stage / "visio-check.json", audit)
        rasterize(stage / "figure.pdf", stage / "figure.png", composition["canvas"])
        column_mm = composition.get("column_mm", 89)
        column_comparison(candidate_image, stage / "figure.png", stage / "column-comparison.png",
                          width=round(350 * column_mm / 89))
        print_comparison(candidate_image, stage / "figure.png", stage / "column-comparison.pdf", column_mm)
        stage.rename(out)


def status(args, run):
    require(run.is_dir(), "Run does not exist")
    for label, path in (("input", "method.md"), ("retriever", "retrieval.json"),
                        ("planner", "plan.json"), ("stylist", "style.json"), ("selection", "selection.json"),
                        ("native", "native/visio-check.json")):
        print(f"{label}: {'recorded' if (run / path).exists() else 'pending'}")
    for folder in sorted(run.glob("round-*")):
        for file in ("prompt.txt", "candidate.json", "critique.json"):
            if (folder / file).exists():
                print(f"{folder.name}/{file}")
        if (folder / "critique.json").exists():
            verified_review(folder)
        elif (folder / "candidate.json").exists():
            verify_candidate(folder)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run", type=Path)
    commands = parser.add_subparsers(dest="command", required=True)
    steps = (init, retrieve, plan, style, prompt, candidate, critique, select, build, status)
    sub = {step.__name__: commands.add_parser(step.__name__) for step in steps}
    for name in ("method", "caption"):
        sub["init"].add_argument("--" + name, type=Path, required=True)
    sub["retrieve"].add_argument("--brief", type=Path, required=True)
    sub["retrieve"].add_argument("--reference", type=Path)
    for name in ("plan", "style", "critique", "build"):
        sub[name].add_argument("file", type=Path)
    for name in ("prompt", "candidate", "critique", "select"):
        sub[name].add_argument("round", type=int)
    sub["candidate"].add_argument("image", type=Path)
    for name in ("entry", "model", "evidence"):
        sub["candidate"].add_argument("--" + name, required=True)
    sub["select"].add_argument("--reason", required=True)
    sub["build"].add_argument("--probe")
    args = parser.parse_args()
    try:
        next(step for step in steps if step.__name__ == args.command)(args, args.run.resolve())
    except (ValueError, OSError, KeyError, TypeError) as error:
        parser.exit(2, f"{error}\n")


if __name__ == "__main__":
    main()
