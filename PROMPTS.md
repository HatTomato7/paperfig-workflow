# Framework prompts

## 1. Plan from the fact card

Use [facts](examples/facts.json) as the sole authority on labels and directed edges. For a different subject replace the fact card first. Use the visual reference for a wide canvas, a reading order from left to right, a lighter header strip for each zone, and a visually separate dashed route. Borrow these layout conventions only. Specify module ID, label verbatim, box bounds, arrow start and end on named borders, intermediate bend points, and stacking order. Fit inside 1200 by 560 pixels with white exterior space. Put station subsets at left, calibration and prediction in the center, independent scoring at right. Reserve the Formula box below Model/Predict for editable text. Preserve `ŷ = f(x; θ)  |  frozen θ`. Report uncertainty before drawing.

## 2. Produce a draft

Render the approved [composition](examples/framework.json) at 1200 by 560. Keep all IDs in the handoff and reproduce exact visible labels. The main route runs Fit → QC → Model → Predict → Match → Score. The dashed lower route runs Holdout → Match, entering below the solid arrow. Keep the formula region free of decorative marks. Use the reference only for zones, reading order, and visual encoding. Use the fact card for scientific content. Omit all additional datasets, real station names, numerical results and model architectures.

On an already authorized official image interface, record the exact reported model ID, date, source and prompt. Preserve the original export privately, and record any raster normalization before hashing the exact 1200 × 560 image used as the draft. Save adjacent JSON with `source`, `model`, and `sha256` of the ingested image. The included draft is an intentionally flawed hand-authored PNG.

## 3. Review in a fresh pass

Use the frozen fact card, approved composition and draft. First review the whole image at manuscript width and trace the main route and dashed route independently. Then magnify each named panel. Verify exact labels, the formula and its reserved space, endpoints, arrow direction, and related line styles. For each finding give the region or coordinates, what the draft shows, expected behavior, severity, and the smallest repair. Treat changed facts or cross-connected split paths as blocking. Recheck the repaired figure against facts and the measured plan. Record native text and endpoint behavior after SaveAs and reopening.

## Results plot

Treat the frozen CSV as the sole numeric input. Report columns, units, row count, counts by group, duplicate keys, missing values and interval definition. Extract only chart type and visual encoding from a licensed reference. Reproduce the supplied estimates and bounds with linear axes. Use a separate panel for upper minus lower. Keep styles in a versioned JSON, and audit input hashes, representative points and interval bounds. Report any data ambiguity before plotting.
