"""Make original shareable pixel inputs and exact median-filter outputs."""
import argparse
from pathlib import Path
import random

from PIL import Image, ImageDraw, ImageFilter


def arrays(out):
    out.mkdir(parents=True, exist_ok=True)
    clean = Image.new("L", (32, 32), 195)
    pen = ImageDraw.Draw(clean)
    pen.rectangle((0, 24, 31, 31), fill=92)
    pen.polygon([(11, 25), (13, 10), (18, 10), (20, 25)], fill=246)
    pen.rectangle((12, 8, 19, 11), fill=52)
    pen.polygon([(11, 8), (16, 4), (20, 8)], fill=45)
    pen.rectangle((15, 20, 17, 25), fill=52)
    noisy = clean.copy()
    rng = random.Random(37)
    for pixel in rng.sample(range(1024), 132):
        noisy.putpixel((pixel % 32, pixel // 32), rng.choice((0, 255)))
    median = noisy.filter(ImageFilter.MedianFilter(3))
    for name, image in (("clean", clean), ("noisy", noisy), ("restored", median)):
        image.save(out / f"{name}.png")
        image.resize((256, 256), Image.Resampling.NEAREST).save(out / f"{name}-preview.png")
    neighborhood = noisy.crop((14, 13, 17, 16))
    neighborhood.resize((192, 192), Image.Resampling.NEAREST).save(out / "neighborhood-preview.png")
    (out / "neighborhood.txt").write_text(
        f"Row-major neighborhood at (15, 14): {list(neighborhood.get_flattened_data())}\n"
        f"Median at (15, 14): {median.getpixel((15, 14))}\n",
        encoding="utf-8",
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out", type=Path)
    arrays(parser.parse_args().out)
