"""Use round two's measured placement and exact demo pixel data in Visio."""
import argparse
from hashlib import sha256
from itertools import groupby
import json
from pathlib import Path

from PIL import Image


def rectangles(filepath, name, center):
    side = 7
    left = center - 16 * side
    top = 88
    with Image.open(filepath) as image:
        for row in range(32):
            col = 0
            for value, group in groupby(image.crop((0, row, 32, row + 1)).get_flattened_data()):
                length = len(list(group))
                x = left + col * side
                y = top + row * side
                yield {"id": f"{name}_{row}_{col}", "box": [x, y, x + length * side, y + side],
                       "fill": "#" + f"{value:02x}" * 3}
                col += length


def geometry(data, reference):
    boxes = []
    for ident, label, left, right, fill in (
        ("Noisy", "Noisy image", 28, 324, "#e6eff8"),
        ("Median", "3 × 3 median", 384, 666, "#faeada"),
        ("Restored", "Restored image", 726, 1022, "#e2f3e9"),
    ):
        boxes.append({"id": ident, "text": label, "box": [left, 55, right, 384],
                      "fill": fill, "stroke": fill, "rounding": 27, "size": 28,
                      "bold": True, "bottom_margin": 29})
    edges = [
        {"from": "Noisy", "to": "Median", "points": [[324, 208], [384, 208]], "color": "#10283e", "weight": 3.2},
        {"from": "Median", "to": "Restored", "points": [[666, 208], [726, 208]], "color": "#10283e", "weight": 3.2},
    ]
    illustrations = list(rectangles(data / "noisy.png", "NoisyPixel", 176))
    illustrations.extend(rectangles(data / "restored.png", "RestoredPixel", 874))
    for row in range(3):
        for col in range(3):
            x, y = 435 + 60 * col, 110 + 60 * row
            illustrations.append({"id": f"Window_{row}_{col}", "box": [x, y, x + 60, y + 60],
                                  "fill": "#ed9b55" if row == col == 1 else "#fffaf5",
                                  "stroke": "#10283e", "weight": 2})
    return {"canvas": [1050, 435], "font": "Arial", "boxes": boxes, "edges": edges,
            "illustrations": illustrations, "candidate_sha256": sha256(reference.read_bytes()).hexdigest(),
            "redraw_notes": "Scale measured round-two card edges and centerline to 1050 × 435. "
            "Recreate the two tile illustrations from the exact deterministic samples as identical-color row runs; "
            "recreate the 3 × 3 icon as nine editable cells. Flatten decorative shading."}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("data", type=Path)
    parser.add_argument("reference", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    args.output.write_text(json.dumps(geometry(args.data, args.reference), ensure_ascii=False, indent=2) + "\n",
                           encoding="utf-8")
