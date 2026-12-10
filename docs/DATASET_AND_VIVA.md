# Dataset facts and examiner answers

- The product reads DXF. Detection is rule-based; no model is trained. Quantities
  come from geometry and formulas, followed by human review.
- Step 6 generated 40 synthetic DXFs from five base layouts with eight variants
  each. Seed 1729, provenance, source-group splits, checksums and independent
  physical truth are in backend/benchmark. Variants stay in the same split.
- No external dataset search or licence verification was performed in Step 6.
  Do not claim that all public datasets are images or no suitable DXF dataset
  exists. Inspect specific sources and licences before using them.
- Real N=0. Real-world performance is not evaluated. Target: 15-25 permissioned
  real drawings with independent annotations; see benchmark/real/README.md.
- Before correction, all 20 clean synthetic cases meet the 0.0001 m3/m2 quantity
  tolerance with exact counts. Five unitless variants remain provisional.
  Fifteen messy variants fail: unmapped layers and duplicate/double-line walls.
- Across all 40 synthetic drawings: wall P/R/F1 = 0.666667/0.75/0.705882;
  door, window and room each = 1/0.875/0.933333. These are per-class geometry
  matches, not blended accuracy or real-world accuracy.
- Show backend/benchmark/report.md and individual errors when asked about
  accuracy. No after-correction run was performed. Results describe this small
  parameter family only, not 40 independent layouts.
- Verification supports editing/rejecting with audit history. Manual addition,
  configurable rates and cost/version workflows belong to later steps; do not
  claim them complete here.
- Synthetic wall height 3.0 m and thickness 0.23 m are assumptions. Product
  scores mean Rule match score, not learned confidence.
- Do not claim YOLO, OCR, trained classifiers, DWG/PDF input or real-data accuracy
  unless separately implemented and measured.
