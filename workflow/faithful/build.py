"""Build an audit-ready Visio facsimile from locked source pixel coordinates."""
import argparse
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw
import fitz

from diagram import export_vector_pdf
from paperfig import digest, rasterize, read, write
from visio import rgb, session
from workflow.faithful import trace

ROOT = Path(__file__).parent


def plan(source, spec, ocr, out, palette):
    photo_dir=out/"assets"
    photo_dir.mkdir(exist_ok=True)
    src=np.array(Image.open(source).convert("RGB"))
    labels,text_mask=trace.text_items(src,spec,ocr)
    drawings,photo_mask=trace.photos(src,spec,photo_dir)
    # Glyph erasure is local; untouched linework remains paired to original pixels.
    clean=cv2.inpaint(src,text_mask,4,cv2.INPAINT_NS)
    inking,ink_mask=trace.ink_contours(clean,photo_mask)
    clean=cv2.inpaint(clean,ink_mask,4,cv2.INPAINT_NS)
    clean=trace.nearest_background(clean,photo_mask.astype(bool))
    vectors=trace.contours(clean,photo_mask,palette)+inking
    tiles=trace.grid_cells(src,spec)
    measured=dict(canvas=[src.shape[1],src.shape[0]],source_sha256=digest(source),
                  contours=vectors,labels=labels,photos=drawings,cells=tiles,
                  plates=trace.gradient_plates(src,spec,photo_mask),
                  crops=[[round(c*src.shape[1]/955) for c in box] for box in spec["regions"]],
                  native_rectangles=spec.get("nativeRects",[]))
    write(out/"trace.json",measured)
    return measured


def color(shape, cell, value):
    shape.CellsU(cell).FormulaU=rgb(value)


def page_size(page, width, height):
    for axis,value in (("PageWidth",width),("PageHeight",height)):
        page.PageSheet.CellsU(axis).ResultIU=value/100


def picture(page, filename, bounds, height):
    x0,y0,x1,y1=bounds
    shape=page.Import(str(filename))
    for name,value in (("Width",(x1-x0)/100),("Height",(y1-y0)/100),
                       ("PinX",(x0+x1)/200),("PinY",(height-(y0+y1)/2)/100)):
        shape.CellsU(name).ResultIU=value
    return shape


def draw(device, out, source):
    width,height=device["canvas"]
    filename=out/"figure.vsdx"
    with session() as app:
        doc=app.Documents.Add("")
        try:
            page=doc.Pages.Item(1)
            page.Name="Faithful trace"
            page_size(page,width,height)
            layers={name:page.Layers.Add(name) for name in ("Color contours","Linework","Labels","Image details")}
            route=None
            sample=None
            def rectangle(bounds):
                x,y,r,b=bounds
                return page.DrawRectangle(x/100,(height-b)/100,r/100,(height-y)/100)

            def place_plates():
                for item in device["plates"]:
                    shape=rectangle(item["box"])
                    shape.NameU=item["id"]
                    shape.CellsU("LinePattern").ResultIU=0
                    shape.CellsU("Rounding").ResultIU=item["radius"]/100
                    if not shape.SectionExists(249,0):
                        shape.AddSection(249)
                    for idx,stop in enumerate(item["stops"]):
                        row=shape.AddRow(249,-2,0)
                        shape.CellsSRC(249,row,0).FormulaU=rgb(stop)
                        shape.CellsSRC(249,row,2).ResultIU=idx
                    shape.CellsU("FillGradientEnabled").FormulaU="TRUE"
                    shape.CellsU("FillGradientDir").ResultIU=0
                    shape.CellsU("FillGradientAngle").FormulaU="90 deg"
                    layers["Color contours"].Add(shape,0)

            plates_added=False
            for element in device["contours"]:
                if not plates_added and element["id"].startswith("Ink"):
                    place_plates()
                    plates_added=True
                points=element["points"]
                array=[c for x,y in points+[points[0]] for c in ((x+.5)/100,(height-y-.5)/100)]
                shape=page.DrawPolyline(array,0)
                shape.NameU=element["id"]
                shape.CellsU("LinePattern").ResultIU=0
                shape.CellsU("FillPattern").ResultIU=1
                color(shape,"FillForegnd",element["fill"])
                x0,y0,x1,y1=element["extent"]
                linework=element["dark"] and (max(x1-x0,y1-y0)>=24)
                layers["Linework" if linework else "Color contours"].Add(shape,0)
                if sample is None and 100<element["area"]<20000 and not linework:
                    sample=shape.ID
                if route is None and linework and max(x1-x0,y1-y0)>30 and min(x1-x0,y1-y0)<30:
                    route=shape.ID
            for item in device["photos"]:
                shape=picture(page,out/item["file"],item["box"],height)
                shape.NameU=item["id"]
                layers["Image details"].Add(shape,0)

            for cell in device["cells"]:
                shape=rectangle(cell["box"])
                shape.NameU=cell["id"]
                color(shape,"FillForegnd",cell["fill"])
                color(shape,"LineColor",cell["stroke"])
                shape.CellsU("LineWeight").FormulaU=f'{cell["weight"]} pt'
                layers["Color contours"].Add(shape,0)
            for i,(x,y,r,b,stroke,weight) in enumerate(device["native_rectangles"],1):
                factor=width/955
                shape=rectangle([v*factor for v in (x,y,r,b)])
                shape.NameU=f"DetectionBox{i}"
                shape.CellsU("FillPattern").ResultIU=0
                shape.CellsU("LineWeight").FormulaU=f'{weight*factor*.72} pt'
                color(shape,"LineColor",stroke)
                layers["Linework"].Add(shape,0)
            for item in device["labels"]:
                x,y,r,b=item["ink_box"]
                # Text remains single-line and editable. Its glyphs are centered on measured ink.
                cx,cy=(x+r)/2,(y+b)/2
                length=max(300,(r-x)*1.85)
                radius=item["size"]*.88
                shape=rectangle((cx-length/2,cy-radius,cx+length/2,cy+radius))
                shape.NameU=item["id"]
                shape.Text=item["text"]
                shape.CellsU("LinePattern").ResultIU=0
                shape.CellsU("FillPattern").ResultIU=0
                shape.CellsU("Char.Font").ResultIU=doc.Fonts.Item(item["font"]).ID
                shape.CellsU("Char.Style").ResultIU=item["font_style"]
                shape.CellsU("Char.Size").FormulaU=f'{item["size"]*.72} pt'
                for margin in ("LeftMargin","RightMargin","TopMargin","BottomMargin"):
                    shape.CellsU(margin).ResultIU=0
                shape.CellsU("Para.HorzAlign").ResultIU=1
                color(shape,"Char.Color",item["ink"])
                layers["Labels"].Add(shape,0)
            original=doc.Pages.Add()
            original.Name="Source reference"
            page_size(original,width,height)
            picture(original,source,(0,0,width,height),height)
            doc.SaveAs(str(filename))
            doc.Saved=True
            doc.Close()
            doc=app.Documents.Open(str(filename))
            page=doc.Pages.Item(1)
            page.Export(str(out/"figure.svg"))
            doc.ExportAsFixedFormat(1,str(out/"figure.pdf"),1,2,1,1,False,False,False,False,False)
            result=dict(visio=app.Version,pages=doc.Pages.Count,shapes=page.Shapes.Count,
                        foreign_first=sum(sh.Type==4 for sh in page.Shapes),
                        foreign_second=sum(sh.Type==4 for sh in doc.Pages.Item(2).Shapes),
                        labels=len(device["labels"]), color_contours=len(device["contours"]),
                        glue_records=page.Connects.Count, fixed_linework=True)
            label=page.Shapes.ItemU(device["labels"][0]["id"])
            label.Text += " [edit check]"
            pos={}
            for category,identifier in (("contour",sample),("route",route)):
                if identifier is None:
                    continue
                shape=page.Shapes.ItemFromID(identifier)
                old=shape.CellsU("PinX").ResultIU
                shape.CellsU("PinX").ResultIU=old+.08
                pos[category]=(identifier,old)
            target=out/"edit-check.vsdx"
            doc.SaveAs(str(target))
            doc.Close()
            doc=app.Documents.Open(str(target))
            page=doc.Pages.Item(1)
            result["text_edit_reopened"]=page.Shapes.ItemU(device["labels"][0]["id"]).Text.endswith(" [edit check]")
            result["moved_inches"]={k:round(page.Shapes.ItemFromID(i).CellsU("PinX").ResultIU-x,5) for k,(i,x) in pos.items()}
        finally:
            doc.Saved=True
            doc.Close()
    assert result["pages"]==2 and result["foreign_first"]==len(device["photos"]) and result["foreign_second"]==1
    assert result["text_edit_reopened"] and all(value==.08 for value in result["moved_inches"].values())
    result["export"]=export_vector_pdf(out,device["canvas"],result["foreign_first"])
    write(out/"visio-check.json",result)


def compare(out,source,previous,measured):
    src=np.array(Image.open(source).convert("RGB"))
    new=np.array(Image.open(out/"figure.png").convert("RGB"))
    size=src.shape[1],src.shape[0]
    old=np.asarray(Image.open(previous).convert("RGB").resize(size,Image.Resampling.LANCZOS))
    difference=np.abs(src.astype(np.float32)-new.astype(np.float32))
    old_delta=np.abs(src.astype(np.float32)-old.astype(np.float32))
    overlay=lambda a,b: Image.blend(Image.fromarray(a),Image.fromarray(b),.50)
    overlay(src,new).save(out/"overlay.png")
    intensity=np.clip(difference.mean(2)*5,0,255).astype(np.uint8)
    heat=cv2.applyColorMap(intensity,cv2.COLORMAP_INFERNO)[:,:,::-1]
    Image.fromarray(heat).save(out/"heat.png")
    records=[]
    sgray=cv2.cvtColor(src,cv2.COLOR_RGB2GRAY)
    ngray=cv2.cvtColor(new,cv2.COLOR_RGB2GRAY)
    pgray=cv2.cvtColor(old,cv2.COLOR_RGB2GRAY)
    registered=[]
    panels=[("Locked source",src),("First-page Visio",new),("50% locked-source overlay",np.array(overlay(src,new))),
            ("Absolute pixel difference (5× gain)",heat),("Earlier scientific redraw",old)]
    for i,(left,top,right,bottom) in enumerate(measured["crops"],1):
        pad=16
        if right-left+pad*2>size[0] or bottom-top+pad*2>size[1]:
            continue
        expanded=(max(0,left-pad),max(0,top-pad),min(size[0],right+pad),min(size[1],bottom+pad))
        l,t,r,b=expanded
        template=sgray[top:bottom,left:right]
        if template.size<64 or template.std()<3:
            continue
        offsets={}
        for label,img in (("faithful",ngray),("previous",pgray)):
            fit=cv2.matchTemplate(img[t:b,l:r],template,cv2.TM_CCOEFF_NORMED)
            _,score,_,(x,y)=cv2.minMaxLoc(fit)
            offsets[label]={"xy_pixels":[l+x-left,t+y-top],"correlation":round(score,3)}
        records.append({"anchor":i,"source_bounds":[left,top,right,bottom],**offsets})
        registered.append((f"Detail {i} · source / Visio / heat",[src[top:bottom,left:right],new[top:bottom,left:right],heat[top:bottom,left:right]]))
    with fitz.open() as pdf:
        wpt,hpt=760,400
        for title,img in panels:
            page=pdf.new_page(width=wpt,height=hpt+35)
            page.insert_text((21,24),title,fontsize=12)
            blob=cv2.imencode(".png",img[:,:,::-1])[1].tobytes()
            page.insert_image(fitz.Rect(18,34,wpt-18,hpt+28),stream=blob)
        for title,images in registered:
            page=pdf.new_page(width=wpt,height=hpt)
            page.insert_text((21,24),title.replace("·","-"),fontsize=12)
            for idx,img in enumerate(images):
                x=12+idx*250
                blob=cv2.imencode(".png",img[:,:,::-1])[1].tobytes()
                page.insert_image(fitz.Rect(x,42,x+241,hpt-12),stream=blob)
        pdf.save(out/"comparison.pdf")
    write(out/"metrics.json",dict(source_sha256=measured["source_sha256"],canvas=list(size),anchors=records,
                                 mean_abs_rgb=round(float(difference.mean()),3),
                                 previous_mean_abs_rgb=round(float(old_delta.mean()),3),
                                 pixels_mean_error_over_24=round(float(np.mean(difference.mean(2)>24)),4)))


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root",type=Path)
    parser.add_argument("key",choices=("dust","sam","ldm","detr","albef"))
    parser.add_argument("--target",default=None,help="Save to a different fresh folder for revision.")
    parser.add_argument("--palette",type=int,default=44)
    args=parser.parse_args()
    root=args.root.resolve()
    run=root/args.key
    source=run/"round-02/candidate.png"
    spec=read(ROOT/"measurements.json")[args.key]
    claimed=read(source.with_name("candidate.json"))["image_sha256"]
    selected=read(run/"selection.json")["candidate_sha256"]
    if len({digest(source),claimed,selected,spec["expected_sha256"]})!=1:
        raise ValueError("Locked source hash mismatch")
    out=root/"faithful"/(args.target or args.key)
    out.mkdir()
    measured=plan(source,spec,read(root/"faithful"/f"{args.key}-ocr.json"),out,args.palette)
    draw(measured,out,source)
    rasterize(out/"figure.pdf",out/"figure.png",measured["canvas"])
    compare(out,source,run/"native/figure.png",measured)


if __name__=="__main__":
    main()
