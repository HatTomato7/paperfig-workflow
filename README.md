# Paperfig Workflow

## 从一句想法到一张能改的 Visio 论文图

**文字提示究竟在哪一步影响去噪？** 为了把这个问题画清楚，我们用潜空间扩散模型做了一次完整演示。先选参考、画草稿、查错，再按原图的位置重建 Visio 对象。

| AI 修订稿 | Visio 底图 · 第一页 |
| --- | --- |
| ![带灯塔示意的生成稿](gallery/idea-to-visio/revised.png) | ![保留框架，留出实验图位置](gallery/idea-to-visio/base.png) |

[打开可编辑底图 .vsdx](gallery/idea-to-visio/base.vsdx) · [看修改后的副本 .vsdx](gallery/idea-to-visio/edited.vsdx) · [直接预览 PDF](gallery/idea-to-visio/edited.pdf)

用桌面版 Visio 打开底图。第一页有 **23 个组、两个填图位置、零位图**，第二页保留 AI 稿。试着选中蓝色 U-Net 向右移动，再进入组内修改文字。只想改这张图，无需先装 Python。

### 1　把想法写成能检查的关系

[三句方法说明](gallery/idea-to-visio/method.md)定下三件事。训练时，加噪后的潜变量进入 U-Net。采样时，从高斯噪声出发，循环更新潜变量，最后只解码一次。文本通过交叉注意力影响去噪，图像特征提供 Q，文本特征提供 K 和 V。

### 2　选一张能解释关系的参考图

打开 [Rombach 等人的原论文图 3](https://arxiv.org/html/2112.10752v2/final_figure.svg)，看中间的去噪网络和交叉注意力。我们沿用局部展开的思路，重新安排读图顺序。另参考 [PaperBanana 的案例](https://arxiv.org/html/2601.23265v1)处理分区与示例图。参考文献决定要核对的科学关系，灯塔只是示意。

### 3　把版式和样式交给生图工具

> 上方用窄条画训练，下方用大区域画采样。蓝色 U-Net 居中，左侧橙色文本输入，右上角展开交叉注意力。训练用虚线，采样用实线。最右边放一张灯塔示意图。

[完整英文提示词与逐条连线约束](gallery/idea-to-visio/prompt.txt) · 这次用的是 Codex 内置 ImageGen，具体型号未披露。

### 4　跟着一根箭头查错

![初稿，注意右上角的虚线](gallery/idea-to-visio/draft.png)

沿着训练行最后一块紫色矩阵往下看。初稿把加噪结果引向注意力放大框，容易让人误读成条件输入。我们要求单独画一条到 U-Net 的虚线，再核对采样回路和解码次数。

[查看修订指令末段](gallery/idea-to-visio/revision.txt) · [放大修订稿](gallery/idea-to-visio/revised.png)

### 5　按原位重建，再做一次真实修改

我们手工量取位置，按组重建模块、矩阵、标签和路径。把两张示意图的位置留给自己的数据。换新架构时，仍要重新量取几何、设置端点并审图。放大框中的乘号只作示意。

![修改后 U-Net 上行改为 Denoising](gallery/idea-to-visio/edited.png)

在副本里把 **Time-conditioned** 改成 **Denoising**，把 U-Net 向右移动 0.08 英寸（约 2 毫米），保存后重开验证。四条连接跟着移动。共 21 条路径，18 条两端胶合，两条放大引线和一条注意力输出线需要单独检查。[Visio 编辑记录](gallery/idea-to-visio/check.json)

### 6　套用到自己的方法

先写清输入、输出、循环和必须放大的模块，再交给 [Skill](SKILL.md) 做参考选择、构图、定样式、生图和审图。最后按 [框架重建说明](workflow/frame_only/README.md) 制作可编辑底图。下面的命令演示独立样例。五图批量重建还依赖本地测量文件，下载上面的成品不需要这些文件。

---

## Other examples and CLI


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

### New diagram from a method and caption

Load [SKILL.md](SKILL.md) in a Codex session rooted at this repository and provide the method text and target caption. The [six-stage route](workflow/DIAGRAM.md) ranks reference triplets, locks a directed graph, renders and critiques real candidates, and rebuilds a native Visio file. Each checkpoint is visible on disk. Open a review note in Obsidian to compare the candidates and the native export.

The CLI uses the existing Python environment and Pillow. Native output also needs desktop Visio on Windows, pywin32, and PyMuPDF for preview and print comparison. If Visio flattens its PDF export, a local Microsoft Edge installation prints the Visio SVG to a vector PDF. The default image entry is the Codex host's built-in ImageGen when an authenticated Nano Banana Pro surface with a visible model label is unavailable or unverified. The CLI neither signs in nor calls a paid API. Provide material you authorize the selected host to process. Inspect licenses in [the reference catalog](workflow/references/catalog.json) before sharing references or generated outputs. The shell validates stage inputs and builds Visio, while the host interprets the manuscript and inspects the pixels.

Local acceptance starts from [the image denoising method](workflow/demo/denoise-method.md) and [caption](workflow/demo/denoise-caption.md). Run `python workflow/demo/recompute.py out/denoise-data` for the original tile, noisy and restored images, and one audited neighborhood. In the acceptance run, `out/paperbanana-denoise/Review.md` links both real ImageGen candidates, critiques, and downloads. A second input, [color segmentation](workflow/demo/segment-method.md), exercises different retrieval and planner outputs. These local runs are under ignored `out/`.

The large-framework renderer reuses the six checkpoints and adds layered native artwork, independently embedded image tiles, fixed bent paths with explicitly oriented arrowheads, and a three-way print comparison. It produced five local review cases under `large-frameworks/REVIEW.md`. The archived material is excluded from Git for local review. The original paper figures are available through their source URLs and accompany the local comparisons.

The [source-pixel facsimile route](workflow/faithful/README.md) reconstructs locked rasters at their original locations. It exports same-pixel overlays, difference heatmaps, enlarged details and editable Visio files. The local five-figure review is under `large-frameworks/faithful/REVIEW.md`.

The [frame-only mode](workflow/frame_only/README.md) manually reconstructs five locked diagrams with grouped native modules, named transparent slots and glued one-dimensional routes. The local review and ZIPs are under `large-frameworks/frame-only/`.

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
