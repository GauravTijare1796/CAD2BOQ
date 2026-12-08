# Dataset facts and examiner answers (say only what is true)

## Honest facts
- The current product reads **DXF** files. It trains **no model**, so it has no training dataset. It needs an **evaluation benchmark**.
- CubiCasa5K, RPLAN, Structured3D, Roboflow floor plans = IMAGE datasets. FloorPlanCAD = SVG/PNG, non-commercial annotations. None is a DXF, so none feeds this pipeline directly.
- No Kaggle DXF dataset with BOQ ground truth was found, so ground truth is produced by us. Verify each licence and format when you download.

## Our benchmark (built in Step 6)
| Part | What | Manual work |
|------|------|-------------|
| Synthetic plans | 40 generated DXFs with ground truth derived from generator parameters | write generator, review formulas |
| Real DXFs | 15-25 plans from civil dept / permission-given sources / free CAD libraries (check licence) | collect, label by eye, measure wall length |
| Manifest | source, licence, units, split, checksum per drawing | fill in |
Report per element type: precision, recall, F1; and quantity error. Report before and after human correction separately. Keep variants of one plan in the same split.

## Likely questions
- Where is your dataset from? -> "Synthetic plans we generate with a script, with ground truth computed from the generator parameters, plus N real DXFs from <sources>, each with a manifest row recording source and permission."
- Why not Kaggle? -> "Public floor-plan datasets are images, not DXF, and have no BOQ ground truth. We would need an image pipeline, which is outside the finished scope (future work)."
- Does it work on real drawings? -> show benchmark/report.md (real split) incl. failure cases.
- How accurate? -> per-class P/R/F1 and quantity error, never one blended number.
- Is it AI? -> "Detection is rule-based on layers and geometry; ML is optional and only classifies. Quantities always come from geometry and formulas, so every number is traceable."
- What if it misses something? -> verification: edit, add, reject, with an audit log.
- Are costs current? -> rates are editable; sample rates are labelled with source and date.
- Do not claim: YOLO, OCR, CubiCasa training, DWG or PDF input unless that step is actually finished and measured.
