"""Native Visio output and reopen checks. Requires desktop Visio and pywin32."""
from contextlib import contextmanager
import json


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


def draw(plan, out):
    width, height = plan["canvas"]
    with session() as app:
        doc = app.Documents.Add("")
        try:
            page = doc.Pages.Item(1)
            page.Name = "Figure"
            page.PageSheet.CellsU("PageWidth").ResultIU = width / 100
            page.PageSheet.CellsU("PageHeight").ResultIU = height / 100
            nodes = {}
            font = doc.Fonts.Item("Arial").ID
            for box in plan["boxes"]:
                x0, y0, x1, y1 = box["box"]
                shape = page.DrawRectangle(x0 / 100, (height - y1) / 100, x1 / 100, (height - y0) / 100)
                shape.NameU = box["id"]
                shape.Text = box["text"]
                shape.CellsU("FillForegnd").FormulaU = rgb(box["fill"])
                shape.CellsU("LineColor").FormulaU = rgb(box["stroke"])
                shape.CellsU("LinePattern").ResultIU = int(box["stroke"] != box["fill"])
                shape.CellsU("Char.Color").FormulaU = "RGB(20,42,57)"
                shape.CellsU("Char.Font").ResultIU = font
                shape.CellsU("Char.Size").FormulaU = f'{box.get("size", 18) * .72} pt'
                shape.CellsU("Para.HorzAlign").ResultIU = 1
                shape.CellsU("Char.Style").ResultIU = int(box.get("bold", False))
                nodes[box["id"]] = shape
            for index, edge in enumerate(plan["edges"]):
                points = [(x / 100, (height-y) / 100) for x,y in edge["points"]]
                if len(points) == 2:
                    shape = page.DrawLine(*points[0], *points[1])
                    for cell, name, point in zip(("BeginX", "EndX"), (edge["from"],edge["to"]), (points[0],points[-1])):
                        node = nodes[name]
                        x, y = point
                        w, h = (node.CellsU(n).ResultIU for n in ("Width", "Height"))
                        cx, cy = (node.CellsU(n).ResultIU for n in ("PinX", "PinY"))
                        shape.CellsU(cell).GlueToPos(node, (x-cx)/w+.5, (y-cy)/h+.5)
                else:
                    coords = [value for point in points for value in point]
                    shape = page.DrawPolyline(coords, 8)
                shape.NameU = f"Edge{index + 1}"
                shape.CellsU("LineColor").FormulaU = rgb(edge["color"])
                shape.CellsU("LineWeight").FormulaU = "1.45 pt"
                shape.CellsU("LinePattern").ResultIU = 2 if edge.get("dashed") else 1
                shape.CellsU("EndArrow").ResultIU = 4
            doc.SaveAs(str(out / "figure.vsdx"))
        finally:
            doc.Saved = True
            doc.Close()


def reopen(source, out, probe=None):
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
