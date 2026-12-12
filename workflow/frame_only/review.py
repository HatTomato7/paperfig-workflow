"""Collect print proofs, previews and ZIPs for the five blank frameworks."""
from argparse import ArgumentParser
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED

import fitz
from PIL import Image, ImageDraw, ImageFont

from paperfig import read, write


CASES=(("dust","DUSt3R"),("sam","SAM 2"),("ldm","Latent diffusion"),
       ("detr","Deformable DETR"),("albef","ALBEF"))
DELIVERY=("figure.vsdx","figure.pdf","figure.png","comparison.pdf","visio-check.json")


def review(root):
    root=root.resolve()
    frame=root/"frame-only"
    rows=[]
    audits={}
    width=875
    gap=16
    with fitz.open() as proofs, ZipFile(frame/"FIVE-VISIO-FRAMES.zip","w",ZIP_DEFLATED) as zip_all:
        toc=[]
        for key,label in CASES:
            run=frame/key
            audit=read(run/"visio-check.json")
            assert audit["first_page_foreign"]==0 and audit["second_page_foreign"]==1
            assert audit["fill_reopened"] and audit["follows_group"] and audit["text_reopened"]
            audits[key]=audit
            with ZipFile(run/"frame.zip","w",ZIP_DEFLATED) as zip_case:
                for file in DELIVERY:
                    zip_case.write(run/file,file)
                    zip_all.write(run/file,f"{key}/{file}")
            with fitz.open(run/"comparison.pdf") as doc:
                toc.append([1,label,len(proofs)+1])
                proofs.insert_pdf(doc)
            original=Image.open(run/"source-masked.png").convert("RGB")
            native=Image.open(run/"figure.png").convert("RGB")
            assert original.size==native.size
            size=(width,round(width*original.height/original.width))
            rows.append((label,original.resize(size,Image.Resampling.LANCZOS),native.resize(size,Image.Resampling.LANCZOS)))
        proofs.set_toc(toc)
        proofs.save(frame/"COMPARISONS.pdf",garbage=3,deflate=True)
    write(frame/"AUDIT.json",audits)
    full=Image.new("RGB",(width*2+3*gap,54+sum(row[1].height+48 for row in rows)),"#eaf1f6")
    pen=ImageDraw.Draw(full)
    h=ImageFont.truetype("arialbd.ttf",25)
    s=ImageFont.truetype("arial.ttf",19)
    pen.text((gap,12),"Locked source with image interiors masked",font=h,fill="#193249")
    pen.text((width+2*gap,12),"Visio frame-only export",font=h,fill="#193249")
    y=58
    for label,left,right in rows:
        pen.text((gap,y),label,font=s,fill="#193249")
        y+=26
        full.paste(left,(gap,y)); full.paste(right,(width+2*gap,y))
        y+=left.height+22
    full.crop((0,0,full.width,y)).save(frame/"OVERVIEW.png")
    for key,audit in audits.items():
        print(key,len(audit["named_slots"]),audit["group_count"],audit["double_glued"],audit["routes"],
              audit["fixed_or_one_sided"])


if __name__=="__main__":
    parser=ArgumentParser(description=__doc__)
    parser.add_argument("root",type=Path)
    args=parser.parse_args()
    review(args.root)
