# Build a method diagram from a method and caption

Start in the repository and ask the host to use `SKILL.md`. Supply the method text and exact target caption, optionally a style reference and its allowed use. A typical request is “Use Paperfig Workflow on method.md and caption.md. Generate and review two candidates, then produce editable Visio and a review note.” The host performs the visual and language steps below. The CLI snapshots and validates the handoffs. Use `python diagram.py RUN status` to resume from existing artifacts.

```powershell
$run = "out/my-diagram"
python diagram.py $run init --method method.md --caption caption.md
```

## 1. Retrieve

Read the two source files in the run. Write a JSON brief with `type`, `structure` and `rationale`. Describe the information topology (linear, branch, merge, or another appropriate term) and figure type (for example pipeline or architecture). Rank the catalog by topology match, figure-type match, and shared terms. Inspect multiple candidate plates and explain the chosen fit. The report preserves all scores and reasons. A user reference takes priority with `--reference reference.json`, using the catalog record fields and an image path relative to the manifest. Record license and scope, even for a user-supplied reference.

```powershell
python diagram.py $run retrieve --brief brief.json
```

## 2. Plan

Read the selected reference and source files. Write `plan.json` outside the run with an `objective`, a list of grounded `facts`, separate `visual_choices`, `labels` mapping unique IDs to exact displayed labels, `edges` as ordered pairs of IDs, `canvas` as two integer dimensions, and a `layout` prose description. Explain what is visually implied by the reference and what the source actually states. The planner is a host task and does not infer ground truth from keywords.

```powershell
python diagram.py $run plan plan.json
```

## 3. Style

Write a single composition derived from the plan and the chosen reference. Use string fields `palette`, `shapes`, `typography`, `arrows`, `spacing`, `reference_application`, and `composition`. Assign semantic colors to roles and use stable labels and arrows. If attaching sample images or computed outputs, describe what each should illustrate and its order. Check the expected final reading width.

```powershell
python diagram.py $run style style.json
```

## 4. Visualize

Use the exact saved prompt, the selected reference raster and any authorized visual inputs. Prefer an already authorized Nano Banana Pro surface with an observed model label. Use built-in ImageGen when the preferred route is unverified or unavailable. Report the actual entry and observed model or “Undisclosed by tool”. Record what was attached and the tool's returned filename or equivalent receipt. The CLI checks hashes and stores a normalized PNG. The original image output stays in the host's output directory.

```powershell
python diagram.py $run prompt 1
# Call the image tool with round-01/prompt.txt and the selected visual references.
python diagram.py $run candidate 1 generated.png --entry "Codex built-in ImageGen" --model "Undisclosed by tool" --evidence "Tool receipt and ordered attachments"
```

## 5. Critique, edit and select

Open the returned image in a separate visual pass. Compare it to the original method and caption. Capture reviewer identity, one observation and `pass`, `fail` or `unclear` status for each ID in `nodes` and each directed pair in `arrows` (keys such as `Noisy -> Median`). Record `extraneous`, `column_readability` and an actionable `revision`. For each further round, the CLI incorporates the previous critique into the next saved prompt. Attach the previous image to the image tool as the edit target. Inspect the second output before choosing a round. Explain the tradeoffs and any remaining defects to correct in the native rebuild.

```powershell
python diagram.py $run critique review-one.json 1
python diagram.py $run prompt 2
# Call the image tool with round-02/prompt.txt, refs and the previous candidate.
python diagram.py $run candidate 2 edited.png --entry "Codex built-in ImageGen" --model "Undisclosed by tool" --evidence "Tool receipt and ordered attachments"
python diagram.py $run critique review-two.json 2
python diagram.py $run select 2 --reason "Explain which defects were resolved and what still needs correction"
```

## 6. Rebuild and verify

Measure the selected image and translate it to the existing standalone refinement plan format. Set `candidate_sha256` from selection and `redraw_notes` describing scaling and corrections. Use native `boxes` with id, text, x/y bounds, fill and stroke, and `edges` with from, to, color and ordered points. Coordinates start at the top left. Optional `illustrations` are native rectangles with unique id, bounds, fill and optional stroke and weight in points. Boxes can use `rounding` and `bottom_margin` in canvas units and `size` in canvas units. Prefer the existing legacy `refine.py` adapter if a trusted Figure Gallery spec is already available. This route uses the existing standalone Visio backend and requires no legacy library.

```powershell
python diagram.py $run build geometry.json --probe Median
python diagram.py $run status
```

The build saves native VSDX, first-page PDF and SVG, an 89 mm print comparison, and a separate edit-check copy. The selected raster is embedded on the second page. Straight routes glue at both ends. Bent paths keep fixed native vertices and need manual repositioning when connected boxes move. Inspect the per-edge glue report. Compare at print scale and review the labels, arrowheads and sample images. Write one Obsidian-ready `Review.md` in the run with relative links or embeds for each stage and add the final visual observations. The auto checks establish file and graph integrity. The host's visual review establishes fidelity to the source and usability at publication scale.

For a complex architecture, composition can include `underlays` for semantic regions, editable icon paths in `illustrations`, and independent image tiles using `file` paths inside the run. The first page verifies the expected tile count. Use `column_mm` for the print proof and `vector_tip` on a fixed bent route to align a native arrowhead to its final segment. The local large-figure renderer reads explicit per-image crop coordinates and per-figure layout; use `python -m workflow.frameworks.render large-frameworks KEY` with the archived case folders. `python -m workflow.frameworks.audit large-frameworks` verifies the five deliveries and writes their preview atlas.

## Sources

The five image stages follow the role division in [PaperBanana §§2–3](https://arxiv.org/html/2601.23265v1#S3) and the [official implementation](https://github.com/dwzhu-pku/PaperBanana). This implementation uses a deterministic shortlisting step, the interactive host for semantic and visual work, and native Visio as the sixth stage. Case 2 in [Zhu et al., Figure 7](https://arxiv.org/html/2601.23265v1/case_diagram.png) is represented by an attributed crop of the PaperBanana row from the CC BY 4.0 paper. The other three reference plates and denoising data are original project assets under the repository license.
