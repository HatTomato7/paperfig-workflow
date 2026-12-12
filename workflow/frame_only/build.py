"""Render manually measured source layouts as all-native Visio frames."""
import argparse
from io import BytesIO
from pathlib import Path

import fitz
from PIL import Image, ImageDraw, ImageStat

from diagram import export_vector_pdf
from paperfig import digest, rasterize, read, write
from visio import rgb, session
from workflow.faithful.build import page_size, picture
from workflow.frame_only import layouts, more


ORIGINAL = Path(__file__).parent.parent/"faithful"/"measurements.json"
CASES = dict(dust=layouts.dust, sam=layouts.sam, ldm=more.ldm, detr=more.detr, albef=more.albef)


def color(shape, cell, swatch):
    shape.CellsU(cell).FormulaU=rgb(swatch)


def gradient(shape, colors):
    colors=colors if isinstance(colors,list) else list(colors)
    if not shape.SectionExists(249,0):
        shape.AddSection(249)
    for i,stop in enumerate(colors):
        row=shape.AddRow(249,-2,0)
        color_cell=shape.CellsSRC(249,row,0)
        color_cell.FormulaU=rgb(stop)
        shape.CellsSRC(249,row,2).ResultIU=i/(len(colors)-1)
    shape.CellsU("FillGradientEnabled").FormulaU="TRUE"
    shape.CellsU("FillGradientDir").ResultIU=0
    shape.CellsU("FillGradientAngle").FormulaU="0 deg" if len(colors)>2 else "90 deg"


def named(shape,name):
    shape.NameU=name
    return shape


def line_to_rows(shape):
    """Retain the native 1D path while removing the exporter-only duplicate tip."""
    last_x,last_y=[shape.CellsSRC(10,2,col).FormulaU for col in (0,1)]
    control=shape.CellsSRC(10,2,2).FormulaU
    values=[value.strip() for value in control[control.index("(")+1:control.rindex(")")].split(",")]
    if values[:2]!=["0","0"] or len(values)%2:
        raise ValueError(f"Unexpected native polyline: {control}")
    shape.DeleteRow(10,2)
    segments=[(f"Width*{x}",f"Height*{y}") for x,y in zip(values[2::2],values[3::2])]
    for x,y in segments+[(last_x,last_y)]:
        row=shape.AddRow(10,-2,139)
        shape.CellsSRC(10,row,0).FormulaU=x
        shape.CellsSRC(10,row,1).FormulaU=y


class Drawing:
    def __init__(self,app,source,layout,measured):
        self.doc=app.Documents.Add("")
        self.page=self.doc.Pages.Item(1)
        self.page.Name="Editable frame"
        self.w,self.h=Image.open(source).size
        self.scale=self.w/955/100
        self.height=self.h/100
        page_size(self.page,self.w,self.h)
        self.source=source
        self.layout=layout
        self.measured=measured
        self.items={item["name"]:item for item in layout.art}
        self.shapes={}
        self.children={}
        self.groups={}
        self.lines={}
        self.omitted_ports=[]
        self.layers={name:self.page.Layers.Add(name) for name in ("Modules","Blank image slots","Connectors","Text")}

    def xy(self,point):
        x,y=point
        return x*self.scale,self.height-y*self.scale

    def rect(self,box,oval=False):
        x,y,r,b=box
        left,top=self.xy((x,y))
        right,bottom=self.xy((r,b))
        draw=self.page.DrawOval if oval else self.page.DrawRectangle
        return draw(left,bottom,right,top)

    def poly(self,points,closed=False):
        path=points+[points[0]] if closed else points
        vec=[value for point in path for value in self.xy(point)]
        return self.page.DrawPolyline(vec,0 if closed else 8)

    def paint(self,shape,item):
        fill,stroke=item["fill"],item["stroke"]
        shape.CellsU("FillPattern").ResultIU=int(bool(fill))
        shape.CellsU("LinePattern").ResultIU=2 if item["dash"] else int(bool(stroke))
        if fill:
            color(shape,"FillForegnd",fill)
        if stroke:
            color(shape,"LineColor",stroke)
            shape.CellsU("LineWeight").FormulaU=f'{item["width"]*self.scale*72} pt'
        if item["radius"]:
            shape.CellsU("Rounding").ResultIU=item["radius"]*self.scale
        stops=item["gradient"]
        if stops:
            gradient(shape,stops if isinstance(stops,list) else [fill,stops])

    def aperture(self,shape,item,holes):
        """Cut picture openings from the surrounding native plate."""
        original=shape.ID
        if item["radius"]:
            shape.CellsU("Rounding").ResultIU=item["radius"]*self.scale
        selection=self.page.CreateSelection(0,0,None)
        selection.Select(shape,2)
        for hole in holes:
            cutter=self.rect(hole["bounds"])
            if hole["radius"]:
                cutter.CellsU("Rounding").ResultIU=hole["radius"]*self.scale
            selection.Select(cutter,2)
        before={candidate.ID for candidate in self.page.Shapes}
        selection.Subtract()
        after=[candidate for candidate in self.page.Shapes if candidate.ID not in before]
        return after[0] if after else self.page.Shapes.ItemFromID(original)

    def art(self):
        openings={}
        for item in self.layout.art:
            if item["kind"]=="slot" and item["owner"] and not item["points"]:
                openings.setdefault(item["owner"],[]).append(item)
        for item in self.layout.art:
            shape=(self.poly(item["points"],item["kind"]!="path") if item["points"]
                   else self.rect(item["bounds"],item["kind"]=="oval"))
            name=item["name"]
            style=item
            if name in openings and item["fill"]:
                shape=self.aperture(shape,item,openings[name])
                style={**item,"radius":0}
            self.shapes[name]=named(shape,name)
            self.paint(shape,style)
            self.layers["Blank image slots" if item["kind"]=="slot" else "Modules"].Add(shape,0)
            if item["kind"]=="slot":
                shape.CellsU("Comment").FormulaU='"Image slot: '+name+'"'
            if item["owner"]:
                self.children.setdefault(item["owner"],[]).append(name)

    def text_layer(self):
        rows=[]
        for item in self.measured["labels"]:
            x,y,r,b=[value/(self.scale*100) for value in item["ink_box"]]
            rows.append(dict(text=item["text"],box=(x,y,r,b),ink=item["ink"],bold=item["font_style"]&1,
                             italic=item["font_style"]&2,font=item["font"],size=item["size"]/(self.scale*100)))
        rows.extend(self.layout.notes)
        for i,item in enumerate(rows,1):
            x,y,r,b=item["box"]
            cx,cy=(x+r)/2,(y+b)/2
            size=item.get("size",max(7,(b-y)*1.12))
            dx,dy,scale=self.layout.label_adjustments.get(item["text"],(0,0,1))
            cx,cy,size=cx+dx,cy+dy,size*scale
            # Measure the editable label's ink separately from the frame boundary.
            half=max((r-x)*.90, size*2.2)
            shape=self.rect((cx-half,cy-size*.73,cx+half,cy+size*.73))
            name=f"Label_{i:02}"
            self.shapes[name]=named(shape,name)
            shape.Text=item["text"]
            shape.CellsU("LinePattern").ResultIU=0
            shape.CellsU("FillPattern").ResultIU=0
            shape.CellsU("Char.Font").ResultIU=self.doc.Fonts.Item(item.get("font","Arial")).ID
            size_adjust=1 if "size" in item else .95
            shape.CellsU("Char.Size").FormulaU=f'{size*self.scale*72*size_adjust} pt'
            shape.CellsU("Char.Style").ResultIU=int(bool(item["bold"]))+2*int(bool(item["italic"]))
            shape.CellsU("Para.HorzAlign").ResultIU=1
            for margin in ("LeftMargin","RightMargin","TopMargin","BottomMargin"):
                shape.CellsU(margin).ResultIU=0
            color(shape,"Char.Color",item["ink"])
            self.layers["Text"].Add(shape,0)
            containing=[]
            for panel in self.items.values():
                if not panel.get("panel"):
                    continue
                l,t,r,b=panel["bounds"]
                if l<=cx<=r and t<=cy<=b:
                    containing.append(((r-l)*(b-t),panel["name"]))
            owner=item.get("owner") or (min(containing)[1] if containing else None)
            if owner:
                self.children.setdefault(owner,[]).append(name)

    def group(self):
        visited=set()
        def fold(name):
            if name in visited or not self.children.get(name):
                return self.shapes[name]
            visited.add(name)
            selection=self.page.CreateSelection(0,0,None)
            selection.Select(self.shapes[name],2)
            for key in self.children[name]:
                selection.Select(fold(key),2)
            self.groups[name]=named(selection.Group(),name+"_Group")
            return self.groups[name]
        for parent in self.children:
            fold(parent)

    def top(self,name):
        item=self.items[name]
        while item["owner"]:
            name=item["owner"]
            item=self.items[name]
        return self.groups.get(name,self.shapes[name])

    def glue(self,wire,name,point,port):
        if not name:
            return
        node=self.top(name)
        x,y=self.xy(point)
        px,py,w,h=[node.CellsU(n).ResultIU for n in ("PinX","PinY","Width","Height")]
        fx,fy=(x-px)/w+.5,(y-py)/h+.5
        if not (-.12<=fx<=1.12 and -.12<=fy<=1.12):
            self.omitted_ports.append([wire.NameU,port,name,"port falls outside measured destination"])
            return
        wire.CellsU(port).GlueToPos(node,fx,fy)

    def edges(self):
        for edge in self.layout.lines:
            points=edge["points"]
            wire=(self.page.DrawLine(*self.xy(points[0]),*self.xy(points[1]))
                  if len(points)==2 else self.poly(points))
            name=edge["name"]
            self.lines[name]=named(wire,name)
            if len(points)>2:
                line_to_rows(wire)
            self.glue(wire,edge["start"],points[0],"BeginX")
            self.glue(wire,edge["end"],points[-1],"EndX")
            wire.CellsU("FillPattern").ResultIU=0
            color(wire,"LineColor",edge["stroke"])
            wire.CellsU("LineWeight").FormulaU=f'{edge["width"]*self.scale*72} pt'
            wire.CellsU("LinePattern").ResultIU=2 if edge["dash"] else 1
            if edge["arrow"]:
                wire.CellsU("EndArrow").ResultIU=4
                wire.CellsU("EndArrowSize").ResultIU=2
            if edge["both"]:
                wire.CellsU("BeginArrow").ResultIU=4
            self.layers["Connectors"].Add(wire,0)
        for name,shape in self.shapes.items():
            if name.startswith(("TimePoint","ZoomReference","OffsetOrigin","OffsetSample","SparseValue")):
                shape.BringToFront()

    def save(self,out):
        self.art()
        self.text_layer()
        self.group()
        self.edges()
        source=self.doc.Pages.Add()
        source.Name="Locked source"
        page_size(source,self.w,self.h)
        picture(source,self.source,(0,0,self.w,self.h),self.h)
        self.doc.SaveAs(str(out/"figure.vsdx"))
        self.doc.Saved=True
        self.doc.Close()


def members(collection):
    for shape in collection:
        yield shape
        yield from members(shape.Shapes)


def coords(shape):
    return [shape.CellsU(n).ResultIU for n in ("BeginX","BeginY","EndX","EndY")]


def sample_matrix_colors(layout,source):
    """Use local samples only for hand-dimensioned native matrix cells."""
    with Image.open(source) as im:
        raster=im.convert("RGB")
        k=im.width/955
        for item in layout.art:
            name=item["name"]
            if not (name.startswith("ContrastMatrix_") or "LatentCell_" in name
                    or "TrainingNoiseCell_" in name or name.startswith(("TensorQCell_","TensorOutCell_"))):
                continue
            x,y,r,b=item["bounds"]
            patch=tuple(round(c*k) for c in ((2*x+r)/3,(2*y+b)/3,(x+2*r)/3,(y+2*b)/3))
            if patch[2]>patch[0] and patch[3]>patch[1]:
                shade=ImageStat.Stat(raster.crop(patch)).median
                item["fill"]="#"+"".join(f"{channel:02x}" for channel in shade)


def audit(app,folder,source,layout,omitted):
    doc=app.Documents.Open(str(folder/"figure.vsdx"))
    page=doc.Pages.Item(1)
    try:
        page.Export(str(folder/"figure.svg"))
        doc.ExportAsFixedFormat(1,str(folder/"figure.pdf"),1,2,1,1,False,False,False,False,False)
        shapes={shape.NameU:shape for shape in members(page.Shapes)}
        assert not any(shape.Type==4 for shape in shapes.values())
        second=sum(shape.Type==4 for shape in doc.Pages.Item(2).Shapes)
        assert second==1 and doc.Pages.Count==2
        wires={item["name"]:shapes[item["name"]] for item in layout.lines}
        assert all(wire.OneD for wire in wires.values())
        ports={}
        for link in page.Connects:
            ports.setdefault(link.FromSheet.NameU,{})[str(link.FromPart)]=link.ToSheet.NameU
        slots=[item for item in layout.art if item["kind"]=="slot"]
        assert all(shapes[item["name"]].CellsU("FillPattern").ResultIU==0 for item in slots)
        snap={name:coords(wire) for name,wire in wires.items()}
        with Image.open(source) as reference:
            factor=reference.width/955/100
            height=reference.height/100
        error=0
        for item in layout.lines:
            wanted=[v for x,y in (item["points"][0],item["points"][-1]) for v in (x*factor,height-y*factor)]
            error=max(error,max(abs(a-b) for a,b in zip(wanted,snap[item["name"]])))
        assert error<.005
        shape=shapes.get(layout.edited+"_Group") or shapes[layout.edited]
        original=shape.CellsU("PinX").ResultIU
        shape.CellsU("PinX").ResultIU=original+.12
        label_key=next(key for key in shapes if key.startswith("Label"))
        label=shapes[label_key]
        label.Text+=" [edit proof]"
        moved=[name for name,wire in wires.items() if any(abs(a-b)>.04 for a,b in zip(snap[name],coords(wire)))]
        assert moved,f"No glued route moved with {layout.edited}"
        # A real photograph is added only to the edit proof. The delivered page stays blank.
        slot=next(entry for entry in slots if not entry["points"])
        factor=Image.open(source).width/955
        box=[round(value*factor) for value in slot["bounds"]]
        with Image.open(source) as raster:
            tile=raster.crop(box)
            tile.save(folder/"inserted-proof-tile.png")
            picture(page,folder/"inserted-proof-tile.png",box,raster.height).NameU="TestReplacement"
        doc.SaveAs(str(folder/"edit-check.vsdx"))
        doc.Close()
        doc=app.Documents.Open(str(folder/"edit-check.vsdx"))
        edited={s.NameU:s for s in members(doc.Pages.Item(1).Shapes)}
        assert edited[label_key].Text.endswith(" [edit proof]")
        assert edited["TestReplacement"].Type==4
        new=edited.get(layout.edited+"_Group") or edited[layout.edited]
        assert abs(new.CellsU("PinX").ResultIU-original-.12)<.0001
        verified_motion=[n for n in moved if any(abs(a-b)>.04 for a,b in zip(snap[n],coords(edited[n])))]
        assert verified_motion==moved
        write(folder/"visio-check.json",dict(visio=app.Version,first_page_foreign=0,second_page_foreign=second,
                named_slots=[slot["name"] for slot in slots],group_count=sum(n.endswith("_Group") for n in shapes),
                routes=len(wires),double_glued=sum(len(v)==2 for v in ports.values()),
                ports=ports,edited_group=layout.edited,movement_inches=.12,follows_group=moved,
                maximum_endpoint_error_source_px=round(error*100,4),
                fill_test_slot=slot["name"],fill_reopened=True,text_reopened=True,
                fixed_or_one_sided=[item["name"] for item in layout.lines if len(ports.get(item["name"],{}))<2],
                omitted_ports=omitted))
    finally:
        doc.Saved=True
        doc.Close()


def add_image(page,im,rect):
    stream=BytesIO()
    im.save(stream,"PNG")
    page.insert_image(rect,stream=stream.getvalue())


def compare(folder,source,older,layout,regions):
    src=Image.open(source).convert("RGB")
    old=Image.open(older).convert("RGB").resize(src.size,Image.Resampling.LANCZOS)
    frame=Image.open(folder/"figure.png").convert("RGB")
    mask=Image.new("L",src.size)
    pen=ImageDraw.Draw(mask)
    scale=src.width/955
    for item in layout.art:
        if item["kind"]!="slot":
            continue
        if item["points"]:
            points=item["points"]
            cx=sum(x for x,y in points)/len(points)
            cy=sum(y for x,y in points)/len(points)
            pen.polygon([(round((cx+(x-cx)*.967)*scale),round((cy+(y-cy)*.955)*scale)) for x,y in points],fill=255)
        else:
            left,top,right,bottom=item["bounds"]
            pen.rounded_rectangle([round(v*scale) for v in (left+2,top+2,right-2,bottom-2)],
                                  radius=max(0,round((item["radius"]-2)*scale)),fill=255)
    for item in layout.art:
        name=item["name"]
        box=[round(v*scale) for v in item["bounds"]]
        if name.startswith("Prediction_"):
            pen.rectangle(box,outline=0,width=round(5*scale))
        if name.startswith(("TimeTab","LevelTriangle","FeatureReference","OffsetOrigin","OffsetSample","SparseValue")):
            if item["points"]:
                pen.polygon([(round(x*scale),round(y*scale)) for x,y in item["points"]],fill=0)
            else:
                pen.rectangle(box,fill=0)
    for item in layout.lines:
        if item["name"].startswith(("OffsetVector","GridX","GridY")):
            pen.line([(round(x*scale),round(y*scale)) for x,y in item["points"]],fill=0,
                     width=round(2*scale))
    blank=Image.new("RGB",src.size,"#f8fbfd")
    source_clean=Image.composite(blank,src,mask)
    previous_clean=Image.composite(blank,old,mask)
    frame_clean=Image.composite(blank,frame,mask)
    for name,im in (("source-masked",source_clean),("last-masked",previous_clean),("frame-masked",frame_clean),
                    ("overlay",Image.blend(source_clean,frame_clean,.5))):
        im.save(folder/f"{name}.png")
    pair=Image.new("RGB",(src.width*2+16,src.height),"#e5edf3")
    pair.paste(source_clean,(0,0))
    pair.paste(frame,(src.width+16,0))
    pair.save(folder/"comparison.png")
    with fitz.open() as doc:
        for name,im in (("Locked source, complex image interiors masked",source_clean),
                        ("Native frame, actual Visio export",frame),
                        ("Previous Visio facsimile, same mask",previous_clean),
                        ("Source and new frame, 50 percent overlay",Image.blend(source_clean,frame_clean,.5))):
            page=doc.new_page(width=930,height=930*src.height/src.width+50)
            page.insert_text((22,23),name,fontsize=12)
            add_image(page,im,fitz.Rect(16,35,914,page.rect.height-12))
        for i,window in enumerate(regions,1):
            page=doc.new_page(width=930,height=465)
            page.insert_text((22,22),f"Detail {i}: source / earlier facsimile / native frame",fontsize=12)
            for j,im in enumerate((source_clean,previous_clean,frame)):
                add_image(page,im.crop(window),fitz.Rect(15+j*306,40,309+j*306,446))
        doc.save(folder/"comparison.pdf")


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("root",type=Path)
    p.add_argument("key",choices=CASES)
    p.add_argument("--target",help="Name for a separate iteration")
    args=p.parse_args()
    root=args.root.resolve()
    key=args.key
    source=root/key/"round-02"/"candidate.png"
    old=root/"faithful"/key
    manifest=read(ORIGINAL)[key]
    assert (digest(source)==manifest["expected_sha256"]==read(source.with_name("candidate.json"))["image_sha256"]
            ==read(root/key/"selection.json")["candidate_sha256"])
    measured=read(old/"trace.json")
    assert measured["source_sha256"]==digest(source)
    out=root/"frame-only"/(args.target or key)
    out.mkdir()
    layout=CASES[key]()
    sample_matrix_colors(layout,source)
    write(out/"layout.json",dict(source_sha256=digest(source),canvas=measured["canvas"],
                               normalized_width=955,**layout.__dict__))
    with session() as app:
        drawing=Drawing(app,source,layout,measured)
        drawing.save(out)
        audit(app,out,source,layout,drawing.omitted_ports)
    export_vector_pdf(out,measured["canvas"])
    rasterize(out/"figure.pdf",out/"figure.png",measured["canvas"])
    compare(out,source,old/"figure.png",layout,measured["crops"])


if __name__=="__main__":
    main()
