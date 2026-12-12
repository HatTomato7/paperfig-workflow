"""Assemble the five aligned proofs and verify locked-source edit evidence."""
import argparse
from pathlib import Path

import fitz
from PIL import Image, ImageDraw, ImageFont

from paperfig import digest, read, write


def compile_review(root):
    root=root.resolve()
    faithful=root/"faithful"
    order=("dust","sam","ldm","detr","albef")
    names=("DUSt3R","SAM 2","Latent diffusion","Deformable DETR","ALBEF")
    evidence={}
    pane_width=810
    gap=18
    row_bounds=[]
    with fitz.open() as whole:
        for key in order:
            run=faithful/key
            source=root/key/"round-02"/"candidate.png"
            measured=read(run/"trace.json")
            result=read(run/"visio-check.json")
            metrics=read(run/"metrics.json")
            assert measured["source_sha256"]==digest(source)==metrics["source_sha256"]
            assert result["pages"]==2 and result["foreign_second"]==1
            assert result["foreign_first"]==len(measured["photos"])
            assert result["text_edit_reopened"] and result["moved_inches"]=={"contour":.08,"route":.08}
            with Image.open(source) as raster, Image.open(run/"figure.png") as drawing:
                assert raster.size==drawing.size==tuple(metrics["canvas"])
                height=round(pane_width*drawing.height/drawing.width)
                row_bounds.append((raster.convert("RGB").resize((pane_width,height),Image.Resampling.LANCZOS),
                                   drawing.convert("RGB").resize((pane_width,height),Image.Resampling.LANCZOS)))
            with fitz.open(run/"comparison.pdf") as pdf:
                first=len(whole)
                whole.insert_pdf(pdf)
                if first==0:
                    toc=[]
                toc.append([1,names[order.index(key)],first+1])
            evidence[key]={**metrics,"visio":result}
        whole.set_toc(toc)
        whole.save(faithful/"COMPARISONS.pdf",garbage=3,deflate=True)
    canvas=Image.new("RGB",(pane_width*2+3*gap,90+sum(a.height+54 for a,b in row_bounds)),"#eef3f7")
    draw=ImageDraw.Draw(canvas)
    title_font=ImageFont.truetype("arialbd.ttf",26)
    font=ImageFont.truetype("arial.ttf",19)
    draw.text((gap,17),"Locked second-round image",font=title_font,fill="#172e42")
    draw.text((pane_width+2*gap,17),"Editable Visio facsimile",font=title_font,fill="#172e42")
    y=64
    for (a,b),name in zip(row_bounds,names):
        draw.text((gap,y),name,font=font,fill="#172e42")
        y+=28
        canvas.paste(a,(gap,y))
        canvas.paste(b,(pane_width+2*gap,y))
        y+=a.height+26
    canvas.crop((0,0,canvas.width,y)).save(faithful/"OVERVIEW.png")
    write(faithful/"AUDIT.json",evidence)
    for key,m in evidence.items():
        offsets=[a["faithful"]["xy_pixels"] for a in m["anchors"]]
        print(key,m["mean_abs_rgb"],m["previous_mean_abs_rgb"],offsets,m["visio"]["foreign_first"])


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root",type=Path)
    args=parser.parse_args()
    compile_review(args.root)
