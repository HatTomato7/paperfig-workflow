# Public example review

## Framework

At full composition scale, the solid route is the dominant left-to-right path. The amber route is separated vertically and joins the pairing box at a distinct point. There are six edges. The branch enters Match from Holdout without passing through Fit, QC, Model or Predict.

| Draft finding | Severity | Repair and verification |
| --- | --- | --- |
| The Model box reads “Neural network”. | Blocking scientific claim | Set the editable label to “Fit parameters”. Exact label checked against the fact card. |
| The dashed Holdout route ends in the Model box. | Blocking data split error | Route horizontally at y=408, rise at x=893, and terminate at (929,243) on Match. Check each edge’s direction and verify both endpoints against module borders. |

The [marked draft](gallery/annotated-draft.png) and [side-by-side](gallery/framework-final/comparison.png) show both changes. The formula remains editable. The standalone run reopened a SaveAs copy after changing Match text and translating it by 0.08 in. Visio reported ten glue records for five straight edges. Edge4 and Edge6 moved. The amber elbow Edge5 remained fixed. The compatible legacy build used six geometry-fixed lines and had zero glue records. The hand-authored draft was imported locally. The official model generation path was outside this run.

## Results

The two variants use the same immutable CSV. Both have ten rows, five per group, with zero missing values and zero duplicate group/day keys. The following measurements were checked directly against the CSV and both exported variants. Values and interval widths are in g/kg.

| Group | Day | Estimate | Lower | Upper | Width |
| --- | ---: | ---: | ---: | ---: | ---: |
| Fit | 0 | 29.10 | 28.70 | 29.50 | 0.80 |
| Fit | 2 | 29.60 | 29.15 | 30.05 | 0.90 |
| Fit | 4 | 29.80 | 29.45 | 30.15 | 0.70 |
| Held-out | 0 | 28.60 | 27.95 | 29.25 | 1.30 |
| Held-out | 2 | 28.90 | 28.35 | 29.45 | 1.10 |
| Held-out | 4 | 29.45 | 28.95 | 29.95 | 1.00 |

The band and whisker variants retain both legend entries and their marker/line coding. Day ticks are 0 through 4. Panel B starts at zero. The audit records the exact vertical limits and the input hashes.
