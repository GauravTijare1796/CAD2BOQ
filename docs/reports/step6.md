# Step 6 review checkpoint — 2026-12-10

READY FOR REVIEW: Step 6. Implementation and synthetic gate complete; real-data
acquisition/validation is unmet. Step 7 has not started. Branch verified with
`git symbolic-ref --short HEAD`: `feat/benchmark`. Git writes remain with user.
User reports Step 5 merged/tagged step5-auth-safety. Read-only comparison shows
branch/main differences in README.md and .gitignore only; no rebase performed.

## Files changed

- backend/benchmark/__init__.py, generate_benchmark.py, evaluate.py.
- backend/benchmark/README.md and real/README.md: reproducibility and intake.
- backend/benchmark/generated/: 40 plan.dxf and 40 ground_truth.json files.
- backend/benchmark/manifest.csv, corpus.json: provenance, seed, splits, checksums.
- backend/benchmark/results.json, element_metrics.csv, quantity_errors.csv,
  report.md: actual evaluation output, per-case errors and source/formula traces.
- backend/tests/test_benchmark.py: ten tests, independent expected values.
- docs/DATASET_AND_VIVA.md, docs/PLAN.md, PROJECT_STATUS.md.

No production app code, frontend, dependencies or formulas changed. Preexisting
tracked Python 3.14 bytecode modifications are excluded from this work; do not
stage them. No production DB, application server or external endpoint used.
Import probe confirmed `app.database imported: False` for benchmark.evaluate.

## Test-first evidence and exact commands

Commands below run from backend with Python 3.12.10. Outputs are real summaries;
the full suite was executed by the user because sandbox TestClient/asyncio hangs.
The agent did not rerun it. One warning is the existing Starlette/httpx deprecation.

Baseline:
```powershell
.\.venv312\Scripts\python.exe -m pytest tests/test_auth_unit.py tests/test_units_detection_unit.py tests/test_unit_selection.py tests/test_viewer_preferences.py -q
```
`32 passed, 1 warning in 1.36s` (exit 0).

Initial eight benchmark tests before implementation:
```powershell
.\.venv312\Scripts\python.exe -m pytest tests/test_benchmark.py -q
```
`8 failed, 1 warning in 0.59s` (benchmark module absent). After implementation:
`8 passed, 1 warning in 2.67s`. Two additional guards added; intermediate output:
`1 failed, 9 passed, 1 warning in 4.75s` (unregistered real-file reporting missing).
Malformed-DXF retention already passed; it is positive coverage, not red evidence.
After the reporting fix: `10 passed, 1 warning in 4.40s`.

Final focused regression:
```powershell
.\.venv312\Scripts\python.exe -m pytest tests/test_benchmark.py tests/test_auth_unit.py tests/test_units_detection_unit.py tests/test_unit_selection.py tests/test_viewer_preferences.py -q
```
`42 passed, 1 warning in 16.60s` (exit 0).

User full regression, pasted in conversation:
```powershell
.\.venv312\Scripts\python.exe -m pytest
```
`113 passed, 1 warning in 29.21s`; no xfails.

Saved corpus generation:
```powershell
.\.venv312\Scripts\python.exe benchmark/generate_benchmark.py
```
`Generated 40 synthetic DXFs with seed 1729; 5 source groups, 8 variants each.`
Exit 0. Tests generate twice in separate temporary roots and compare all bytes.

Actual evaluation:
```powershell
.\.venv312\Scripts\python.exe benchmark/evaluate.py
.\.venv312\Scripts\python.exe benchmark/evaluate.py --strict-all
```
Both produced:
```text
Synthetic N=40; Real N=0; clean quantity gate=True
Execution failures=0; metric/quantity mismatch drawings=15
Real-world performance not evaluated (Real N=0).
synthetic wall: TP=150 FP=75 FN=50 P=0.666667 R=0.75 F1=0.705882
synthetic door: TP=70 FP=0 FN=10 P=1 R=0.875 F1=0.933333
synthetic window: TP=70 FP=0 FN=10 P=1 R=0.875 F1=0.933333
synthetic room: TP=70 FP=0 FN=10 P=1 R=0.875 F1=0.933333
synthetic wall_volume_m3: max absolute error=27.6; max % error=100
synthetic room_area_m2: max absolute error=66; max % error=100
synthetic door_count: max absolute error=2; max % error=100
synthetic window_count: max absolute error=2; max % error=100
```
Default exit 0 checks clean quantities/execution/registration, not all variants.
Strict exit 1 is expected and preserves the 15 known messy mismatches. Real
metrics/quantity maxima are all N/A. Report paths printed below backend/benchmark.

## Acceptance and remaining limitations

| Criterion | Evidence / status |
| --- | --- |
| 40 synthetic DXFs, units and variants | Met: five base layouts x eight variants; mm/cm/m/ft/unitless, rotation, recognized/unmapped layers, door representations, duplicate/double-line walls |
| Independent truth | Met: generator parameters and explicit physical geometry/formulas; no application imports; 9 x 4 reference = 30 m walls, 20.7 m3 gross, 36 m2 rooms, two doors/windows |
| Assumption provenance | Met: 3 m height, 0.23 m thickness assumptions; unitless results provisional |
| Reproducible manifest | Met: seed 1729; SHA-256 for drawing and annotation; grouped splits 24/8/8; byte comparison tests |
| Geometry P/R/F1 | Met: independent maximum-cardinality one-to-one matching; published thresholds and per-class/drawing counts |
| Clean quantity gate | Met: 20 clean cases within absolute 0.0001 m3/m2, counts exact; raw returned-quantity errors plus four-decimal display errors retained |
| Failure retention | Met: all 40 rows retained, 15 mismatches, zero execution errors; corruption/parse/path/group/zero-denominator guards |
| Real drawings and manual validation | UNMET: Real N=0, no real-world performance evaluated; intake README targets 15-25 permissioned annotated files |
| Full regression | Met: user 113 passed; focused local 42 passed |
| Frontend/build/live/browser | Not applicable: no UI or endpoint changes; no server launched |

Twenty clean cases have perfect per-class matching. Five unitless variants also
match but do not establish confirmed units. Five unmapped-layer cases miss
elements/quantities; five duplicate-wall and five double-line-wall cases overcount
physical walls. Their outputs remain published for later mapping/cleanup work;
Step 6 does not alter detector/calculator to improve scores.

This small family is not representative of arbitrary architectural drawings.
Train/val/test labels document grouping only; no model is trained. Evaluation is
before human correction; after-correction performance is unmeasured. The quantity
error baseline is the calculator's returned values (already rounded where its
implementation rounds), not hidden unrounded intermediates.

Suggested user commit: `Step 6: add reproducible geometry benchmark and evaluation`.
Review the manifest, independent truth and retained failures before merge/tag.
Do not include __pycache__, .pyc, databases or secrets. Git writes are user-only.
