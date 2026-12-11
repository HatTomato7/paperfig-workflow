# Paperfig Workflow

Rebuild a measured figure in native Visio, review an original framework draft against locked facts, or turn a frozen CSV into a reproducible results plot.

| Reference style | Draft with review marks | Editable or code output |
| --- | --- | --- |
| [![Original style plate](examples/style-reference.png)](examples/style-reference.png) | [![Hand-authored draft with seeded errors](gallery/annotated-draft.png)](gallery/annotated-draft.png) | [![Native Visio framework](gallery/framework-final/figure.png)](gallery/framework-final/figure.vsdx) |
| Repository-authored style plate. Borrow the three zones and dashed evidence route. | Repository-authored PNG. Markers identify a fabricated model and an invalid holdout route. | [VSDX](gallery/framework-final/figure.vsdx), [SVG](gallery/framework-final/figure.svg), [PDF](gallery/framework-final/figure.pdf), [Matplotlib result](gallery/band/results.pdf) |

## Run

Verified on Python 3.14 with Visio desktop 16.0 on Windows. Results use Matplotlib and run without Visio. Install the pinned dependencies in a virtual environment.

```powershell
python -m pip install -r requirements.txt
python paperfig.py --help
```

Use a new output folder for every attempt. Visio outputs include an edit-check copy. Output copies can carry your Visio user metadata, so inspect document properties before external sharing.

### A. Reconstruct from measured elements

The public reconstruction uses the original repository-authored target bitmap. Its explicit plan records canvas, box boundaries, exact labels, formula text, fills, strokes, and arrow endpoints. Compare matching pixel regions after the build.

```powershell
python paperfig.py refine style-example --standalone --plan examples/framework.json --reference examples/reference.png --crop 260 170 1155 450 --probe Formula --out out/refine-example
```

[Whole image](gallery/refine-example/comparison.png) · [Local detail](gallery/refine-example/detail.png) · [Formula text edit and movement](gallery/refine-example/visio-check.json)

If you have the older Figure Gallery library with its original scripts, cached OCR and trusted per-image Python specs, the adapter copies only the tools and requested input into a disposable library layout. It invokes the original `draft ID`, `build ID` and `zoom ID X0 Y0 X1 Y1` commands. Review the measurements or write the per-figure spec between draft and build when preparing a new figure. Library mode starts from the existing specification. A fresh run with `--accept "review note"` invokes the original `done`; use that after reviewing the comparison. Build puts the source raster on page two. PDF/SVG export targets page one.

```powershell
python paperfig.py refine FIGURE_ID --library "PATH_TO_LEGACY_LIBRARY" --out out/private-refine
```

The old tools may need OpenCV and NumPy as well as their own OCR dependencies for uncached drafts. Run with the legacy environment’s Python. Only pass trusted tools and Python specs. A private framework reconstruction with existing measured specifications ran through the old scripts and desktop Visio. The older geometry had zero glued endpoints. Public assets come from this project’s own synthetic case.

### B. Draft, review and redraw an original framework

[Fact card](examples/facts.json) · [Measured composition](examples/framework.json) · [Prompt templates](PROMPTS.md) · [Draft source and hash](examples/draft-source.json) · [Review](REVIEW.md)

```powershell
python paperfig.py framework --plan examples/framework.json --facts examples/facts.json --draft examples/draft.png --provenance examples/draft-source.json --probe Match --out out/framework
```

The entry verifies draft hash, exact labels, directed graph and border endpoints before building. The draft was hand-authored as an error fixture. Live Nano Banana generation remains unverified. Google’s official naming distinguishes Gemini 3 Pro Image (Nano Banana Pro) from Gemini 3.1 Flash Image (Nano Banana 2). Preserve the exact model identifier displayed by an authorized generation endpoint when importing a real draft. [Google model pricing and names](https://ai.google.dev/gemini-api/docs/pricing)

Optional legacy handoff, exercised with the same corrected element plan and draft:

```powershell
python paperfig.py refine salinity --tools "PATH_TO_LEGACY_LIBRARY/_tools" --plan examples/framework.json --reference examples/draft.png --crop 260 170 1155 450 --out out/legacy-framework
```

The legacy handoff emits a Python `Fig` specification. The standalone renderer uses native Visio shapes and fixed-position glue for straight edges. Routed polylines preserve their bend geometry; moving a neighboring box requires adjusting them manually. The sample's Match movement changed Edge4 and Edge6. Edge5, the dashed bypass, retained its coordinates.

### C. Render a frozen results table

```powershell
python paperfig.py results --csv examples/salinity.csv --style examples/style-v1.json --out out/band
python paperfig.py results --csv examples/salinity.csv --style examples/style-whiskers-v1.json --out out/whiskers
```

[Band preview](gallery/band/results.png) · [PDF](gallery/band/results.pdf) · [SVG](gallery/band/results.svg) · [Whisker preview](gallery/whiskers/results.png) · [Input audit](gallery/band/audit.json)

Five time points per subset, with author-supplied synthetic limits. The left panel draws the supplied estimates and limits. The right panel shows upper minus lower. Both use linear axes. Segments connect supplied observations for readability. The style files select band versus whisker and group encoding.

## Method and sources

PaperBanana motivates the separation of reference selection, planning, styling, visualization and critique. Its repository identifies Apache-2.0. FigMirror motivates separate data and style inputs, far and near reviews and code delivery. GitHub exposes no license for FigMirror. The project’s implementation and example assets are original. [PaperBanana pipeline](https://github.com/dwzhu-pku/PaperBanana/blob/b6291c999bd2318c02fd8ce63ed24b0ea36fa811/README.md), [FigMirror method](https://github.com/VILA-Lab/FigMirror/blob/11631cc31a3ff9f39e0db661c8e08eb480489803/docs/method.md)
