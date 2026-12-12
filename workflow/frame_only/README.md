# Native frame-only reconstruction

This mode uses manually measured primitives and named routes for the same five locked second-round AI diagrams. Edit `layouts.py` and `more.py` to adjust individual objects. Each case uses its own 955-pixel-wide measurement view, scaled back to its source canvas. Editable text reuses the individually measured font runs from the faithful pass. The frame-only code has no bitmap quantization or contour tracing stage.

Run on Windows with desktop Visio, in the existing repository and Python environment. The locked candidates and the prior `faithful/KEY/trace.json` runs are local inputs. If Visio flattens its direct PDF export, the existing local Edge fallback prints the Visio SVG.

```powershell
python -m workflow.frame_only.build large-frameworks dust --target dust-reproduction
```

Repeat for `sam`, `ldm`, `detr`, and `albef`. Targets are fresh folders under `large-frameworks/frame-only/`. For the canonical review, keep the five finished cases under their bare keys.

```powershell
python -m workflow.frame_only.review large-frameworks
```

The first page contains native shapes, text, groups and 1D Visio routes. The full input appears on the second page. A slot is a named native shape in the “Blank image slots” layer with transparent fill. Surrounding colored cards have actual cutouts made with [Visio Selection.Subtract](https://learn.microsoft.com/en-us/office/vba/api/visio.selection.subtract). Select inside the containing group to replace content without disturbing the frame. For a slanted picture, clip the inserted visual to the outline recorded in its slot. The delivered page stays empty. Each separate edit-check copy contains one filled slot, a changed label and a moved group. The saved evidence lists which routes followed it, the actual glue endpoints and the unglued endpoints.

Evidence includes a same-size source mask limited to the complex-image interior, the earlier facsimile under the same mask, a source overlay and measured region enlargements. Intentional discontinuities and paper-to-candidate inconsistencies are discussed in the local review.
