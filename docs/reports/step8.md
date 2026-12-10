# Step 8 — implementation and evidence

Completed implementation pass 2026-12-11 (Asia/Kolkata). Final acceptance is still
ready for user merge/tag after the user confirmed the browser checklist below.
User-run TestClient/full-suite evidence is green.

## Scope and boundaries

User authorized whole Step 8 in one pass. Read PROJECT_STATUS.md first, AGENTS.md,
docs/PLAN.md and CODEX_PROMPTS.md Step 8. Stayed on feat/validation, confirmed
read-only before and after interruption. Baseline user full suite is 216 passed,
1 warning in 35.64s from Step 7. Read-only Git later showed Step 7 merge 1a53c77.
Agent performed no Git writes, application server starts, production DB access or
external downloads. No dependencies added. No known-defect markers removed.
No Step 9 work.

Cleanup is deterministic CAD preprocessing, explicitly authorized by Step 8.
Geometry determines measurements; the quantity calculator/formulas are unchanged.
Routers orchestrate; new calculation/detection work lives in services. Advisory
validation is a separate stage that only writes diagnostic rows/staleness, never
element/calculation/review/BOQ numbers. Original source handles/geometries and
operation provenance are retained. All test databases/DXFs are disposable.

## What changed

- Same-layer duplicate/collinear overlap union; 10 mm endpoint snapping, including
  closed-polyline closure consistency. Parallel centerlines are preserved by
  default. User-selected double-line layers convert only unique coextensive pairs
  into centerlines with extracted thickness. Ambiguity remains flagged.
- Layer mappings persist per drawing, with owner-scoped GET/PUT and exact layer
  names. Save and reprocess is transactional, resets current reviews/element
  measurement edits/opening associations, clears the mutable BOQ projection and
  makes it stale. Historical versions survive; user/template/rate data remains.
- Shared processing service handles parse/detect/calculate/persist. New SQLite
  columns/table have an idempotent upgrade. Failed mapping processing rolls back.
- TEXT/MTEXT association adds room metadata/source handles without altering area.
  Conflicting labels are retained, not guessed. UI displays unambiguous names.
- Persisted advisory flags: missing dimensions, disconnected endpoints, room with
  no nearby door, original tiny segments, unmapped layers, unresolved/ambiguous
  parallel faces, label ambiguity and cleanup information. Review/edit marks flags
  stale. Recheck only updates diagnostics; GET routes are pure reads.
- Drawing Detail and Verification expose real saved mapping/policy controls,
  recheck/reload actions, stale notices and flag badges. Mapping drafts survive
  unrelated review refreshes. Warnings explicitly disclose review/measurement
  resets. No fake successful actions or API/hook mocks.
- Benchmark strict checksums retained. Raw reports regenerated with cleanup hashes,
  alongside captured before output and a separate explicit-configuration experiment.

Policy/tolerances, geometry limits and usage: docs/STEP8_VALIDATION.md. Double-line
policy was stated before implementation: preserve parallel lines by default,
convert only after explicit per-layer interpretation. Detailed thresholds are
visible in the UI and documentation; no DSR/compliance or real-data claims added.

## Tests first and real command output

Commands below ran from backend using `.venv312` Python 3.12.10. All warnings are
the existing Starlette TestClient/httpx deprecation, not introduced by Step 8.

```text
# Baseline:
.\.venv312\Scripts\python.exe -m pytest tests/test_step7_completion.py tests/test_step7_schema_upgrade.py tests/test_rules_cost.py tests/test_formula_safety.py tests/test_costing_router.py tests/test_auth_unit.py tests/test_units_detection_unit.py tests/test_viewer_preferences.py -q
119 passed, 1 warning in 5.19s

# New tests before implementation:
.\.venv312\Scripts\python.exe -m pytest tests/test_step8_geometry.py tests/test_step8_validation.py -q --tb=short
13 failed, 1 passed, 1 warning in 0.56s
# Failures covered duplicate/overlap lengths, unclosed 4 mm gaps in four units,
# missing mapping policy API, label association, persistence, advisory and upgrade.
# The passing case was an intentional preservation guard for parallel walls.

# After cleanup implementation:
.\.venv312\Scripts\python.exe -m pytest tests/test_step8_geometry.py tests/test_units_detection_unit.py -q --tb=short
28 passed, 1 warning in 0.33s

# After persistence/schema/advisory implementation:
.\.venv312\Scripts\python.exe -m pytest tests/test_step8_geometry.py tests/test_step8_validation.py tests/test_step7_schema_upgrade.py tests/test_auth_unit.py tests/test_units_detection_unit.py -q --tb=short
38 passed, 1 warning in 1.40s

# Broader synchronous selection before updating historical benchmark guard:
.\.venv312\Scripts\python.exe -m pytest tests/test_step8_geometry.py tests/test_step8_validation.py tests/test_benchmark.py tests/test_step7_completion.py tests/test_step7_schema_upgrade.py tests/test_rules_cost.py tests/test_formula_safety.py tests/test_costing_router.py tests/test_auth_unit.py tests/test_units_detection_unit.py tests/test_viewer_preferences.py -q --tb=short
1 failed, 142 passed, 1 warning in 10.39s
# Only failure: Step 6 guard expected duplicate walls to produce 5 false positives.
# Replaced that defect expectation with zero FP/FN and known quantity tolerance;
# retained unmapped-case mismatch checks and every unchanged ground-truth value.

# Same broad selection after correction, before final closure guard:
143 passed, 1 warning in 10.42s
# Repeated after later source edits: 143 passed in 10.30s and 10.14s, same warning.

# Additional closed-polyline regression before its fix:
.\.venv312\Scripts\python.exe -m pytest tests/test_step8_geometry.py::test_snapping_closed_polyline_moves_both_copies_of_the_closure_vertex -q --tb=short
1 failed, 1 warning in 0.49s
# Start [-0.004, 0] differed from closing vertex [0, 0].
# Fixed by treating the duplicate closure coordinate as one logical endpoint.

# Final exact focused command, after all source changes:
.\.venv312\Scripts\python.exe -m pytest tests/test_step8_geometry.py tests/test_step8_validation.py tests/test_benchmark.py tests/test_step7_completion.py tests/test_step7_schema_upgrade.py tests/test_rules_cost.py tests/test_formula_safety.py tests/test_costing_router.py tests/test_auth_unit.py tests/test_units_detection_unit.py tests/test_viewer_preferences.py -q --tb=short
144 passed, 1 warning in 11.76s

# HTTP collection ONLY:
.\.venv312\Scripts\python.exe -m pytest tests/test_step8_http.py --collect-only -q
6 tests collected in 0.04s

# Full collection ONLY, after final new regression:
.\.venv312\Scripts\python.exe -m pytest --collect-only -q | Select-Object -Last 3
237 tests collected in 0.09s
```

No unexpected failures remain in executed tests. HTTP/asyncio tests were not run
in the sandbox, per the user's established constraint. Collection is not a pass.
Before the final closure guard, full collection reported 236 in 0.16s; superseded.

Independent expected values: 4 m wall gives 2.76 m3 at assumed 3 m height/0.23 m
thickness; overlapping lengths 0–3 and 1–4 union to 4 m; a 4 m square has 16 m2
area and 16 m perimeter, giving 11.04 m3 rather than double that for duplicate
walls; paired faces at +/-0.115 m yield 0.23 m thickness; moving a closure point
4 mm produces a trapezoid of area (4.004 + 4)/2 * 4 = 16.008 m2. Expected values
were not derived from the app. Advisory recheck compares persisted measurements,
review state, calculation quantities and BOQ stale state before/after; the new
HTTP flow additionally compares BOQ and version responses across a recheck.

## Benchmark evidence, including checkout issue

The initial captured run had 40 execution errors from checksum mismatches. An
independent byte check found all 40 DXFs and 40 annotations matched their existing
manifest SHA-256 after CRLF-to-LF normalization. Restored only those proven bytes;
no ground-truth/reference values or manifest checksums were rewritten.
`.gitattributes` now marks generated artifacts `-text` to prevent conversion.
Preserved the failure run as step8_before_checkout_error.json and captured the
actual pre-cleanup pipeline as step8_before.json after restoring bytes:

```text
Restored exact recorded bytes for 80 files
{"synthetic_count":40,"real_count":0,"clean_gate_passed":true,"execution_failures":0,"mismatch_count":15}
```

A representative restored DXF was also checked against the HEAD blob using
read-only `git show`: bytes equal True; working CRLF count 0, HEAD CRLF count 0.
Git may still list restored files as modified against cached line-ending state;
review exact bytes/attributes when staging, not changed expected quantities.

Actual default command:

```text
.\.venv312\Scripts\python.exe benchmark/evaluate.py
Synthetic N=40; Real N=0; clean quantity gate=True
Execution failures=0; metric/quantity mismatch drawings=10
Real-world performance not evaluated (Real N=0).
synthetic wall: TP=150 FP=50 FN=50 P=0.75 R=0.75 F1=0.75
synthetic door: TP=70 FP=0 FN=10 P=1 R=0.875 F1=0.933333
synthetic window: TP=70 FP=0 FN=10 P=1 R=0.875 F1=0.933333
synthetic room: TP=70 FP=0 FN=10 P=1 R=0.875 F1=0.933333
synthetic wall_volume_m3: max absolute error=27.6; max % error=100
synthetic room_area_m2: max absolute error=66; max % error=100
synthetic door_count: max absolute error=2; max % error=100
synthetic window_count: max absolute error=2; max % error=100
# Real per-class/per-quantity values are N/A (N=0).
# exit 0; default gate permits explicitly reported messy mismatches.

# Final comparison command after source changes:
.\.venv312\Scripts\python.exe benchmark/compare_step8.py
{"before_mismatches":15,"configured_errors":0,"configured_mismatches":0,"raw_after_mismatches":10,"raw_clean_gate":true,"raw_execution_failures":0,"raw_regressions":[],"real_count":0}
# exit 0
```

The comparison command ran earlier with the same summary before the closure fix;
the final run supersedes it. Raw defaults improve the five duplicate-wall cases;
five unmapped and five default-preserved double-line cases remain mismatches.
The separate configured experiment supplies LAYER_1/2/3/4 semantics and selects
double-line WALL policy, yielding zero mismatches. This is not raw accuracy or
evidence of an AI inferring those semantics. All five unitless plans still need
unit confirmation. Matching tolerances/annotations are unchanged. Per-case
before/raw/configured results, including failures and hashes, are retained.

## Frontend evidence

From frontend:

```text
# Tests first, before new component existed:
node scripts/test_step8_validation.cjs
# exit 1: Cannot find module '../src/components/ValidationPanel.tsx'

# After implementation:
node scripts/test_step8_validation.cjs
PASS: saved layer/policy controls, advisory-only stale status and per-element flag badges render.
node scripts/test_boq_workspace.cjs
PASS: real BOQ config/template controls and exact stored-version quantity/rate/totals render.
node scripts/test_step4.cjs
PASS: measurement units/provenance, Rule match score, INSERT child, circle, arc and upright text server rendering.
node scripts/test_viewer_controls.cjs
PASS: accessible zoom/fit/theme controls, quiet defaults, selected-label priority and collision-free dense labels.
node scripts/test_viewer_transform.cjs
PASS: rendered CAD origin stays in viewport; offset bounds reflect correctly; zoom keeps the viewport centre.
node scripts/test_upload_usability.cjs
PASS: upload form grows without clipping, explicit upload/name controls, file validation and always-visible drawing actions.

# Final run after reset-warning wording update:
node scripts/test_step8_validation.cjs
PASS: saved layer/policy controls, advisory-only stale status and per-element flag badges render.
npm run build
> tsc -b && vite build
vite v5.4.21 building for production...
1643 modules transformed.
dist/index.html                   0.49 kB | gzip: 0.33 kB
dist/assets/index-2hr2_OyM.css   27.60 kB | gzip: 5.58 kB
dist/assets/index-1MneUstL.js   326.16 kB | gzip: 101.22 kB
built in 4.00s
```

Build exit 0, zero TypeScript errors. Earlier UI build 3.35s and six-check/build
run 3.41s also passed; final build above supersedes them. Render checks use real
components, not API/hook mocks. No browser interaction is claimed from these.
Read-only `git diff --check` exited 0; only LF/CRLF conversion warnings for the
two regenerated CSVs. No Git writes by the agent.

## Remaining gates

| Acceptance | Evidence/status |
| --- | --- |
| Duplicate/overlap cleanup, explicit physical snapping | PASS: independent geometry tests in four units, source retention, closure guard |
| Parallel thickness ambiguity and user policy | PASS: unique pair extraction and ambiguous candidates preserved |
| Room text association without quantity change | PASS: metadata/source test, unchanged 16 m2 area |
| Saved custom mapping and reset semantics | PASS synchronously with fresh sessions and known 16 m perimeter |
| Persisted advisory flags never change quantities | PASS synchronously and in the user-run HTTP persistence/purity test |
| SQLite legacy upgrade/idempotence | PASS: minimal legacy and full Step 6 disposable schema tests |
| Benchmark rerun/improvements/regressions | PASS: raw 15→10 mismatches, clean gate retained, zero execution errors/regressions; configured run separately labelled |
| Frontend build and controls | PASS: six Node checks and zero-TypeScript-error build |
| Post-change full pytest and real HTTP endpoints | PASS: user terminal, 6 HTTP passed in 1.61s; 237 full-suite passed in 33.67s |
| Browser mapping reload, badges, reprocess and quantities | User confirmed the final mapping reload, reset/stale and advisory-purity checklist; no agent browser run |
| Real-world performance | Not evaluated; Real N=0 |

Run from backend and paste output:

```powershell
.\.venv312\Scripts\python.exe -m pytest tests/test_step8_http.py -q
.\.venv312\Scripts\python.exe -m pytest
```

User subsequently supplied both command outputs from backend under Python 3.12.10:

```text
.\.venv312\Scripts\python.exe -m pytest tests/test_step8_http.py -q
6 passed, 1 warning in 1.61s
.\.venv312\Scripts\python.exe -m pytest
237 passed, 1 warning in 33.67s
```

237 collected; zero failures and zero xfails. All Step 8 geometry, persistence,
advisory, upgrade and HTTP tests and all earlier regression guards passed. The
warning is the existing Starlette TestClient/httpx deprecation. These are user-run
results, not agent sandbox execution. No rerun needed without source changes.

Browser checklist is in docs/STEP8_VALIDATION.md. Step 8 is implemented, not yet
DONE/merged/tagged. Do not start Step 9 until remaining acceptance evidence is
recorded. Execution was interrupted by local environment disconnection after
the 142-pass/one-historical-guard-failure checkpoint. Resumed on the same branch
and verified saved files before continuing; no lost work or unmeasured pass claimed.

## Files changed

```text
.gitattributes (new)
backend/app/main.py
backend/app/models/models.py
backend/app/routers/drawings.py
backend/app/routers/validation.py (new)
backend/app/schema_upgrade.py
backend/app/schemas/validation.py (new)
backend/app/services/cad_engine/cleanup.py (new)
backend/app/services/cad_engine/detector.py
backend/app/services/drawing_processing.py (new)
backend/app/services/element_review.py
backend/app/services/validation.py (new)
backend/tests/test_benchmark.py
backend/tests/test_step8_geometry.py (new)
backend/tests/test_step8_http.py (new)
backend/tests/test_step8_validation.py (new)
backend/benchmark/evaluate.py
backend/benchmark/compare_step8.py (new)
backend/benchmark/step8_before.json (new)
backend/benchmark/step8_before_checkout_error.json (new)
backend/benchmark/step8_comparison.json (new)
backend/benchmark/step8_comparison.md (new)
backend/benchmark/step8_configured.json (new)
backend/benchmark/report.md
backend/benchmark/results.json
backend/benchmark/element_metrics.csv
backend/benchmark/quantity_errors.csv
backend/benchmark/generated/*/plan.dxf and ground_truth.json (80 byte restorations to recorded hashes; no reference edits)
frontend/src/api.ts
frontend/src/types.ts
frontend/src/components/ElementTable.tsx
frontend/src/components/ValidationPanel.tsx (new)
frontend/src/pages/DrawingDetail.tsx
frontend/src/pages/Verification.tsx
frontend/scripts/test_step8_validation.cjs (new)
docs/STEP8_VALIDATION.md (new)
docs/SQLITE_UPGRADE.md
docs/PLAN.md
docs/reports/step8.md (new)
PROJECT_STATUS.md
```

Exclude preexisting tracked Python 3.14 bytecode and all database/runtime artifacts.
Suggested commit after final green checks:
`Step 8: add audited geometry cleanup, layer mappings and advisory validation`.

## Final user confirmation

User replied "done" to the final browser checklist: mapping save/reload,
reprocessing review reset/BOQ stale state, and rechecking flags without changing
quantities/reviews. This is user-reported confirmation, not an agent-observed
browser transcript. More detailed browser/error-path evidence was not supplied.

Read-only Git observation: feat/validation, source commit
`a7e2b78 Step 8: add audited geometry cleanup, layer mappings and advisory validation`.
Only the four confirmation/evidence docs and preexisting tracked bytecode were
modified before this update. No Git writes by agent. Step 8 ready for user
merge/tag; no merge or tag is claimed. Step 9 has not started. Existing limits
(ten raw benchmark mismatches requiring interpretation, Real N=0) remain recorded.
