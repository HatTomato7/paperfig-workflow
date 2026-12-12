"""Verify the five archived outputs and write a convenient review atlas."""
import argparse
import re
from pathlib import Path

import fitz
from PIL import Image, ImageDraw, ImageFont

import diagram


def width_mm(points):
    return points * 25.4 / 72


def check(root, key):
    run = root / key
    diagram.verified_review(run / "round-01")
    diagram.verified_review(run / "round-02")
    native = run / "native"
    visio = diagram.read(native / "visio-check.json")
    geometry = diagram.read(native / "geometry.json")
    plan = diagram.read(run / "plan.json")
    diagram.validate_native(plan, geometry)
    assert visio["pages"] == 2 and visio["reference_foreign_shapes"] == 1
    assert visio["native_shape_count"] > len(plan["labels"])
    assert visio["text_persisted"] and visio["movement_inches"] == .08 and visio["moved_endpoints"]
    assets = sum("file" in item for item in geometry["illustrations"])
    assert visio["foreign_shapes"] == assets
    fixed = []
    for i, edge in enumerate(geometry["edges"], 1):
        edge_id = f"Edge{i}"
        if len(edge["points"]) == 2 or edge.get("glue"):
            assert visio["edge_ports"][edge_id] == {"9": edge["from"], "12": edge["to"]}
        else:
            assert not visio["edge_glue"][edge_id] and edge.get("vector_tip")
            fixed.append(edge_id)
    with fitz.open(native/"figure.pdf") as doc:
        assert len(doc)==1 and abs(width_mm(doc[0].rect.width)-180)<.01
        art = doc[0].get_images()
        assert len(art) == len({item["file"] for item in geometry["illustrations"] if "file" in item}) or len(art) == assets
        assert len(doc[0].get_drawings()) >= len(plan["edges"])
        text = " ".join(doc[0].get_text().split()).replace(" – ", "–")
        for label in plan["labels"].values():
            assert " ".join(label.split()) in text, (key,label,text)
    with fitz.open(native/"three-way-180mm.pdf") as doc:
        info = doc[0].get_image_info()
        assert len(info)==3 and all(abs(width_mm(r["bbox"][2]-r["bbox"][0])-180)<.01 for r in info)
    svg=(native/"figure.svg").read_text(encoding="utf-8")
    assert 'width="180mm"' in svg and svg.count("data:image/png;base64") == assets
    assert not re.search(r'xlink:href="(?!#|data:)[^"]+', svg)
    with Image.open(native/"figure.png") as raster:
        assert abs(raster.width / raster.info["dpi"][0] * 25.4 - 180) < .1
    return dict(native=visio["native_shape_count"], embedded=assets, glue=visio["glue_records"],
                fixed=fixed, moved=visio["moved_endpoints"], width_mm=180, pdf=visio["pdf_export"])


def atlas(root, keys):
    previews=[]
    for key in keys:
        with Image.open(root/key/"native/preview.png") as source:
            previews.append(source.convert("RGB"))
    width, gap = 950, 16
    grouped = [previews[:2], previews[2:4], previews[4:]]
    heights = [max(im.height for im in row) for row in grouped]
    index=Image.new("RGB",(2*width+3*gap,sum(heights)+4*gap),"#EDF2F6")
    y=gap
    for row,height in zip(grouped,heights):
        for col,frame in enumerate(row):
            index.paste(frame,(gap+col*(width+gap),y))
        y+=height+gap
    index.save(root/"PREVIEWS.png")


def main():
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("root",type=Path)
    args=cli.parse_args()
    keys=("dust","sam","ldm","detr","albef")
    evidence = {name:check(args.root,name) for name in keys}
    diagram.write(args.root/"VALIDATION.json",evidence)
    atlas(args.root,keys)
    for name,result in evidence.items():
        print(name,result)


if __name__=="__main__":
    main()
