"""Native Visio output and reopen checks. Requires desktop Visio and pywin32."""
from contextlib import contextmanager
import json
from math import hypot


@contextmanager
def session():
    from win32com.client import DispatchEx

    app = DispatchEx("Visio.InvisibleApp")
    try:
        app.AlertResponse = 7
        yield app
    finally:
        app.Quit()


def export(doc, out):
    page = doc.Pages.Item(1)
    page.Export(str(out / "figure.svg"))
    # Export the editable first page only, at source page dimensions.
    doc.ExportAsFixedFormat(1, str(out / "figure.pdf"), 1, 2, 1, 1, False, False, False, False, False)


def rgb(value):
    return "RGB({},{},{})".format(*bytes.fromhex(value.lstrip("#")))


def draw(plan, out, reference=None, asset_root=None):
    width, height = plan["canvas"]
    with session() as app:
        doc = app.Documents.Add("")
        try:
            page = doc.Pages.Item(1)
            page.Name = "Figure"
            page.PageSheet.CellsU("PageWidth").ResultIU = width / 100
            page.PageSheet.CellsU("PageHeight").ResultIU = height / 100
            nodes = {}
            font = doc.Fonts.Item(plan.get("font", "Arial")).ID
            layers = {name: page.Layers.Add(name) for name in ("Modules", "Routes", "Illustrations")} if reference else {}

            def rectangle(bounds, ellipse=False):
                x0, y0, x1, y1 = bounds
                method = page.DrawOval if ellipse else page.DrawRectangle
                return method(x0 / 100, (height - y1) / 100, x1 / 100, (height - y0) / 100)

            def paint(shape, item):
                fill, stroke = item.get("fill"), item.get("stroke")
                shape.CellsU("FillPattern").ResultIU = int(bool(fill))
                shape.CellsU("LinePattern").ResultIU = int(bool(stroke) and stroke != fill)
                if fill:
                    shape.CellsU("FillForegnd").FormulaU = rgb(fill)
                if stroke:
                    shape.CellsU("LineColor").FormulaU = rgb(stroke)
                    if "weight" in item:
                        shape.CellsU("LineWeight").FormulaU = f'{item["weight"]} pt'
                if item.get("rounding"):
                    shape.CellsU("Rounding").ResultIU = item["rounding"] / 100

            def figure_text(shape, item):
                shape.Text = item.get("text", "")
                shape.CellsU("Char.Color").FormulaU = rgb(item.get("ink", "#142a39"))
                shape.CellsU("Char.Font").ResultIU = font
                shape.CellsU("Char.Size").FormulaU = f'{item.get("size", 18) * .72} pt'
                shape.CellsU("Para.HorzAlign").ResultIU = item.get("align", 1)
                shape.CellsU("Char.Style").ResultIU = int(item.get("bold", False))
                if "bottom_margin" in item:
                    shape.CellsU("VerticalAlign").ResultIU = 2
                    shape.CellsU("BottomMargin").ResultIU = item["bottom_margin"] / 100

            def artwork(item):
                if "file" in item:
                    x0, y0, x1, y1 = item["box"]
                    asset = (asset_root / item["file"]).resolve()
                    if not asset.is_relative_to(asset_root.resolve()):
                        raise ValueError("Image must be inside the run")
                    shape = page.Import(str(asset))
                    for cell, value in (("Width", (x1-x0)/100), ("Height", (y1-y0)/100),
                                        ("PinX", (x0+x1)/200), ("PinY", (2*height-y0-y1)/200)):
                        shape.CellsU(cell).ResultIU = value
                elif "points" in item:
                    points = [(x / 100, (height-y) / 100) for x, y in item["points"]]
                    if len(points) == 2:
                        shape = page.DrawLine(*points[0], *points[1])
                    else:
                        shape = page.DrawPolyline([v for pt in points for v in pt], 0 if item.get("fill") else 8)
                    paint(shape, item)
                else:
                    shape = rectangle(item["box"], item.get("ellipse"))
                    paint(shape, item)
                    if item.get("text"):
                        figure_text(shape, item)
                shape.NameU = item["id"]
                if layers:
                    layers["Illustrations"].Add(shape, 0)

            for item in plan.get("underlays", []):
                artwork(item)
            for box in plan["boxes"]:
                shape = rectangle(box["box"])
                shape.NameU = box["id"]
                paint(shape, box)
                figure_text(shape, box)
                if layers:
                    layers["Modules"].Add(shape, 0)
                nodes[box["id"]] = shape
            for index, edge in enumerate(plan["edges"]):
                points = [(x / 100, (height-y) / 100) for x,y in edge["points"]]
                if len(points) == 2:
                    shape = page.DrawLine(*points[0], *points[1])
                else:
                    coords = [value for point in points for value in point]
                    shape = page.DrawPolyline(coords, 8)
                if len(points) == 2 or edge.get("glue"):
                    for cell, name, point in zip(("BeginX", "EndX"), (edge["from"],edge["to"]), (points[0],points[-1])):
                        node = nodes[name]
                        x, y = point
                        w, h = (node.CellsU(n).ResultIU for n in ("Width", "Height"))
                        cx, cy = (node.CellsU(n).ResultIU for n in ("PinX", "PinY"))
                        shape.CellsU(cell).GlueToPos(node, (x-cx)/w+.5, (y-cy)/h+.5)
                shape.NameU = f"Edge{index + 1}"
                shape.CellsU("LineColor").FormulaU = rgb(edge["color"])
                shape.CellsU("LineWeight").FormulaU = f'{edge.get("weight", 1.45)} pt'
                shape.CellsU("LinePattern").ResultIU = 2 if edge.get("dashed") else 1
                fixed_tip = edge.get("vector_tip") and len(points) > 2
                shape.CellsU("EndArrow").ResultIU = 0 if fixed_tip else 4
                if layers:
                    layers["Routes"].Add(shape, 0)
                if fixed_tip:
                    x0, y0 = points[-2]
                    x, y = points[-1]
                    length = hypot(x-x0, y-y0)
                    dx, dy = (x-x0)/length, (y-y0)/length
                    base_x, base_y = x-dx*.115, y-dy*.115
                    tip = page.DrawPolyline([x,y,base_x-dy*.052,base_y+dx*.052,
                                             base_x+dy*.052,base_y-dx*.052,x,y], 0)
                    tip.NameU = f"Tip{index + 1}"
                    paint(tip, {"fill": edge["color"]})
                    if layers:
                        layers["Routes"].Add(tip, 0)
            for item in plan.get("illustrations", []):
                artwork(item)
            if reference:
                source = doc.Pages.Add()
                source.Name = "Selected reference"
                width_in, height_in = width / 100, height / 100
                source.PageSheet.CellsU("PageWidth").ResultIU = width_in
                source.PageSheet.CellsU("PageHeight").ResultIU = height_in
                raster = source.Import(str(reference))
                original_width = raster.CellsU("Width").ResultIU
                original_height = raster.CellsU("Height").ResultIU
                scale = min(width_in / original_width, height_in / original_height)
                for cell, value in (("Width", original_width * scale), ("Height", original_height * scale),
                                    ("PinX", width_in / 2), ("PinY", height_in / 2)):
                    raster.CellsU(cell).ResultIU = value
            doc.SaveAs(str(out / "figure.vsdx"))
        finally:
            doc.Saved = True
            doc.Close()


def reopen(source, out, probe=None, inspect_native=False):
    """Exercise live text and SaveAs persistence on a separate copy."""
    with session() as app:
        doc = app.Documents.Open(str(source))
        try:
            export(doc, out)
            page = doc.Pages.Item(1)
            evidence = {"visio_version": app.Version, "pages": doc.Pages.Count,
                        "top_level_shapes": page.Shapes.Count, "glue_records": page.Connects.Count}
            def shapes(collection):
                for item in collection:
                    yield item
                    yield from shapes(item.Shapes)

            if inspect_native:
                connections = {}
                ports = {}
                for link in page.Connects:
                    connections.setdefault(link.FromSheet.NameU, []).append(link.ToSheet.NameU)
                    ports.setdefault(link.FromSheet.NameU, {})[str(link.FromPart)] = link.ToSheet.NameU
                evidence.update(
                    layers=[layer.Name for layer in page.Layers],
                    native_shape_count=sum(shape.Type != 4 for shape in shapes(page.Shapes)),
                    foreign_shapes=sum(shape.Type == 4 for shape in shapes(page.Shapes)),
                    reference_foreign_shapes=sum(shape.Type == 4 for shape in doc.Pages.Item(2).Shapes),
                    edge_glue={shape.NameU: connections.get(shape.NameU, [])
                               for shape in page.Shapes if shape.NameU.startswith("Edge")},
                    edge_ports=ports,
                )
            node = page.Shapes.ItemU(probe) if probe else next(s for s in shapes(page.Shapes) if s.Text.strip())
            identity = node.ID
            original = node.Text
            node.Text = original + " [edit check]"
            old_x = node.CellsU("PinX").ResultIU
            def endpoints():
                return {s.NameU: [s.CellsU(cell).ResultIU for cell in ("BeginX","BeginY","EndX","EndY")]
                        for s in shapes(page.Shapes) if s.OneD}
            before = endpoints()
            node.CellsU("PinX").ResultIU = old_x + .08
            after = endpoints()
            target = out / "edit-check.vsdx"
            doc.SaveAs(str(target))
            doc.Close()
            doc = app.Documents.Open(str(target))
            persisted = doc.Pages.Item(1).Shapes.ItemFromID(identity)
            evidence.update(text_persisted=persisted.Text.endswith(" [edit check]"),
                            movement_inches=round(persisted.CellsU("PinX").ResultIU-old_x,6),
                            moved_endpoints=[name for name in before if name in after and
                                             any(abs(a-b) > 1e-7 for a,b in zip(before[name], after[name]))],
                            one_dimensional_shapes=len(before))
            if not evidence["text_persisted"] or evidence["movement_inches"] != .08:
                raise RuntimeError(evidence)
            (out / "visio-check.json").write_text(json.dumps(evidence, indent=2) + "\n", encoding="utf-8")
        finally:
            doc.Saved = True
            doc.Close()
