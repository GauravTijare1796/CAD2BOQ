# CAD2BOQ benchmark results

Evaluation stage: **before human correction**. No trained model; no DB or server used.

Synthetic N=40. Real N=0.
Real-world performance **not evaluated** (Real N=0).
Clean synthetic quantity gate: **True**.
Execution failures: 0; drawings with metric/quantity mismatches: 15.

## Protocol

Five parameter groups, eight variants each; all variants of a source group stay in one split. No model is trained on these splits.
Geometry matching uses maximum-cardinality one-to-one bipartite matching, independently of production detection rules. No count-only matching.
Walls: Hausdorff distance <=0.05 m and relative length error <=5%. Openings: each bbox edge differs by <=0.05 m (degenerate line boxes allowed).
Rooms: polygon IoU >=0.90 and centroid separation <=0.05 m. Matches never cross classes. Matching tolerances are not quantity tolerances.
Quantity tolerances: wall m3 and room m2 absolute <=0.0001; door/window counts exact. Errors are differences of returned calculator quantities, before display rounding.
Raw signed/absolute errors, four-decimal display errors, percentage errors and all traces are in results.json / quantity_errors.csv. Zero-reference percentage is N/A.
P/R/F1 use pooled TP/FP/FN per class, never one blended accuracy. Undefined denominators are N/A. Execution failures are counted/listed separately, not silently scored as zero.
Unknown units remain provisional; matching and quantities use the parser assumption, not a human-confirmed unit. Synthetic reference height 3.0 m / thickness 0.23 m are declared assumptions.
Duplicate/double-line walls and unmapped layers are intentionally evaluated without cleanup or human mapping. Failures are retained for Step 8; detection/calculation code is unchanged.

## Per-class results

| Source/stratum | Submitted | Completed | Class | TP | FP | FN | Precision | Recall | F1 |
| --- | ---: | ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| synthetic/all | 40 | 40 | wall | 150 | 75 | 50 | 0.666667 | 0.75 | 0.705882 |
| synthetic/all | 40 | 40 | door | 70 | 0 | 10 | 1 | 0.875 | 0.933333 |
| synthetic/all | 40 | 40 | window | 70 | 0 | 10 | 1 | 0.875 | 0.933333 |
| synthetic/all | 40 | 40 | room | 70 | 0 | 10 | 1 | 0.875 | 0.933333 |
| synthetic/clean | 20 | 20 | wall | 100 | 0 | 0 | 1 | 1 | 1 |
| synthetic/clean | 20 | 20 | door | 40 | 0 | 0 | 1 | 1 | 1 |
| synthetic/clean | 20 | 20 | window | 40 | 0 | 0 | 1 | 1 | 1 |
| synthetic/clean | 20 | 20 | room | 40 | 0 | 0 | 1 | 1 | 1 |
| synthetic/provisional | 5 | 5 | wall | 25 | 0 | 0 | 1 | 1 | 1 |
| synthetic/provisional | 5 | 5 | door | 10 | 0 | 0 | 1 | 1 | 1 |
| synthetic/provisional | 5 | 5 | window | 10 | 0 | 0 | 1 | 1 | 1 |
| synthetic/provisional | 5 | 5 | room | 10 | 0 | 0 | 1 | 1 | 1 |
| synthetic/messy | 15 | 15 | wall | 25 | 75 | 50 | 0.25 | 0.333333 | 0.285714 |
| synthetic/messy | 15 | 15 | door | 20 | 0 | 10 | 1 | 0.666667 | 0.8 |
| synthetic/messy | 15 | 15 | window | 20 | 0 | 10 | 1 | 0.666667 | 0.8 |
| synthetic/messy | 15 | 15 | room | 20 | 0 | 10 | 1 | 0.666667 | 0.8 |
| real/all | 0 | 0 | wall | 0 | 0 | 0 | N/A | N/A | N/A |
| real/all | 0 | 0 | door | 0 | 0 | 0 | N/A | N/A | N/A |
| real/all | 0 | 0 | window | 0 | 0 | 0 | N/A | N/A | N/A |
| real/all | 0 | 0 | room | 0 | 0 | 0 | N/A | N/A | N/A |

## Per-drawing quantity errors

| Drawing | Source/quality | Status | Wall abs m3 (%) | Room abs m2 (%) | Door abs (nos) | Window abs (nos) |
| --- | --- | --- | ---: | ---: | ---: | ---: |
| syn-plan-01-clean_mm | synthetic/clean | ok | 3.55271e-15 (1.71629e-14%) | 0 (0%) | 0 | 0 |
| syn-plan-01-clean_cm | synthetic/clean | ok | 3.55271e-15 (1.71629e-14%) | 0 (0%) | 0 | 0 |
| syn-plan-01-clean_m | synthetic/clean | ok | 3.55271e-15 (1.71629e-14%) | 0 (0%) | 0 | 0 |
| syn-plan-01-clean_ft_rotated | synthetic/clean | ok | 3.55271e-15 (1.71629e-14%) | 0 (0%) | 0 | 0 |
| syn-plan-01-unitless_rotated | synthetic/provisional | ok | 3.55271e-15 (1.71629e-14%) | 0 (0%) | 0 | 0 |
| syn-plan-01-unmapped_layers | synthetic/messy | mismatch | 20.7 (100%) | 36 (100%) | 2 | 2 |
| syn-plan-01-duplicate_walls | synthetic/messy | mismatch | 20.7 (100%) | 0 (0%) | 0 | 0 |
| syn-plan-01-double_line_walls | synthetic/messy | mismatch | 20.7 (100%) | 0 (0%) | 0 | 0 |
| syn-plan-02-clean_mm | synthetic/clean | ok | 3.55271e-15 (1.60902e-14%) | 0 (0%) | 0 | 0 |
| syn-plan-02-clean_cm | synthetic/clean | ok | 3.55271e-15 (1.60902e-14%) | 0 (0%) | 0 | 0 |
| syn-plan-02-clean_m | synthetic/clean | ok | 3.55271e-15 (1.60902e-14%) | 0 (0%) | 0 | 0 |
| syn-plan-02-clean_ft_rotated | synthetic/clean | ok | 3.55271e-15 (1.60902e-14%) | 0 (0%) | 0 | 0 |
| syn-plan-02-unitless_rotated | synthetic/provisional | ok | 3.55271e-15 (1.60902e-14%) | 0 (0%) | 0 | 0 |
| syn-plan-02-unmapped_layers | synthetic/messy | mismatch | 22.08 (100%) | 40 (100%) | 2 | 2 |
| syn-plan-02-duplicate_walls | synthetic/messy | mismatch | 22.08 (100%) | 0 (0%) | 0 | 0 |
| syn-plan-02-double_line_walls | synthetic/messy | mismatch | 22.08 (100%) | 0 (0%) | 0 | 0 |
| syn-plan-03-clean_mm | synthetic/clean | ok | 0 (0%) | 0 (0%) | 0 | 0 |
| syn-plan-03-clean_cm | synthetic/clean | ok | 0 (0%) | 0 (0%) | 0 | 0 |
| syn-plan-03-clean_m | synthetic/clean | ok | 0 (0%) | 0 (0%) | 0 | 0 |
| syn-plan-03-clean_ft_rotated | synthetic/clean | ok | 0 (0%) | 0 (0%) | 0 | 0 |
| syn-plan-03-unitless_rotated | synthetic/provisional | ok | 0 (0%) | 0 (0%) | 0 | 0 |
| syn-plan-03-unmapped_layers | synthetic/messy | mismatch | 27.6 (100%) | 66 (100%) | 2 | 2 |
| syn-plan-03-duplicate_walls | synthetic/messy | mismatch | 27.6 (100%) | 0 (0%) | 0 | 0 |
| syn-plan-03-double_line_walls | synthetic/messy | mismatch | 27.6 (100%) | 0 (0%) | 0 | 0 |
| syn-plan-04-clean_mm | synthetic/clean | ok | 3.55271e-15 (1.32022e-14%) | 0 (0%) | 0 | 0 |
| syn-plan-04-clean_cm | synthetic/clean | ok | 3.55271e-15 (1.32022e-14%) | 0 (0%) | 0 | 0 |
| syn-plan-04-clean_m | synthetic/clean | ok | 3.55271e-15 (1.32022e-14%) | 0 (0%) | 0 | 0 |
| syn-plan-04-clean_ft_rotated | synthetic/clean | ok | 3.55271e-15 (1.32022e-14%) | 0 (0%) | 0 | 0 |
| syn-plan-04-unitless_rotated | synthetic/provisional | ok | 3.55271e-15 (1.32022e-14%) | 0 (0%) | 0 | 0 |
| syn-plan-04-unmapped_layers | synthetic/messy | mismatch | 26.91 (100%) | 60 (100%) | 2 | 2 |
| syn-plan-04-duplicate_walls | synthetic/messy | mismatch | 26.91 (100%) | 0 (0%) | 0 | 0 |
| syn-plan-04-double_line_walls | synthetic/messy | mismatch | 26.91 (100%) | 0 (0%) | 0 | 0 |
| syn-plan-05-clean_mm | synthetic/clean | ok | 3.55271e-15 (1.35496e-14%) | 0 (0%) | 0 | 0 |
| syn-plan-05-clean_cm | synthetic/clean | ok | 3.55271e-15 (1.35496e-14%) | 0 (0%) | 0 | 0 |
| syn-plan-05-clean_m | synthetic/clean | ok | 3.55271e-15 (1.35496e-14%) | 0 (0%) | 0 | 0 |
| syn-plan-05-clean_ft_rotated | synthetic/clean | ok | 3.55271e-15 (1.35496e-14%) | 0 (0%) | 0 | 0 |
| syn-plan-05-unitless_rotated | synthetic/provisional | ok | 3.55271e-15 (1.35496e-14%) | 0 (0%) | 0 | 0 |
| syn-plan-05-unmapped_layers | synthetic/messy | mismatch | 26.22 (100%) | 52 (100%) | 2 | 2 |
| syn-plan-05-duplicate_walls | synthetic/messy | mismatch | 26.22 (100%) | 0 (0%) | 0 | 0 |
| syn-plan-05-double_line_walls | synthetic/messy | mismatch | 26.22 (100%) | 0 (0%) | 0 | 0 |

## Failures and warnings (every affected drawing retained)

- syn-plan-01-unitless_rotated: quantities match the synthetic reference; units provisional: final approval still requires confirmation
- syn-plan-01-unmapped_layers: wall: FP=0, FN=5; door: FP=0, FN=2; window: FP=0, FN=2; room: FP=0, FN=2; wall_volume_m3: absolute error 20.7; room_area_m2: absolute error 36; door_count: absolute error 2; window_count: absolute error 2
- syn-plan-01-duplicate_walls: wall: FP=5, FN=0; wall_volume_m3: absolute error 20.7
- syn-plan-01-double_line_walls: wall: FP=10, FN=5; wall_volume_m3: absolute error 20.7
- syn-plan-02-unitless_rotated: quantities match the synthetic reference; units provisional: final approval still requires confirmation
- syn-plan-02-unmapped_layers: wall: FP=0, FN=5; door: FP=0, FN=2; window: FP=0, FN=2; room: FP=0, FN=2; wall_volume_m3: absolute error 22.08; room_area_m2: absolute error 40; door_count: absolute error 2; window_count: absolute error 2
- syn-plan-02-duplicate_walls: wall: FP=5, FN=0; wall_volume_m3: absolute error 22.08
- syn-plan-02-double_line_walls: wall: FP=10, FN=5; wall_volume_m3: absolute error 22.08
- syn-plan-03-unitless_rotated: quantities match the synthetic reference; units provisional: final approval still requires confirmation
- syn-plan-03-unmapped_layers: wall: FP=0, FN=5; door: FP=0, FN=2; window: FP=0, FN=2; room: FP=0, FN=2; wall_volume_m3: absolute error 27.6; room_area_m2: absolute error 66; door_count: absolute error 2; window_count: absolute error 2
- syn-plan-03-duplicate_walls: wall: FP=5, FN=0; wall_volume_m3: absolute error 27.6
- syn-plan-03-double_line_walls: wall: FP=10, FN=5; wall_volume_m3: absolute error 27.6
- syn-plan-04-unitless_rotated: quantities match the synthetic reference; units provisional: final approval still requires confirmation
- syn-plan-04-unmapped_layers: wall: FP=0, FN=5; door: FP=0, FN=2; window: FP=0, FN=2; room: FP=0, FN=2; wall_volume_m3: absolute error 26.91; room_area_m2: absolute error 60; door_count: absolute error 2; window_count: absolute error 2
- syn-plan-04-duplicate_walls: wall: FP=5, FN=0; wall_volume_m3: absolute error 26.91
- syn-plan-04-double_line_walls: wall: FP=10, FN=5; wall_volume_m3: absolute error 26.91
- syn-plan-05-unitless_rotated: quantities match the synthetic reference; units provisional: final approval still requires confirmation
- syn-plan-05-unmapped_layers: wall: FP=0, FN=5; door: FP=0, FN=2; window: FP=0, FN=2; room: FP=0, FN=2; wall_volume_m3: absolute error 26.22; room_area_m2: absolute error 52; door_count: absolute error 2; window_count: absolute error 2
- syn-plan-05-duplicate_walls: wall: FP=5, FN=0; wall_volume_m3: absolute error 26.22
- syn-plan-05-double_line_walls: wall: FP=10, FN=5; wall_volume_m3: absolute error 26.22

## Artifact interpretation

See manifest.csv for source, licence/permission, group/split and SHA-256 checksums; generated/*/ground_truth.json for independently specified physical geometry/formulas.
See element_metrics.csv for per-drawing/class scores, quantity_errors.csv for per-drawing quantity errors and results.json for raw values, matches and source-entity/formula traces.
Synthetic results describe this parameter family only. Real-data intake and independent annotation requirements are in real/README.md. No real-world accuracy claim is supported by synthetic results.
