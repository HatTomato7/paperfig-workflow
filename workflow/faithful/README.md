# Source-pixel Visio facsimiles

This route traces an existing raster. It uses the same Visio COM session and export tools as the standalone refinement route. Each source is the selected second-round PNG under `large-frameworks/KEY/round-02`. Its digest must match the archived receipt, selection and measured manifest. The older science-corrected drawings remain separate.

Run from the repository on Windows with desktop Visio and the dependencies in `requirements.txt`. The tracing route additionally uses `opencv-python==4.13.0.92` and `scipy==1.17.1`. The OCR helper uses the Windows English OCR component. Edge prints the Visio-generated SVG to PDF when the Visio fixed-format export flattens the page.

```powershell
python -m pip install -r requirements.txt opencv-python==4.13.0.92 scipy==1.17.1
New-Item -ItemType Directory -Force large-frameworks/faithful
powershell -NoProfile -File workflow/faithful/ocr.ps1 -Root large-frameworks
python -m workflow.faithful.build large-frameworks dust --target dust-reproduction
```

Repeat for `sam`, `ldm`, `detr`, and `albef` with fresh targets. The audit and omnibus comparator read the canonical five case folders under `large-frameworks/faithful`.

```powershell
python -m workflow.faithful.review large-frameworks
```

## Measurements

`measurements.json` holds user-visible crop and plate positions on copies normalized to 955 pixels wide. The tracer converts them back to native source pixels. The per-run `trace.json` records source size, digest, original-pixel geometry, measured glyph bounds and selected font/weight, native fill stops, contours and permitted image crops. Reusing on a new figure requires new OCR and measured regions rather than a layout preset.

Independent palette contours record approximate fills and linework. Selected main containers have original-position Visio rectangles and sampled native color gradients. The tracer measures text independently for each line and fits editable font runs. Matrix cells and a subset of feature bars have individual editable geometry. Native linework traces the source stroke and arrowhead silhouettes, preserving direction and bends as editable points. They remain fixed when a module moves. Photographic, cloud and mask content is imported as named individual crops. The second page embeds the complete source.

The proof PNG is generated from the exported first page at the exact source width and height. The matching report records local 2D translation estimates in a ±16 source-pixel search and normalized cross-correlation. The older redesign is resized to the same canvas only for comparison. This statistic measures local registration, and the overlay, absolute-error heatmap and enlarged detail pages show residual font, contour, color and crop differences. File and edit checks complement visual review.
