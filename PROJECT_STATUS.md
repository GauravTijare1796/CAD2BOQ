# CAD2BOQ â€” status ledger (update after every step)

Environment: Python 3.12, pytest. Run `cd backend && python -m pytest`.

| Step | Scope | Status | Test result when finished |
|------|-------|--------|---------------------------|
| 1 | Safety-net tests (16 passing + 16 xfail defects D01-D16) | DONE | 16 passed, 16 xfailed |
| 2 | Upload hardening D01 D02 D03 D04 D16 | DONE (tag step2-upload) | 31 passed, 11 xfailed |
| 3 | Verification gate + audit: D05 D06 D09 D12 | DONE (user: tag step3-verification-gate) | 46 passed, 7 xfailed |
| 4 | Units, detection, viewer: D07 D08 D10 D11 + F1-F5 | MERGED (tag step4-units-detection; report limits retained) | 71 passed, 3 xfailed (user terminal) |
| 5 | Auth, CORS, demo reset: D13 D14 D15 | MERGED (user: tag step5-auth-safety) | 103 passed, zero xfails (user terminal; viewer follow-up included) |
| 6 | Benchmark + evaluation script | READY FOR REVIEW; synthetic gate met, real-data gate unmet | 113 passed, 1 warning in 29.21s (user terminal) |
| 7 | Rules engine, rate table, cost, BOQ versions | MERGED (read-only observation: user merge 1a53c77) | 216 passed, 1 warning in 35.64s (user terminal); 5 Node checks/build green |
| 8 | Validation report, layer-mapping UI, geometry cleanup | READY FOR MERGE; user browser confirmation received | 237 passed, 1 warning in 33.67s (user); 6 Node checks/build green |
| 9 | Local SQLite release: PDF, Windows setup, e2e, docs (no Docker/PostgreSQL/Alembic) | Slice 1 automated checks green; browser download confirmation pending | User: 246 passed, 1 warning in 37.39s; frontend build green |
| 10 | Optional: DWG (ODA), LightGBM layer classifier, image spike | TODO | |

Cut order if time runs out (cut from the END): 10 -> PDF export -> classifier. Steps 1-8 are a defensible product.

Remaining known-defect xfail markers: none. All 16 guards pass in the user full suite.
F1-F5 implemented in Step 4: units/provenance labels, rendered CAD symbols,
Rule match score, demo door position. Browser acceptance remains unverified.

## RESUME â€” Step 3 review checkpoint (2026-12-08)

- Implementation complete in working tree. Latest Python 3.12 run: **46 passed,
  7 xfailed, 1 warning in 22.19s**. Final npm build passed, zero TypeScript errors.
- D05/D06/D09/D12 fixed; their markers removed only after strict XPASS. Detection
  and calculation formulas and existing expected values remain unchanged.
- Actual isolated HTTP flow and Excel quantities verified. Actual browser review,
  edit, stale export-disable, regeneration and refresh persistence verified before
  interruption. Browser file-save completion remains unverified; reviewer should
  export/open the workbook manually before merge.
- Resumed smoke process was stopped by automatic review for untrusted telemetry
  with an unseen payload. No retry or bypass after rejection. Restored browser
  subsequently timed out. See report for exact evidence and limitations.
- Temporary Vite config removed; review Vite stopped; generated TS build caches ignored.
- No new dependencies; no production database opened by this agent.
- ALL Git writes are user-managed. Suggested commits and exact file lists are in
  docs/reports/step3.md. Exclude tracked Python 3.14 bytecode changes from commits.
- Last read-only root branch observation was main; verify root/branch in your terminal
  before committing. Agent did not run checkout/branch/commit/merge/tag.
- Next: user reviews Step 3 and performs manual download/Git operations, then replies
  continue to authorize Step 4. No Step 4 implementation has started.

READY FOR REVIEW: Step 3.


## Historical Step 4 review checkpoint (2026-12-09)

- Branch confirmed read-only as fix/units-detection on resumption. Earlier branch
  observations changed to main and triggered editing pauses. All Git writes remain
  user-managed; none were run by the agent.
- Step 3 merged/tagged per user. Step 4 D07/D08/D10/D11 markers removed only after
  user-supplied strict XPASS output. Only D13/D14/D15 remain marked.
- User full-suite evidence for the preceding revision: 69 passed, 3 xfailed,
  1 warning in 8.77s. Full pytest must not be rerun in the agent sandbox: Windows
  asyncio socketpair initialization blocks there. Final review then restored
  preexisting polyline opening-width extraction with two additional guards.
- Final focused result: 21 passed, 1 warning in 0.83s. User final full-suite
  evidence: 74 collected; 71 passed, 3 xfailed, 1 warning in 10.79s under Python
  3.12.10. Only D13/D14/D15 remain expected failures; no unexpected failures.
- Final npm build passed: zero TypeScript errors; component server-render checks
  passed for units/provenance, rule score, INSERT children, curves and upright text.
- Disposable-DB synchronous tests cover persisted unit choice, review/edit reset,
  stale/final-output gates, fresh-session persistence and idempotent schema upgrade.
- No server was started, cad2boq.db was not opened, no external endpoint was
  contacted, and no dependencies were added by the agent in Step 4.
- User reports the local flow is working ("all good") after receiving both launch
  commands. Detailed live HTTP/browser checks remain unverified without a transcript
  or individual checklist results. Manual isolated smoke
  command, review Vite configuration, checklist, exact results, changed source files
  and suggested commits are in docs/reports/step4.md.
- Exclude tracked Python 3.14 __pycache__ artifacts from source commits; runtime
  cleanup remains user-managed. No Step 5 work has started.

READY FOR REVIEW: Step 4 - live/browser gates outstanding.


## RESUME - Step 5 review checkpoint (2026-12-09)

- Branch confirmed read-only as feat/auth-safety. Step 4 merge/tag observed with
  read-only Git. No Git write commands run; no Step 6 work started.
- Persistent users, Argon2id hashes, HS256 JWT expiry/claims, authenticated ownership
  for drawing/element/BOQ/export routes, authenticated audit actors and configured
  CORS implemented. Production rejects a default/short secret when DEBUG=false.
- Public Try demo is a clearly labelled shared account. Reset is restricted to its
  marked sample; private users/drawings are preserved. No table drops in demo code.
- SQLite upgrade retains existing drawings with unclaimed NULL ownership, hidden
  from all accounts. No automatic claim by the first registrant or demo user.
- User installed PyJWT 2.10.1 and argon2-cffi 23.1.0. Requirements and dependency
  documentation updated. No agent tool contacted an external endpoint.
- Baseline focused suite: 21 passed in 0.75s. Final focused suite: 26 passed,
  1 warning in 1.23s. User HTTP/known-defect run: 29 passed, 3 strict XPASS failures,
  1 warning in 13.23s. Only D13/D14/D15 failed, so only their markers were removed.
- User final full-suite output received 2026-12-10: 95 collected; 95 passed,
  1 warning in 40.21s under Python 3.12.10. Zero failures and zero xfails.
  Do not rerun the full suite in the sandbox: asyncio socketpair initialization
  blocks there. The existing Starlette TestClient/httpx warning remains.
- Final frontend build passed with zero TypeScript errors (3.89s); inherited
  component render checks passed. Login/register, refresh restoration, guarded
  routes, local token logout, matching-session 401 handling and shared-demo UI built.
- Agent started no application server and did not open/migrate cad2boq.db. User
  supplied a passing isolated HTTP smoke transcript on 2026-12-10: anonymous 401,
  cross-user 404s, safe demo reset, unit/review reset and 20.7 m3 / 36 m2 assertions.
  --serve left drawing 4 for browser review; no process exit claimed. Browser
  refresh/logout/registration confirmation remains pending. Commands, evidence, file lists,
  migration/session limits and suggested commit messages are in docs/reports/step5.md.
- Exclude preexisting tracked Python 3.14 bytecode, database/runtime files and actual
  secrets from commits. Git remains user-managed.

READY FOR REVIEW: Step 5 - browser confirmation outstanding.


### Step 5 browser follow-up — 2026-12-10

- User confirms the four listed auth/browser checks work (refresh, Bob isolation,
  logout persistence, demo reset preserving Alice), then reports a blank visual.
- Diagnosed SVG reflection order moving geometry outside the viewport. Added a
  real-render transform regression: it first failed ([0,-100] versus [0,100]),
  then passed after correcting centre/flip/restore order. Offset bounds and zoom
  centre are also checked. No backend/auth/quantity changes in this follow-up.
- Both Node regression checks pass; npm build passes with zero TypeScript errors,
  1641 modules transformed, 11.72s. Backend 95-pass evidence remains unchanged.
- Post-fix drawing visibility needs browser refresh/user confirmation. New guard:
  frontend/scripts/test_viewer_transform.cjs. Details in docs/reports/step5.md.
- No Git writes or production DB/server operations performed by the agent.


### Step 5 viewer controls follow-up - 2026-12-10

- User requested overlap reduction, +/- zoom and dark mode. Viewer now has a
  separate toolbar, zoom percentage, Fit drawing, selected/all/off label modes,
  optional CAD text, dotted grid, dark/light viewer theme and selected details.
  Legend/details no longer cover geometry. Generated IDs avoid label collisions.
- Pointer deltas convert to SVG units; badges/strokes retain screen size. Display
  preferences, zoom and pan save to owner-scoped DB settings with serialized,
  debounced requests and saved/error feedback. No quantity or review-state changes.
- Tests first: missing-control Node assertion failed; 6 backend guards failed
  before schema/route implementation. Final focused run: 32 passed in 1.63s.
- User full suite: 103 passed, 1 warning in 22.13s, zero xfails. This supersedes the
  95-test revision. Three Node checks pass; final npm build passes with zero TS
  errors (3.81s). Exact commands/evidence are in docs/reports/step5.md.
- Restart the isolated smoke backend for the new field/route, sign in again, then
  check controls/theme and refresh after View saved. Newest UI browser confirmation
  remains outstanding. Previous auth browser and live HTTP evidence retained.
- The report was restored with explicit UTF-8 after a Windows encoding save error;
  source/test results were unaffected. No new dependencies, Git writes, server
  starts, external calls or production DB operations by the agent. No Step 6 work.


### Step 5 final user confirmation - 2026-12-10

- After resolving the occupied review port, user reports "done works properly".
  Local review works per user; individual newest-control outcomes were not
  separately supplied or agent-observed. Earlier auth browser confirmation and
  live HTTP transcript retained. Full suite remains 103 passed, zero xfails.
- Step 5 ready for user review/commit/merge/tag. Git remains user-managed.
  No Step 6 work started.

READY FOR REVIEW: Step 5.


### Step 5 upload/rename usability follow-up - 2026-12-10

- User screenshot showed clipped name/submit controls on Upload Drawing. Removed
  constrained full-height/centred flex layout, reduced selected-file space and
  exposed Upload & continue plus name/picker/change/remove controls.
- Uploaded confirmation supports Save name and Start analysis (saves draft name
  first). Dashboard Rename/Delete are always-visible text controls; Save/Cancel,
  loading and failure states work through existing DB-backed APIs. Added horizontal
  table scrolling and min-w-0 main content. Private-user sample entry uses demo
  switching. Removed duplicate reset control and relabelled the processed count.
- New Node guard first failed the clipping assertion, then passed. All four Node
  upload/viewer checks pass; npm build passes with zero TS errors in 6.24s.
  Backend unchanged; preceding user 103-pass result retained, not rerun here.
- Latest upload/rename browser interactions need user confirmation after refresh.
  Changed files, exact commands/results and suggested commit are in step5.md.
  No dependencies, Git writes, servers, external calls or production DB operations
  added by the agent. No Step 6 work started.

READY FOR REVIEW: Step 5 - latest upload/rename UI confirmation outstanding.


### Step 5 upload/rename confirmation - 2026-12-10

- User reports "done works properly" after the latest upload/rename refresh check.
  This is user-reported UI evidence; individual error-path results were not supplied.
- Step 5 ready for user review/commit/merge. Latest measured results retained:
  user backend 103 passed, zero xfails; four Node UI checks and npm build green.
- No Git writes by the agent; no Step 6 work started.

READY FOR REVIEW: Step 5.

## Step 6 review checkpoint (2026-12-10)

- Branch feat/benchmark confirmed read-only. User handles all Git writes.
- Tests first: eight initial benchmark tests failed before implementation;
  unregistered-real-file guard also demonstrated failure before its fix.
- Final focused suite: 42 passed, 1 warning in 16.60s. User full suite:
  113 passed, 1 warning in 29.21s, no xfails.
- Saved deterministic seed-1729 corpus: 40 variants of five base layouts,
  source-group-isolated splits, independent geometry/formulas and checksums.
- Actual before-correction evaluation: 20 clean cases meet quantity tolerance,
  five unitless cases remain provisional, 15 messy mismatches retained,
  zero execution errors. Default evaluator exit 0; strict-all exit 1 exposes
  remaining mismatches. Production detection/calculation unchanged.
- Real N=0: real-world performance not evaluated; permissioned acquisition and
  independent annotation remain unmet. Intake instructions supplied.
- No external endpoint, server or production database used. No frontend changes.
- Evidence/files/commands and limitations: docs/reports/step6.md;
  measured per-case output: backend/benchmark/report.md and accompanying CSV/JSON.
- READY FOR REVIEW: Step 6. Step 7 not started. Do not stage preexisting tracked
  Python 3.14 bytecode. Suggested commit:
  Step 6: add reproducible geometry benchmark and evaluation

### Working-tree check - 2026-12-10

- Read-only review found partial Step 7 work: models.py plus new costing schemas,
  formula/version/opening services and test_rules_cost.py. Step 7 is INCOMPLETE.
- Command (backend): `.\.venv312\Scripts\python.exe -m pytest tests/test_rules_cost.py -q`
  returned `1 failed, 13 passed, 1 warning in 0.67s`. Failure:
  `ModuleNotFoundError: No module named 'app.routers.costing'`.
- Full command `.\.venv312\Scripts\python.exe -m pytest` collected 127 items,
  then stalled at tests/test_auth_http.py in the previously documented sandbox
  condition; interrupted. No complete full-suite result obtained.
- New model columns lack corresponding existing-SQLite upgrades. simpleeval is
  installed locally (formula guards passed) but absent from requirements.txt.
- Step 7 acceptance criteria NOT MET. No implementation fixes, Git writes,
  frontend changes, server starts or production database operations in this check.

## Step 7 slice 1 checkpoint — 2026-12-10

- Resumed on feat/rules-cost (read-only verification); Git writes remain user-managed.
- Existing requirements.txt pin simpleeval==1.0.3 matches installed version under
  Python 3.12.10. Corrected dependency reason: application AST restrictions and
  dimension checks precede evaluation; simpleeval alone is not a security boundary.
- Narrow command (backend): `.\.venv312\Scripts\python.exe -m pytest tests/test_rules_cost.py -q`
  returned `14 passed, 1 warning in 0.35s`. Earlier missing-router failure did not
  reproduce; endpoint completeness is not established by this dependency slice.
- Fresh explicit-path Python 3.12 venv creation succeeded (exit 0). Its pip install
  of requirements.txt failed: `No matching distribution found for fastapi` (exit 1).
  Fresh-install reproducibility remains unverified. Exact commands and real output,
  including unsuccessful initial venv attempts, are in docs/reports/step7.md.
- User subsequently supplied full-suite evidence (backend):
  `.\.venv312\Scripts\python.exe -m pytest` returned
  `127 passed, 1 warning in 36.68s` under Python 3.12.10; zero failures/xfails.
  Existing Starlette TestClient/httpx warning remains. Not rerun in the sandbox.
- Slice 1 pin/reason criteria met; fresh-install proof outstanding. Remaining Step 7
  criteria unassessed. Stop before slice 2. No schema/router/frontend changes,
  Git writes, application server starts or production database access in this slice.
- Changed: docs/DEPENDENCIES.md, docs/reports/step7.md, PROJECT_STATUS.md.
  requirements.txt already had the correct pin. Exclude preexisting bytecode changes.
- Suggested commit: `Step 7: document pinned formula evaluator dependency`.

## Step 7 slice 2 checkpoint

- Branch feat/rules-cost confirmed read-only; slice 1 commit 3f2c5ac observed.
- Tests first against frozen Step 6 commit 8abc176 schema: 2 failed, 1 warning in
  2.08s (new-table nullability mismatch; missing boq_items.category).
- Fixed missing category migration; new tables now use model table definitions
  and idempotent index creation. Existing Step 7 column additions retained.
- Final backend command:
  `.\.venv312\Scripts\python.exe -m pytest tests/test_step7_schema_upgrade.py tests/test_rules_cost.py tests/test_auth_unit.py tests/test_viewer_preferences.py -q`
  returned `27 passed, 1 warning in 3.75s`. Existing Starlette warning retained.
- Both direct and startup-order upgrades preserve every legacy column value,
  expose all current model columns/nullability/indexes, allow new-table writes
  and reads, and preserve schema/data on repeat. Disposable SQLite files only.
- Slice 2 focused and full-suite acceptance met. User supplied post-change command
  (backend): `.\.venv312\Scripts\python.exe -m pytest`, with output
  `129 passed, 1 warning in 47.19s` under Python 3.12.10; zero failures/xfails.
  Existing Starlette warning retained. Full suite not rerun in the sandbox.
  Fresh-venv installation and other Step 7 gates remain outstanding.
- Changed: backend/app/schema_upgrade.py, backend/tests/test_step7_schema_upgrade.py,
  backend/tests/fixtures/step6_schema.sql, docs/SQLITE_UPGRADE.md,
  docs/reports/step7.md, PROJECT_STATUS.md. No Git writes, production DB access,
  application startup, calculation/detection changes or frontend work.
- Suggested commit: `Step 7: preserve legacy SQLite data during rules schema upgrade`.
- STOPPED before slice 3. Router/registration already exist in baseline; next slice
  should assess real endpoint persistence and coverage rather than recreate them.

## Step 7 slice 3 checkpoint

- feat/rules-cost confirmed read-only; slice 2 commit aa4d595 observed. Router and
  main.py registration already existed. No Git writes or registration rewrite.
- Tests first found default templates disappeared after request session close:
  `1 failed, 11 passed, 1 warning in 1.26s`. Fixed missing commit after seed-on-list.
- Final backend synchronous command:
  `.\.venv312\Scripts\python.exe -m pytest tests/test_costing_router.py tests/test_rules_cost.py tests/test_step7_schema_upgrade.py tests/test_auth_unit.py -q`
  returned `33 passed, 1 warning in 2.02s`. Real disposable SQLite sessions verify
  templates/config/versions/list/read/diff persistence, owner isolation and route
  registration/auth. No calculation/detection changes, stubs or mocks.
- HTTP command collected only: `.\.venv312\Scripts\python.exe -m pytest tests/test_costing_http.py --collect-only -q`
  returned `2 tests collected in 0.03s`. User subsequently ran from backend:
  `.\.venv312\Scripts\python.exe -m pytest tests/test_costing_http.py -q`
  => `2 passed, 1 warning in 0.69s`; `.\.venv312\Scripts\python.exe -m pytest`
  => `143 passed, 1 warning in 29.02s` (143 collected, Python 3.12.10).
  Zero failures/xfails; existing Starlette warning retained. User-run evidence,
  not a sandbox execution. Supersedes the 129-pass baseline for this slice.
- Slice 3 synchronous, HTTP and full-suite acceptance met; ready for user commit.
  No application startup, production DB access, dependencies or frontend work.
- Changed: backend/app/routers/costing.py, backend/tests/test_costing_router.py,
  backend/tests/test_costing_http.py, docs/reports/step7.md, PROJECT_STATUS.md.
- Suggested commit: `Step 7: persist seeded costing templates across requests`.
- STOPPED before remaining Step 7 slices. Fresh-venv install and overall Step 7
  gates remain outstanding; exact evidence/commands are in docs/reports/step7.md.

## Step 7 slice 4 — formula safety checkpoint

- Branch feat/rules-cost confirmed read-only; slice 3 commit 494c7b7 observed.
  User 143-pass full suite is baseline, not evidence for this change.
- Tests first: initial 7 failures included an incorrectly oversized complexity
  test. Corrected it before implementation: 6 failed, 20 passed, 1 warning in
  1.18s. Constant-zero division was accepted at creation and AST validation.
- Fixed by folding numeric-only subtrees in the AST/dimension walk and rejecting
  constant zero divisors. No dummy measurement evaluation; runtime variable
  denominators still checked with actual inputs. Existing injection guards pass.
- Backend final command:
  `.\.venv312\Scripts\python.exe -m pytest tests/test_formula_safety.py tests/test_rules_cost.py tests/test_costing_router.py -q`
  => `52 passed, 1 warning in 2.18s`. Disposable DB creation tests confirm 422 and
  zero persisted templates/rules; runtime measurements and dimension guards pass.
- HTTP collected only: `.\.venv312\Scripts\python.exe -m pytest tests/test_costing_http.py --collect-only -q`
  => `8 tests collected in 0.03s`. User subsequently supplied full-suite command
  (backend): `.\.venv312\Scripts\python.exe -m pytest` =>
  `175 passed, 1 warning in 29.68s` (175 collected, Python 3.12.10).
  All eight costing HTTP tests pass in that run; zero failures/xfails. No separate
  narrow HTTP timing supplied. Existing Starlette warning retained. User-run
  evidence, not a sandbox execution.
- Focused, HTTP and full-suite slice 4 acceptance met; ready for commit. Changed:
  backend/app/services/boq_engine/formulas.py, backend/tests/test_formula_safety.py,
  backend/tests/test_costing_http.py, docs/reports/step7.md, PROJECT_STATUS.md.
- Suggested commit: `Step 7: reject constant zero divisors in BOQ formulas`.
- No Git writes, production DB access, application startup, dependencies,
  frontend or opening/cost/version service changes. STOPPED before openings.
  Overall Step 7/fresh-install/browser gates remain outstanding.

## Step 7 combined completion checkpoint

- User requested the rest of Step 7 in one pass, replacing stop-after-each-slice.
  Stayed on feat/rules-cost; Git writes remain user-managed. No Step 8 work.
- Remaining rules/rates/config validation, explicit opening guards, Decimal costs,
  immutable snapshots/diff and selected-version Excel implemented. New BOQ UI
  persists templates, rates, manual items, contingency and version selections.
  SAMPLE RATES, source/date and assumptions are visible. UI displays stored
  decimal values; it does not measure geometry or calculate quantities/totals.
- Legacy generation now snapshots gross/uncosted results atomically. Current
  export uses its stored version with existing stale/review gates; explicit
  historical export remains available when current data is stale. Snapshot mode
  is explicit, never chosen from a user template name.
- Tests first found invalid saved inputs, duplicate/reserved keys, repeated-opening
  counts, absent historical export, missing legacy snapshots, large Decimal total
  failure, missing provenance diff, bulk-update bypass and delete/ID-reuse history
  exposure. Each was demonstrated failing before its fix; evidence in step7.md.
- SQLite no-update trigger installed for fresh and upgraded databases; ORM update
  guard retained. Drawing deletion removes snapshots before ID reuse. Disposable
  legacy upgrade remains idempotent. No production database opened.
- Final backend command:
  `.\.venv312\Scripts\python.exe -m pytest tests/test_step7_completion.py tests/test_step7_schema_upgrade.py tests/test_rules_cost.py tests/test_formula_safety.py tests/test_costing_router.py tests/test_auth_unit.py tests/test_units_detection_unit.py tests/test_viewer_preferences.py -q --tb=short`
  => `119 passed, 1 warning in 6.16s`. Existing Starlette warning retained.
- HTTP collection: `12 tests collected in 0.05s`. Full collection only:
  `.\.venv312\Scripts\python.exe -m pytest --collect-only -q | Select-Object -Last 3`
  => `216 tests collected in 0.22s`. Neither is HTTP/full execution evidence.
- Five frontend Node render checks PASS. `npm run build` exit 0, zero TypeScript
  errors, 1642 modules, built in 4.33s. Exact commands/output and all 22 changed
  source/test/doc paths: docs/reports/step7.md. Usage/limits and browser checklist:
  docs/STEP7_RULES_COST.md. Plan and SQLite upgrade documentation updated.
- User supplied post-completion backend command:
  `.\.venv312\Scripts\python.exe -m pytest` =>
  `216 passed, 1 warning in 35.64s` (216 collected, Python 3.12.10).
  All 12 costing HTTP tests and legacy regression/gate tests pass; zero failures
  or xfails. Existing Starlette warning retained. User-run evidence, not sandbox
  execution; supersedes the 175-pass baseline. Automated Step 7 gates are green.
- Live browser save/refresh/version/diff/download evidence remains PENDING.
  Overall Step 7 is NOT marked DONE until browser acceptance. Fresh-venv install
  proof also remains unverified from slice 1.
- No dependencies added, Git writes, application server starts or production DB
  access. Legacy detection/gross arithmetic unchanged; opening calculations are
  deterministic quantity-engine logic. Straight-wall association limit retained.
- Suggested commit after final green tests:
  `Step 7: complete audited rules, costing and immutable BOQ workspace`.

### Step 7 final confirmation

- User replied "done" to browser save/refresh, two-version comparison/refresh and
  older-version workbook matching checklist. User-reported confirmation only;
  no agent-observed browser transcript or error-path evidence claimed.
- Read-only Git: feat/rules-cost at source commit 1cf8dbd, message
  `Step 7: complete audited rules, costing and immutable BOQ workspace`.
  Before this documentation update only preexisting tracked bytecode was modified.
- Step 7 ready for user merge/tag. Automated evidence: user 216 passed, 1 warning
  in 35.64s; five Node checks and frontend build green. Fresh-venv installation
  remains unverified, as documented. No Git writes or merge/tag claims by agent.
- Updated confirmation docs: PROJECT_STATUS.md, docs/reports/step7.md, docs/PLAN.md.
  Step 8 has not started; next branch feat/validation after user Git operations.

## Step 8 implementation checkpoint — 2026-12-11

- User requested all of Step 8 in one pass. Branch feat/validation confirmed
  read-only before/after environment reconnection. Step 7 merge 1a53c77 observed.
  No Git writes by agent. No Step 9 work started.
- Implemented deterministic same-layer duplicate/overlap union, physical 10 mm
  endpoint snapping with closed-polyline closure protection, explicit double-line
  wall policy/thickness extraction and conservative ambiguity handling. Original
  handles/geometries/operations remain auditable. Room TEXT/MTEXT association is
  metadata-only. Quantity calculator/formulas remain unchanged.
- Persisted per-drawing layer mappings and advisory flags with owner-scoped
  endpoints and idempotent SQLite upgrade. Mapping/reprocessing resets reviews,
  element measurement edits/opening associations/current projection and makes BOQ
  stale; historical snapshots stay immutable. Advisory recheck changes no
  measurements/calculations/reviews/BOQ numbers. Edits/reviews mark flags stale.
- Drawing Detail and Verification expose saved mapping/policy controls, recheck,
  badges, room labels and reset/stale notices. No fake endpoints/API mocks.
- Tests first: 13 failed, 1 passed in 0.56s before new implementation. Later broad
  run: 1 failed, 142 passed in 10.39s; the historical Step 6 duplicate-failure
  expectation was updated to require the now-correct zero FP/FN/quantity tolerance.
  Final added closed-polyline test failed before fixing inconsistent closure snaps.
- Final backend command:
  `.\.venv312\Scripts\python.exe -m pytest tests/test_step8_geometry.py tests/test_step8_validation.py tests/test_benchmark.py tests/test_step7_completion.py tests/test_step7_schema_upgrade.py tests/test_rules_cost.py tests/test_formula_safety.py tests/test_costing_router.py tests/test_auth_unit.py tests/test_units_detection_unit.py tests/test_viewer_preferences.py -q --tb=short`
  => `144 passed, 1 warning in 11.76s`. Existing Starlette warning retained.
- HTTP collection only: `.\.venv312\Scripts\python.exe -m pytest tests/test_step8_http.py --collect-only -q`
  => `6 tests collected in 0.04s`. Full collection only:
  `.\.venv312\Scripts\python.exe -m pytest --collect-only -q | Select-Object -Last 3`
  => `237 tests collected in 0.09s`. Neither is HTTP/full execution evidence.
- Six frontend Node checks PASS; final `npm run build` exit 0, zero TypeScript
  errors, 1643 modules, built in 4.00s. Exact commands/output: docs/reports/step8.md.
- Benchmark initially exposed 80 CRLF-converted DXF/annotation files. Restored
  only bytes matching existing manifest SHA-256 after CRLF-to-LF conversion;
  no expected values/checksums changed. Added generated-artifact Git attributes.
  Preserved initial failure run and actual repaired pre-cleanup baseline.
- `.\.venv312\Scripts\python.exe benchmark/evaluate.py` exit 0: synthetic 40,
  real 0, clean gate True, zero execution errors, 10 raw mismatches (previous 15).
  `.\.venv312\Scripts\python.exe benchmark/compare_step8.py` exit 0:
  raw regressions [], configured mismatches/errors 0/0. Configured experiment is
  explicitly separate from raw accuracy. Real-world performance not evaluated.
- User supplied backend execution evidence under Python 3.12.10:
  `.\.venv312\Scripts\python.exe -m pytest tests/test_step8_http.py -q`
  => `6 passed, 1 warning in 1.61s`; `.\.venv312\Scripts\python.exe -m pytest`
  => `237 passed, 1 warning in 33.67s` (237 collected). Zero failures/xfails;
  existing Starlette warning retained. User-run results, not sandbox execution.
- Automated checks green. Live browser mapping save/reload/flags/review reset
  checklist subsequently confirmed by user ("done"). This is user-reported
  confirmation, not agent-observed browser execution. No merge/tag claimed.
  Geometry limitations remain documented.
- Changed source/test/UI/benchmark/doc files, exact commands and acceptance matrix:
  docs/reports/step8.md. Usage/policy/browser checklist: docs/STEP8_VALIDATION.md.
  SQLite/plan documentation updated. No dependencies, production DB operations,
  application server starts or external downloads. Exclude preexisting bytecode.
- Suggested commit after final green checks:
  `Step 8: add audited geometry cleanup, layer mappings and advisory validation`.

### Step 8 final confirmation

- User confirmed mapping save/reload, reprocessing review reset/BOQ stale state
  and advisory recheck leaving quantities/reviews unchanged. Automated results
  retained: 237 passed, one existing warning; six Node checks/build green.
- Read-only Git: feat/validation at source commit a7e2b78. Ready for user merge/tag.
  Updated final evidence in PROJECT_STATUS.md, docs/PLAN.md, docs/reports/step8.md;
  docs/SQLITE_UPGRADE.md already contains the latest user suite evidence.
- No Git writes by agent. No Step 9 work started. Raw benchmark limitations and
  Real N=0 remain recorded; no universal accuracy or compliance claims.


## Step 9 slice 1 checkpoint - 2026-12-11

- User revised release scope deliberately: no Docker, PostgreSQL or Alembic.
  DECISIONS.md records local SQLite rationale and untested future PostgreSQL move.
  Removed partial out-of-scope release additions; retained existing SQLite upgrades.
- Selected stored-version ReportLab PDF and cost summary implemented; source is
  immutable snapshot, never regeneration on read. PDF/Excel selected routes both
  enforce existing pending/stale 409 gate. UI exports selected version, with gates.
- Tests first reproduced four missing gate failures. Final synchronous regression:
  143 passed, one existing warning in 7.25s. Exact PDF/Excel/stored arithmetic:
  2.3253 m3 *100=232.53, contingency 11.63, grand total 244.16; old version stays
  unchanged after newer generation. Pagination/escaping and owner guards pass.
- Node BOQ rendering check passes; npm build exit 0, zero TS errors, 3.49s.
  Full collection: 246 tests, not execution. Full-suite/HTTP stream and browser
  download remain UNVERIFIED; user commands are in docs/reports/step9.md.
  Sandbox streaming attempt hung and was interrupted; documented prior full-suite
  asyncio restrictions retained. No current full-suite success claimed.
- No production database operations, package downloads or Git writes by agent.
  Exclude preexisting Python 3.14 bytecode. Changed files/results/acceptance limits
  and suggested commit: docs/reports/step9.md.
- STOP after slice 1. Slices 2-4 not started; no final benchmark rerun claimed.
  Suggested commit after validation:
  `Step 9: export selected stored BOQ as PDF with review gates (S9-1)`.


### Step 9 slice 1 user test evidence - 2026-12-11

- User terminal (Windows, Python 3.12.10):
  `.\.venv312\Scripts\python.exe -m pytest tests/test_costing_http.py -q`
  => 12 passed, 1 warning in 3.26s.
  `.\.venv312\Scripts\python.exe -m pytest`
  => 246 passed, 1 warning in 37.39s; 246 collected, zero failures/xfails.
- Supersedes the earlier pending full-suite/HTTP status. Existing Starlette
  warning retained. These are user-run results. Frontend build evidence retained.
- Browser PDF/Excel download/open remains unconfirmed. Slice 1 ready for review;
  no slice 2 work started. Updated report/plan/status only; no Git writes.
