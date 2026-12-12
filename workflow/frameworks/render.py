"""Build and review large frameworks from archived prompts, images and layouts."""
from argparse import ArgumentParser, Namespace
from pathlib import Path
from tempfile import TemporaryDirectory

import fitz
from PIL import Image, ImageOps

import diagram
from workflow.frameworks import layouts


def artwork(run, crops, boxes):
    """Recover independent illustration tiles from explicitly recorded crop rectangles."""
    assets = run / "art"
    assets.mkdir(exist_ok=True)
    for name, spec in crops.items():
        image_path = run / f"round-{spec['round']:02}" / "candidate.png"
        with Image.open(image_path) as im:
            width, height = im.size
            crop = [round(value*dimension) for value, dimension in zip(spec["crop"], (width, height, width, height))]
            target_width, target_height = boxes[name]
            tile = ImageOps.fit(im.crop(crop).convert("RGB"), (target_width*2, target_height*2))
            tile.save(assets / f"{name}.png")


def build(root, key):
    run = root / key
    plan = diagram.read(run / "plan.json")
    spec = diagram.read(run / "native-input.json")
    crop_specs = spec["art"]
    composition = layouts.Figure(plan)
    getattr(layouts, key)(composition, run)
    geometry = composition.output()
    boxes = {}
    for item in geometry["illustrations"]:
        if "file" in item:
            left, top, right, bottom = item["box"]
            boxes.setdefault(Path(item["file"]).stem, (right-left, bottom-top))
    if set(crop_specs) != set(boxes):
        raise ValueError("Crop IDs differ from the artwork IDs in the layout")
    artwork(run, crop_specs, boxes)
    selection = diagram.read(run / "selection.json")
    geometry.update(column_mm=180, candidate_sha256=selection["candidate_sha256"], redraw_notes=spec["notes"])
    diagram.write(run / "geometry.json", geometry)
    diagram.build(Namespace(file=run / "geometry.json", probe=spec["probe"]), run)
    export(run, geometry["canvas"], selection["round"])


def at_width(pdf, target, width_mm=180):
    with fitz.open(pdf) as source, fitz.open() as resized:
        page = source[0]
        points = width_mm / 25.4 * 72
        output = resized.new_page(width=points, height=points*page.rect.height/page.rect.width)
        output.show_pdf_page(output.rect, source, 0)
        resized.save(target)


def three_way(paths, out, column_mm=180):
    col = column_mm / 25.4 * 72
    sizes = []
    for path in paths:
        with Image.open(path) as im:
            sizes.append(col*im.height/im.width)
    with fitz.open() as doc:
        page = doc.new_page(width=col+40, height=sum(sizes)+110)
        y = 27
        for title, h, path in zip(("Paper reference", "Selected ImageGen draft", "Native Visio"), sizes, paths):
            page.insert_text((20,y-6),title,fontsize=10)
            page.insert_image(fitz.Rect(20,y,20+col,y+h),filename=str(path))
            y += h+24
        page.insert_text((20,page.rect.height-13),"Each image spans 180 mm at 100% print scale.",fontsize=8)
        doc.save(out)


def export(run, canvas, selected):
    native = run / "native"
    with TemporaryDirectory(dir=run) as temporary:
        resized = Path(temporary) / "figure.pdf"
        at_width(native / "figure.pdf", resized)
        resized.replace(native / "figure.pdf")
    svg = native / "figure.svg"
    width, height = canvas
    content = svg.read_text(encoding="utf-8")
    original_size = f'width="{width/100:g}in" height="{height/100:g}in"'
    if original_size not in content:
        raise ValueError("Unexpected Visio SVG page dimensions")
    content = content.replace(original_size, f'width="180mm" height="{180*height/width:g}mm"', 1)
    svg.write_text(content, encoding="utf-8")
    png_width = round(180/25.4*300)
    diagram.rasterize(native / "figure.pdf", native / "figure.png", (png_width, round(png_width*height/width)))
    with Image.open(native/"figure.png") as source:
        raster = source.copy()
    raster.save(native/"figure.png", dpi=(300,300))
    raster.thumbnail((950,950))
    raster.save(native/"preview.png")
    reference = next((run/"references").glob("*-original.png"))
    candidate = run/f"round-{selected:02}"/"candidate.png"
    three_way([reference,candidate,native/"figure.png"],native/"three-way-180mm.pdf")


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("key", choices=("dust","sam","ldm","detr","albef"))
    args=parser.parse_args()
    build(args.root.resolve(),args.key)
