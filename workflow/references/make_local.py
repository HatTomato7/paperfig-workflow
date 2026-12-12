"""Regenerate the three original Paperfig style examples."""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).parent
FONT = ImageFont.truetype("arial.ttf", 26)


def plate(filename, nodes, edges):
    image = Image.new("RGB", (900, 340), "white")
    draw = ImageDraw.Draw(image)
    for x, y, label, fill in nodes:
        draw.rounded_rectangle((x-106, y-37, x+106, y+37), 16, fill=fill)
        draw.text((x, y), label, font=FONT, fill="#162f42", anchor="mm")
    for x, y, end, ey in edges:
        draw.line([(x, y), ((x+end)//2, y), ((x+end)//2, ey), (end, ey)], fill="#456076", width=4)
        draw.polygon([(end, ey), (end-11, ey-6), (end-11, ey+6)], fill="#456076")
    image.save(ROOT / filename)


plate("linear.png", [(145,170,"Raw signal","#eaf0f5"), (450,170,"Smooth","#f6e8da"),
                     (755,170,"Filtered signal","#e2f3eb")], [(251,170,344,170),(556,170,649,170)])
plate("split.png", [(145,170,"Mixed input","#eaf0f5"),(450,75,"Select warm","#f6e8da"),
                    (450,265,"Select cool","#dcebf6"),(755,75,"Warm mask","#f6e8da"),
                    (755,265,"Cool mask","#dcebf6")],
      [(251,170,344,75),(251,170,344,265),(556,75,649,75),(556,265,649,265)])
plate("merge.png", [(145,75,"Image A","#dcebf6"),(145,265,"Image B","#dcebf6"),
                    (450,170,"Average","#f6e8da"),(755,170,"Blend","#e2f3eb")],
      [(251,75,344,170),(251,265,344,170),(556,170,649,170)])
