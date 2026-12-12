"""Run a measured reconstruction, framework review, or audited results plot."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile

from PIL import Image

from visio import draw, reopen


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def write(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def compare(reference, candidate, out, crop=None):
    with Image.open(reference) as image:
        left = image.convert("RGB")
    with Image.open(candidate) as image:
        right = image.convert("RGB").resize(left.size, Image.Resampling.LANCZOS)
    if crop:
        left, right = left.crop(crop), right.crop(crop)
    result = Image.new("RGB", (left.width * 2 + 16, left.height), "#dfe7ec")
    result.paste(left, (0, 0))
    result.paste(right, (left.width + 16, 0))
    result.save(out)


def rasterize(pdf, png, size):
    import fitz

    with fitz.open(pdf) as doc:
        page = doc[0]
        pix = page.get_pixmap(matrix=fitz.Matrix(size[0] / page.rect.width, size[1] / page.rect.height))
        image = Image.frombytes("RGB", (pix.width, pix.height), pix.samples)
        image.resize(size, Image.Resampling.LANCZOS).save(png)


def legacy_spec(plan):
    """Translate the project plan to the existing Fig API, using literal values."""
    lines = []
    for box in plan["boxes"]:
        style = dict(fill=box["fill"], line=box["stroke"] if box["stroke"] != box["fill"] else None,
                     text=box["text"], name=box["id"], size=box.get("size",18), bold=box.get("bold",False))
        lines.append(f"f.rect(*{box['box']!r}, **{style!r})")
    for i, edge in enumerate(plan["edges"]):
        style = dict(color=edge["color"], lw=2, dash=(7, 5) if edge.get("dashed") else None,
                     head=10, name=f"Edge{i+1}")
        lines.append(f"f.arrow(*{edge['points']!r}, **{style!r})")
    return "\n".join(lines) + "\n"


def legacy(args, out):
    """Run the original entry point in a disposable replica of its layout."""
    if not re.fullmatch(r"[a-zA-Z0-9_.-]+", args.id) or args.id in {".", ".."}:
        raise ValueError("Invalid figure ID")
    if args.library and (args.spec or args.reference or args.plan or args.tools or args.draft_cache):
        raise ValueError("Use --library for an existing figure, or --tools and explicit inputs")
    with tempfile.TemporaryDirectory(prefix="paperfig-legacy-") as temp:
        root = Path(temp)
        tools = args.library / "_tools" if args.library else args.tools
        if tools is None or not (tools / "refine.py").is_file():
            raise ValueError("Supply --library or a trusted --tools directory")
        shutil.copytree(tools, root / "_tools", ignore=shutil.ignore_patterns(".venv", "__pycache__", "tests"))
        specs = root / "精修版" / "_specs"
        specs.mkdir(parents=True)
        (root / "manifest").mkdir()
        if args.library:
            row = next(item for item in read(args.library / "manifest/figures.json") if item["id"] == args.id)
            if row["pattern"] != "framework":
                raise ValueError("The fidelity entry expects a framework figure")
            suffix = Path(row["image"]).suffix
            reference = args.library / "originals/framework" / (args.id + suffix)
            for ext in (".py", ".draft.json"):
                cached = args.library / "精修版/_specs" / (args.id + ext)
                if cached.is_file():
                    shutil.copy2(cached, specs)
        else:
            reference = args.reference
            if reference is None or (args.plan is None) == (args.spec is None):
                raise ValueError("Supply --reference and exactly one of --plan or --spec")
            if reference.suffix.lower() not in {".png", ".jpg", ".jpeg"}:
                raise ValueError("Legacy references must be PNG or JPEG")
            row = dict(id=args.id, venue="local", year=0, title=args.id, pattern="framework", image=reference.name)
            target = specs / (args.id + ".py")
            if args.plan:
                plan = read(args.plan)
                with Image.open(reference) as image:
                    if list(image.size) != plan["canvas"]:
                        raise ValueError("Reference dimensions differ from the plan")
                target.write_text(legacy_spec(plan), encoding="utf-8")
                # Explicit measurements live in the supplied plan, so OCR is optional.
                write(specs / (args.id + ".draft.json"), {})
            else:
                shutil.copy2(args.spec, target)
                if args.draft_cache:
                    shutil.copy2(args.draft_cache, specs / (args.id + ".draft.json"))
        write(root / "manifest/figures.json", [row])
        originals = root / "originals/framework"
        originals.mkdir(parents=True)
        shutil.copy2(reference, originals / (args.id + Path(row["image"]).suffix))
        with Image.open(reference) as image:
            width, height = image.size
        crop = args.crop or (0, 0, width // 2, height // 2)
        if not (0 <= crop[0] < crop[2] <= width and 0 <= crop[1] < crop[3] <= height):
            raise ValueError("Crop must lie inside the image")

        def run(stage, *extra):
            cmd = [sys.executable, "-B", str(root / "_tools/refine.py"), stage, args.id, *map(str,extra)]
            log = out / (stage + ".log")
            with log.open("w", encoding="utf-8") as handle:
                process = subprocess.run(cmd, cwd=root, stdout=handle, stderr=subprocess.STDOUT,
                                         env={**os.environ, "PYTHONIOENCODING": "utf-8"})
            if process.returncode:
                raise RuntimeError(f"{stage} failed. See {log}")

        run("draft")
        run("build")
        run("zoom", *crop)
        for suffix in ("vsdx", "png"):
            shutil.copy2(root / "精修版/framework" / f"{args.id}.{suffix}", out / f"figure.{suffix}")
        shutil.copy2(specs / (args.id + ".py"), out / "figure-spec.py")
        reopen(out / "figure.vsdx", out, args.probe)
        compare(reference, out / "figure.png", out / "comparison.png")
        compare(reference, out / "figure.png", out / "detail.png", crop)
        if args.accept:
            run("done", args.accept)
            shutil.copy2(root / "精修版/精修进度.jsonl", out / "acceptance.jsonl")


def framework(args, out):
    plan = read(args.plan)
    draft = read(args.provenance)
    if not draft.get("source") or draft.get("sha256") != digest(args.draft):
        raise ValueError("Draft source and matching SHA-256 required")
    facts = read(args.facts)
    nodes = {box["id"]: box["text"] for box in plan["boxes"]}
    edges = [[edge["from"],edge["to"]] for edge in plan["edges"]]
    if len(nodes) != len(plan["boxes"]) or nodes != facts["labels"]:
        raise ValueError("Plan labels differ from the locked facts")
    if sorted(edges) != sorted(facts["edges"]):
        raise ValueError("Plan routes differ from the locked facts")
    boxes = {box["id"]: box["box"] for box in plan["boxes"]}
    for edge in plan["edges"]:
        for name, (x, y) in zip((edge["from"], edge["to"]), (edge["points"][0], edge["points"][-1])):
            l, t, r, b = boxes[name]
            if not (l <= x <= r and t <= y <= b and (x in (l,r) or y in (t,b))):
                raise ValueError(f"Arrow endpoint misses border of {name}")
    with Image.open(args.draft) as image:
        if list(image.size) != plan["canvas"]:
            raise ValueError("Draft must have the exact plan dimensions")
    draw(plan, out)
    reopen(out / "figure.vsdx", out, args.probe)
    rasterize(out / "figure.pdf", out / "figure.png", tuple(plan["canvas"]))
    compare(args.draft, out / "figure.png", out / "comparison.png")
    write(out / "provenance.json", {"draft": draft, "facts_sha256": digest(args.facts),
                                     "plan_sha256": digest(args.plan)})


def standalone(args, out):
    if args.plan is None or args.reference is None or any((args.library, args.tools, args.spec, args.accept, args.draft_cache)):
        raise ValueError("Standalone refinement needs --plan and --reference")
    plan = read(args.plan)
    with Image.open(args.reference) as image:
        if list(image.size) != plan["canvas"]:
            raise ValueError("Reference dimensions differ from the plan")
    draw(plan, out)
    reopen(out / "figure.vsdx", out, args.probe)
    rasterize(out / "figure.pdf", out / "figure.png", tuple(plan["canvas"]))
    compare(args.reference, out / "figure.png", out / "comparison.png")
    if args.crop:
        compare(args.reference, out / "figure.png", out / "detail.png", args.crop)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    routes = parser.add_subparsers(dest="route", required=True)
    fidelity = routes.add_parser("refine")
    fidelity.add_argument("id")
    for name in ("library", "tools", "plan", "spec", "reference", "draft-cache"):
        fidelity.add_argument("--" + name, type=Path)
    fidelity.add_argument("--crop", type=int, nargs=4)
    fidelity.add_argument("--standalone", action="store_true", help="Draw an explicit plan without a legacy library")
    fidelity.add_argument("--accept", help="Reviewer note to record after visual acceptance")
    original = routes.add_parser("framework")
    for name in ("plan", "facts", "draft", "provenance"):
        original.add_argument("--" + name, required=True, type=Path)
    for route in (fidelity, original):
        route.add_argument("--probe", help="NameU of a top-level editable text shape")
    results = routes.add_parser("results")
    for name in ("csv", "style"):
        results.add_argument("--" + name, required=True, type=Path)
    for route in (fidelity, original, results):
        route.add_argument("--out", required=True, type=Path)
    args = parser.parse_args()
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=False)
    if args.route == "refine":
        (standalone if args.standalone else legacy)(args, out)
    elif args.route == "framework":
        framework(args, out)
    else:
        from results import plot

        plot(args.csv, args.style, out)


if __name__ == "__main__":
    main()
