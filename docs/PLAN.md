# CAD2BOQ completion plan

Prepared 2026-12-08. Scope: Steps 3â€“9 of CODEX_PROMPTS.md. Step 10 is excluded.
This is a plan, not a claim that any planned feature has shipped.

## Phase 0: original observations (historical)

Read in order: AGENTS.md, PROJECT_STATUS.md, CODEX_PROMPTS.md,
docs/DATASET_AND_VIVA.md, backend/tests/test_known_defects.py.

Command in backend: `python --version`, then `python -m pytest`.
Actual output: Python 3.14.3; **31 passed, 11 xfailed in 11.03s**.
The tests use the temporary database and upload directories from conftest.py.
No application server was started and no production database operation was requested.

Blocking setup issues before Step 3:

- Required Python is 3.12; the current interpreter and backend/venv are 3.14.3.
  The Windows `py` launcher cannot be executed. A working Python 3.12 executable
  must be located or supplied, then an isolated environment created and baseline rerun.
- Current branch is `master`, with only `1aeef30 Initial commit`; there is no
  established committed Step 2 baseline. Step 2 source changes, tests, instructions,
  and docs are uncommitted/untracked. The working tree also reports an already
  modified backend/cad2boq.db and tracked bytecode. Do not discard or blindly stage
  these files. Establish a reviewed baseline commit excluding database/runtime
  artifacts, then establish main before creating fix/verification-gate.

Current status: setup resolved using Python 3.12.10 in backend/.venv312.
The user performs all Git writes; the agent edits/tests the working tree only.
Step 3 and Step 4 are merged/tagged (step3-verification-gate and
step4-units-detection); their evidence and browser limitations remain in their
step reports. Step 5 is implemented on feat/auth-safety: 32 focused tests pass,
user HTTP evidence proved strict XPASS for D13/D14/D15 before marker removal,
and npm build passes. User final full suite including viewer controls: 103 passed, 1 warning in 22.13s,
zero xfails (2026-12-10). User isolated HTTP smoke also passed; browser
auth checks are user-confirmed; blank-viewer transform corrected with a failing
then passing regression test. DB-backed viewer controls, quiet labels and dark mode are implemented;
the user reports the restarted local viewer is working. Upload layout and visible
rename/upload actions are now corrected with frontend guards/build passing; manual
the user confirms the latest upload/rename flow works. Step 5 is merged/tagged step5-auth-safety;
see docs/reports/step5.md. Step 6 is ready for review on feat/benchmark: 113 passed in the user full suite; 40 synthetic drawings evaluated, 20 clean cases meet quantity tolerance, 15 messy mismatches retained, Real N=0. See docs/reports/step6.md. Steps 7-9 remain unstarted. The original observations
above are retained as history, not as the current environment status.

## Common execution and acceptance rules

For every step: start its named branch from main; run and report pytest; add
tests first with independently hand-calculated expectations; demonstrate new tests
fail for the intended reason; implement backend; run full pytest; implement frontend;
run `npm run build`; exercise endpoints against a live server configured with a
temporary DB/uploads; provide an actual browser checklist and distinguish untested
browser behavior from observed behavior. Never start the server against cad2boq.db.

Remove only the repaired defect's xfail marker. Setup changes to old tests may
verify and explicitly generate BOQ; preserve expected values unless a documented
geometry correction requires a change. Commit small green slices with the required
Step N message, record dependencies with installed versions and reasons, and write
docs/reports/stepN.md with commands, actual output, and every unmet criterion.
Update PROJECT_STATUS.md last. Merge/tag only after the applicable acceptance
gates pass. Stop with READY FOR REVIEW: Step N and await continue.

## Step 3 â€” Verification gate and audit

- Branch: fix/verification-gate. Tag: step3-verification-gate.
- Goal: fix D05, D06, D09, D12; authoritative backend review gate, pure BOQ reads,
  explicit generation, stale state, recalculation, and attributable edit audit.
- Expected files: backend/app/models/models.py, schemas/schemas.py,
  routers/boq.py, routers/elements.py, routers/drawings.py,
  services/boq_engine/rules.py, an element/BOQ workflow service if needed;
  frontend/src/api.ts, types.ts, pages/BOQView.tsx and the existing element-edit UI;
  tests/conftest.py, test_known_defects.py, test_core_regression.py,
  new test_verification_gate.py; dependency/status/report docs.
- Tests first: pending BOQ/export return 409 with top-level pending_element_ids;
  rejected elements excluded; accepted/modified included; edit records before/after
  and actor and recalculates a 9 m wall at 3.5 m height and 0.23 m thickness to
  7.245 m3; type-only changes also recalculate; GET preserves stored rows;
  verify/reject/edit mark stale; generation clears stale; export never silently
  regenerates; stale export blocked; status and audit survive fresh requests.
- Risks: existing reads depend on auto-generation; SQLite needs a migration strategy
  for boq_stale; stale export policy is underspecified; edit UI is required by the
  acceptance flow even though not separately enumerated.
- Exact gate: full pytest green with D05/D06/D09/D12 unmarked and remaining seven
  defect xfails retained; frontend build has zero TS errors; live upload/process,
  pending 409, verify, generate, edit, stale, regenerate, export flow proven;
  report records actual browser verification or its outstanding status.

## Step 4 â€” Units, detection and viewer

- Branch: fix/units-detection. Tag: step4-units-detection.
- Goal: D07/D08/D10/D11 and F1â€“F5, preserving unrelated detection behavior.
- Expected files: parser.py, detector.py, drawings router, schemas/models as needed,
  SVGViewer.tsx, ConfidenceBadge.tsx, ElementTable.tsx, DrawingDetail.tsx,
  Verification.tsx, api.ts/types.ts, sample generator, DXF fixtures and unit/viewer tests.
- Tests: unknown units retain walls and warn; unit selection persists and resets
  review; mm/cm/m/ft give 20.7 m3 and 36 m2 on the specified fixture;
  metre room derivation; transformed block bounds, sampled curves/text;
  leaf+arc counts one door, separated symbols remain distinct; position of demo door.
- Risks: touching bounding boxes can merge separate openings; block transforms,
  arcs, and wall closures require independent geometry expectations. Unknown units
  must remain visibly provisional and prevent final approval until confirmed.
- Exact gate: four markers removed, all tests green (three remaining defect xfails),
  npm build green; live unit selection works; browser unit banner/block rendering;
  all displayed measurements have their actual units, provenance, and Rule match score.

## Step 5 â€” Auth, CORS and demo isolation

- Branch: feat/auth-safety. Tag: step5-auth-safety.
- Goal: D13/D14/D15; persistent users and ownership, configured CORS, safe demo.
- Expected files: user models, auth service/router/dependencies, config/main,
  all protected routers, demo seeding, schemas, frontend auth pages/context/API,
  tests/conftest.py, auth/isolation tests, requirements and dependency docs.
- Tests: registration/login, password hashing, invalid/expired token, anonymous 401,
  cross-user GET/PATCH/DELETE/generate/export 404, CORS allow/reject, demo reset
  preserves ordinary users and drawings; production default secret rejected.
- Risks: migrating existing ownership, shared demo privacy, token storage exposure,
  old D13 test uses a client that will become authenticated.
- Exact gate: final three markers removed, full suite green with zero known-defect
  xfails, npm build green; live two-user isolation and Try demo flow; browser refresh
  and logout work. Update D13 setup to explicitly use an anonymous request.

## Step 6 â€” Benchmark

- Branch: feat/benchmark. Tag: step6-benchmark.
- Goal: reproducible 40-plan synthetic evaluation and honest real-data intake.
- Expected files: backend/benchmark/generate_benchmark.py, evaluate.py,
  manifest.csv, generated fixtures/ground truth, real/README.md, report.md,
  benchmark tests, DATASET_AND_VIVA.md.
- Tests: fixed-seed reproducibility, checksums, source-group split isolation,
  independent expected geometry, one-to-one element matching, known TP/FP/FN,
  zero-reference percentage handling, per-drawing failure retention.
- Risks: counts alone cannot establish precision/recall; real drawings require
  permission and independent annotations; double-line/duplicate cases precede Step 8.
- Exact gate: evaluate.py runs end-to-end; zero quantity error within declared
  floating-point tolerance on clean geometry; per-class and per-quantity results,
  synthetic/real separation and failures listed. If no real data is supplied, report
  real N=0 and real performance not evaluated; do not manufacture real evidence.

## Step 7 â€” Rules, rates and immutable BOQ versions

- Branch: feat/rules-cost. Tag: step7-rules-cost.
- Implementation checkpoint: remaining Step 7 code/UI implemented in working tree;
  final focused tests/build and user full pytest (216 passed, 1 warning in 35.64s)
  recorded in docs/reports/step7.md. Browser checklist confirmed by user; source
  commit 1cf8dbd observed read-only. Ready for user merge/tag; no merge claimed.
  Usage, formulas, rounding and geometry limits: docs/STEP7_RULES_COST.md.
- Goal: auditable configurable mappings, openings, cost, versions and diff.
- Expected files: BOQ models/schemas, rules and calculation services, rules/rates/
  version routers, exporter, BOQ/rules/version frontend, new rules/cost/version tests,
  requirements and dependency docs.
- Tests: reject AST attribute/call/import injection, invalid dimensions/units,
  multiple BOQ outputs per wall, hand-calculated opening deduction and net faces,
  decimal rate multiplication/rounding, zero rate, subtotals/contingency,
  snapshot immutability/diff, Excel equals selected stored version.
- Risks: opening-to-wall association, overlap deductions, one-calculation-per-element
  schema, safe formula language, historical rate mutation, ambiguous matching rules.
- Exact gate: injection/cost/diff/Excel tests and full pytest/build green; live saved
  templates/rates/version selection persist after reload; SAMPLE RATES label and
  source/date visible. No unsupported compliance claims about default rules.

## Step 8 â€” Geometry cleanup, advisory validation and layer mapping

- Branch: feat/validation. Tag: step8-validation.
- Implementation checkpoint (2026-12-11): cleanup/mappings/advisory pipeline and
  UI implemented. Focused tests, frontend build and before/after benchmark are
  measured in docs/reports/step8.md. User HTTP/full-suite results: 6 passed in
  1.61s / 237 passed in 33.67s, each with one existing warning. Browser acceptance
  is confirmed by user for mapping reload, review reset/staleness and advisory
  purity. Source commit a7e2b78 observed read-only; ready for user merge/tag.
  No Step 9 implementation started.
- Goal: deterministic cleanup, persisted mappings and advisory flags.
- Expected files: cad_engine cleanup/detection/label services, validation service,
  mapping/flag models and endpoints, viewer/detail/verification UI, geometry and
  validation tests, regenerated benchmark/report.
- Tests: duplicate walls do not double quantities; overlap union and endpoint snapping
  with explicit tolerances; parallel lines/thickness ambiguity; room text association;
  persisted custom mapping; before/after flags leave quantity values unchanged.
- Risks: cleanup can destroy legitimate geometry; topology, junctions and centreline
  conventions need declared policies. Reprocessing invalidates review and current BOQ.
- Exact gate: messy fixture yields independently known wall length after mapping;
  advisory flags listed without modifying quantities; full pytest/build green;
  live mapping persists and benchmark rerun reports improvements and regressions.

## Step 9 - Local SQLite release (revised 2026-12-11)

- Deliberate scope change: NO Docker, NO PostgreSQL, NO Alembic. See DECISIONS.md.
  SQLAlchemy leaves a later PostgreSQL move possible; it is untested.
- Git writes stay with the user. Deliver and stop after each slice.
- Slice 1: ReportLab selected stored-version PDF, matching stored/Excel numbers,
  pending/stale 409 gates, project/version/date, SAMPLE RATES and cost summary.
  Implemented; user HTTP suite: 12 passed in 3.26s; full backend suite: 246 passed
  in 37.39s, one existing warning each. Frontend build green. Browser download
  confirmation remains outstanding. Evidence: reports/step9.md.
- Slice 2 (not started): Windows start.bat/setup README, execute documented commands.
- Slice 3 (not started): live temp-DB scripts/e2e.py, auth/upload/process/review/
  generation/rates/Excel/PDF with independent numerical assertions.
- Slice 4 (not started): exact viva/Try demo path, honest limitations, final ledger/
  plan reconciliation and fresh benchmark report with actual measurements.
- Retain the existing SQLite schema upgrade path. No PostgreSQL parity, Alembic
  migration or container gate belongs to this revised release.

## Corrections and clarifications to CODEX_PROMPTS.md

1. Step 3 GET must remain pure even when stale. POST generates after review; pending
   BOQ/export use top-level JSONResponse fields rather than nesting everything under
   HTTPException.detail. Block stale final exports; do not regenerate on reads.
2. Existing tests need explicit generation in setup as well as verify_all. D12 must
   first create a BOQ to test read purity; D11 must continue failing on duplicate
   counts rather than accidentally xfail because the new review gate returns 409.
3. Step 3 adding a schema field requires migration support before Step 9. Use a
   minimal documented, tested upgrade path now; no schema change to cad2boq.db in
   this session. Retain the SQLite upgrade path; Alembic is excluded by the revised Step 9 scope.
4. Step 4 assumes metres for unknown units. This is provisional, not a detected fact;
   require unit confirmation for finalized outputs and expose assumption provenance.
5. Step 5 D13 must explicitly remove test-client authentication. Try demo must not
   expose unrelated private data; explain shared-demo behavior in docs.
6. Step 6 P/R/F1 needs element geometry and matching rules, not only expected counts.
   Use one-to-one geometric matching with documented thresholds, independent of
   production detection. Keep unsupported messy cases visible until Step 8.
7. Exact zero geometry error needs numeric tolerances and explicit rounding, especially
   feet conversion and rotations. Counts remain exact; publish raw and rounded errors.
8. Real benchmark acquisition is external work. Do not say real-data gate passed
   without real files, permissions and checked annotations. Correct broad public-
   dataset claims to describe only investigated sources, not all possible datasets.
9. Step 7 is large: separate safe rule storage/evaluation, quantity formulas/opening
   association, costing, snapshots/diff and UI into independently tested commits.
   Restrict formula AST before simpleeval; the package name alone is not a sandbox.
10. Step 8 cleanup is quantity-affecting preprocessing; advisory validation must be a
    separate read-only stage. Define double-line wall policy before implementing it.
11. Persist job progress with FastAPI BackgroundTasks, not Celery/Redis; record this
    deliberate Windows-friendly deviation in docs/DECISIONS.md when implemented.
    BackgroundTasks is not a durable external queue; document restart limitations.
12. Review-checkpoint instruction overrides the older file's merge wording only where
    explicitly authorized: do not claim browser checks passed without executing them.
    All merge gates remain measured, and each step ends awaiting user review.
