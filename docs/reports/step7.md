# Step 7 evidence

## Slice 1 — dependency declaration (2026-12-10)

Read AGENTS.md, PROJECT_STATUS.md, docs/PLAN.md and CODEX_PROMPTS.md Step 7.
Read-only `git branch --show-current` returned `feat/rules-cost`;
`git log -1 --oneline` returned
`d670cba Step 7 WIP: rules engine and rate foundations (incomplete)`.
No Git writes. No application server or production database opened.

The requirement `simpleeval==1.0.3` and dependency entry already existed in the
checked-out revision. Retained the pin; corrected the reason to describe AST and
dimension validation before arithmetic evaluation, without claiming the package
alone prevents injection. No calculation, schema, router or frontend changes.

Commands and real results (PowerShell, repository root unless stated):

```text
& .\backend\.venv312\Scripts\python.exe -c "import sys, importlib.metadata; print(sys.version); print('simpleeval==' + importlib.metadata.version('simpleeval'))"
3.12.10 (tags/v3.12.10:0cc8128, Apr  8 2025, 12:21:36) [MSC v.1943 64 bit (AMD64)]
simpleeval==1.0.3

# backend working directory
.\.venv312\Scripts\python.exe -m pytest tests/test_rules_cost.py -q
14 passed, 1 warning in 0.35s
# Existing Starlette TestClient/httpx deprecation warning.

# root working directory
& .\backend\.venv312\Scripts\python.exe -m venv C:\workspace\cad2boq-step7-deps-20261210
Error: [WinError 5] Access is denied: 'C:\\workspace'

& .\backend\.venv312\Scripts\python.exe -m venv "$env:TEMP\cad2boq-step7-deps-20261210"
# exit 0, no output; subsequent call could not find the executable because the
# sandbox TEMP path changed between calls. Used a stable explicit path below.

& .\backend\.venv312\Scripts\python.exe -m venv C:\Users\Gaurav\AppData\Local\Temp\cad2boq-step7-deps-20261210
# exit 0, no output

# backend working directory
& C:\Users\Gaurav\AppData\Local\Temp\cad2boq-step7-deps-20261210\Scripts\python.exe -m pip install -r requirements.txt --disable-pip-version-check --retries 0 --timeout 10
ERROR: Could not find a version that satisfies the requirement fastapi (from versions: none)
ERROR: No matching distribution found for fastapi
# exit 1; installation success NOT demonstrated.
```

Acceptance: dependency pin matches installed version and reason is documented.
Fresh-venv requirements install is NOT verified. User subsequently supplied the
full-suite transcript from their terminal (Python 3.12.10, 127 collected):

```text
# backend working directory; user-run, not agent-run
.\.venv312\Scripts\python.exe -m pytest
127 passed, 1 warning in 36.68s
```

Zero failures and zero xfails in that run. The warning is the existing Starlette
TestClient/httpx deprecation warning. Full suite was not rerun in the sandbox.
The previous missing-router failure did not reproduce in the current narrow run;
this does not establish endpoint completeness or other Step 7 acceptance criteria.
Remaining Step 7 gates are unassessed in this slice; stop before slice 2.

User verification commands (backend directory):

```powershell
.\.venv312\Scripts\python.exe -m venv "$env:TEMP\cad2boq-step7-deps-review"
& "$env:TEMP\cad2boq-step7-deps-review\Scripts\python.exe" -m pip install -r requirements.txt
.\.venv312\Scripts\python.exe -m pytest
```

Changed files: docs/DEPENDENCIES.md, docs/reports/step7.md, PROJECT_STATUS.md.
backend/requirements.txt already contained the correct pin and was not changed.
Preexisting tracked Python 3.14 bytecode changes are excluded from this slice.
Suggested commit: `Step 7: document pinned formula evaluator dependency`.

## Slice 2 — Step 6 SQLite upgrade

Branch observed read-only: feat/rules-cost. Slice 1 commit observed: 3f2c5ac.
Baseline full-suite evidence remains the user-supplied 127-pass transcript above.
No Git writes, production DB access, application startup or frontend changes.

Tests first: frozen SQL fixture from Step 6 commit 8abc176, not current metadata.
Two variants cover direct upgrade and actual create_all-before-upgrade ordering.
The old database holds one row in each of users, drawings, elements,
quantity_calculations, boq_items and audit_logs. Every old column is compared after
upgrade. Hand-calculated retained quantity: 4 * 3 * 0.23 = 2.76; rate 100, amount
276. New models are read/written with real sessions, then reopened. A second
upgrade must preserve the entire schema and data including new records.

Commands run from backend, with real output:

```text
.\.venv312\Scripts\python.exe -m pytest tests/test_rules_cost.py -q
14 passed, 1 warning in 0.31s

# Before implementation:
.\.venv312\Scripts\python.exe -m pytest tests/test_step7_schema_upgrade.py -q
FAILED tests/test_step7_schema_upgrade.py::test_step6_upgrade_preserves_data_and_is_idempotent[False]
AssertionError: assert True == False  # new table primary-key nullability mismatch
FAILED tests/test_step7_schema_upgrade.py::test_step6_upgrade_preserves_data_and_is_idempotent[True]
AssertionError: boq_items  # missing category column
2 failed, 1 warning in 2.08s

# After implementation:
.\.venv312\Scripts\python.exe -m pytest tests/test_step7_schema_upgrade.py tests/test_rules_cost.py tests/test_auth_unit.py tests/test_viewer_preferences.py -q
27 passed, 1 warning in 1.68s

# Final run after explicitly closing the fixture sqlite3 connection:
.\.venv312\Scripts\python.exe -m pytest tests/test_step7_schema_upgrade.py tests/test_rules_cost.py tests/test_auth_unit.py tests/test_viewer_preferences.py -q
27 passed, 1 warning in 3.75s
```

All warnings above are the existing Starlette TestClient/httpx deprecation.
The missing category is now added. New Step 7 tables use model table definitions
instead of duplicated handwritten DDL; their declared indexes are created
idempotently. Existing migration additions are retained. No drops, destructive
rewrites, quantity recalculations or historical snapshots are performed.

Slice 2 acceptance: disposable old-format upgrade, complete current column set,
nullability/index checks, old data preservation, new-table persistence and
idempotence PASS in both tested orderings. Remaining focused failures: none.
User subsequently supplied the post-change full-suite transcript from backend:

```text
# User terminal, Python 3.12.10, 129 collected; not rerun by the agent.
.\.venv312\Scripts\python.exe -m pytest
129 passed, 1 warning in 47.19s
```

Zero failures and zero xfails. The warning is the existing Starlette
TestClient/httpx deprecation. Slice 2 full-suite validation is now met.
Fresh-venv install proof and other Step 7 gates remain outstanding.

User command from backend (TestClient/asyncio suite):

```powershell
.\.venv312\Scripts\python.exe -m pytest
```

Slice 2 files: backend/app/schema_upgrade.py,
backend/tests/test_step7_schema_upgrade.py, backend/tests/fixtures/step6_schema.sql,
docs/SQLITE_UPGRADE.md, docs/reports/step7.md, PROJECT_STATUS.md.
Suggested commit: `Step 7: preserve legacy SQLite data during rules schema upgrade`.
Stopped before slice 3; its router and registration already exist in the baseline,
so subsequent work must assess their real persistence/coverage before changing them.

## Slice 3 — costing router persistence

Branch observed read-only: feat/rules-cost; slice 2 commit aa4d595 observed.
Read PROJECT_STATUS.md first, AGENTS.md, plan and Step 7 prompt. Router creation
and main.py registration already existed in the baseline. No need to recreate
them. Baseline full suite is the user's 129-pass result, not a sandbox rerun.

New tests first exposed a real transaction defect: listing default templates
flushed their inserts but never committed. Closing the request session rolled
them back, leaving returned template IDs unusable in subsequent requests. Added
the commit in the router's existing seed-on-list workflow. Arithmetic/detection
and version services are unchanged; no stubs, mocks or dependencies added.

Synchronous tests invoke registered handlers using real disposable SQLite files
and close/reopen sessions between requests. They cover default seed durability
and repeat listing, custom template/rules, saved config/stale flag, version creation,
list/read/diff across sessions, and rejection of foreign drawings/templates.
OpenAPI assertions check authenticated registration of all eight operations.
Hand expectation: 4 * 3 * .23 = 2.76 m3, at 100 = 276.00; changed rate 0 = 0.00.
Persistence tests passed immediately except the default-seed regression; they
document existing behavior rather than claiming additional defects fixed.

Exact backend commands and real output:

```text
.\.venv312\Scripts\python.exe -m pytest tests/test_rules_cost.py -q
14 passed, 1 warning in 0.28s

# New tests before implementation:
.\.venv312\Scripts\python.exe -m pytest tests/test_costing_router.py -q
FAILED tests/test_costing_router.py::test_default_templates_persist_without_a_later_write
AssertionError: Listing must persist the default before request session closes
assert 0 == 1
1 failed, 11 passed, 1 warning in 1.26s

# After implementation:
.\.venv312\Scripts\python.exe -m pytest tests/test_costing_router.py tests/test_rules_cost.py tests/test_step7_schema_upgrade.py tests/test_auth_unit.py -q
33 passed, 1 warning in 2.02s

.\.venv312\Scripts\python.exe -m pytest tests/test_costing_http.py --collect-only -q
tests/test_costing_http.py::test_http_default_templates_and_versions_persist
tests/test_costing_http.py::test_http_costing_requires_auth_and_owner
2 tests collected in 0.03s
```

Warnings are the existing Starlette TestClient/httpx deprecation.
Root `git diff --check` exited 0, with only an LF/CRLF conversion warning.
No Git writes, application startup, production database access or frontend work.

Acceptance: registered router and DB persistence verified synchronously; no
remaining focused failures. HTTP tests are collected ONLY, not executed in the
sandbox. They exercise all eight HTTP operations, fresh-request persistence,
anonymous 401s and foreign-drawing 404s. User subsequently supplied these results
from backend under Python 3.12.10 (not rerun by the agent):

```text
.\.venv312\Scripts\python.exe -m pytest tests/test_costing_http.py -q
2 passed, 1 warning in 0.69s

.\.venv312\Scripts\python.exe -m pytest
143 passed, 1 warning in 29.02s
```

Full suite collected 143 items; zero failures and zero xfails. The existing
Starlette TestClient/httpx warning remains. Slice 3 HTTP/persistence and full-suite
gates are met. No live/browser checks or overall Step 7 completion claimed.
Fresh-install reproducibility remains outstanding from slice 1.

Run from backend in user terminal:

```powershell
.\.venv312\Scripts\python.exe -m pytest tests/test_costing_http.py -q
.\.venv312\Scripts\python.exe -m pytest
```

Files changed: backend/app/routers/costing.py, backend/tests/test_costing_router.py,
backend/tests/test_costing_http.py, docs/reports/step7.md, PROJECT_STATUS.md.
main.py already registered the router; unchanged. Preexisting tracked bytecode
changes are excluded. Suggested commit:
`Step 7: persist seeded costing templates across requests`.
STOPPED before formula-safety/openings/cost/version/Excel follow-up slices.

## Slice 4 — formula safety

Branch feat/rules-cost and slice 3 commit 494c7b7 confirmed read-only. User's
143-pass full-suite transcript is the baseline. Read status first, AGENTS.md,
plan and Step 7 prompt. No Git writes, production database access, server startup,
new dependencies, frontend work or opening/cost/version service changes.

Creation already rejected calls, attributes, imports, subscripts, lambdas,
comprehensions, conditional expressions, powers, floor division, modulo, booleans,
unknown/element-inappropriate measurements, dimension mismatch and oversized ASTs.
New tests retain these as passing guards. Six checks exposed constant-zero
division accepted at creation/AST validation. Added numeric-subtree folding inside
the existing AST allow-list/dimension walk. Constant zero divisors now raise
ValueError (HTTP 422 at creation), including nested arithmetic such as 2 - 2.
Only numeric constants are folded. No dummy measurements, eval or function calls
are used. Measurement-dependent denominators are validated with actual inputs at
runtime; creation must not reject a valid formula based on dummy values.

Current language: known element measurements, finite nonnegative numeric literals,
parentheses and binary + - * /. Expression limit 255 characters; AST limit 80
nodes. Units m/m2/m3/nos must match dimensional analysis. Runtime inputs and final
quantity remain finite, nonnegative and at most 1e12; result quantization remains
0.0001. Existing behavior rejects unary operators. Constant folding does not prove
all variable denominators nonzero; runtime evaluation still checks them.

Exact commands from backend and real output:

```text
.\.venv312\Scripts\python.exe -m pytest tests/test_rules_cost.py tests/test_costing_router.py -q
26 passed, 1 warning in 1.26s

# Initial new-test run:
.\.venv312\Scripts\python.exe -m pytest tests/test_formula_safety.py -q
7 failed, 19 passed, 1 warning in 1.52s
# One test was wrong: its complexity expression exceeded the Pydantic length limit.
# Shortened it to stay below 255 characters while exceeding 80 AST nodes.

# Corrected tests, before implementation:
.\.venv312\Scripts\python.exe -m pytest tests/test_formula_safety.py -q --tb=no
6 failed, 20 passed, 1 warning in 1.18s
# Failures: length / 0, length / (2 - 2), length / (1 / 0), each at creation and AST validation.

# After implementation:
.\.venv312\Scripts\python.exe -m pytest tests/test_formula_safety.py tests/test_rules_cost.py tests/test_costing_router.py -q
52 passed, 1 warning in 2.18s

.\.venv312\Scripts\python.exe -m pytest tests/test_costing_http.py --collect-only -q
8 tests collected in 0.03s
```

All warnings are the existing Starlette TestClient/httpx deprecation.
Root `git diff --check` exited 0; LF/CRLF conversion warnings only.
New creation tests use disposable DBs, catch HTTP 422, commit and reopen, then
assert no templates/rules were saved. Runtime guard includes the independent
calculation 4 / (4 / 2 - 1) = 4; equal actual dimensions reject division by zero.
Invalid negative/boolean/NaN/infinite/oversized measurements are covered.

Focused formula-safety acceptance met; no remaining focused failures. Six new HTTP
cases collected but not executed in sandbox. User subsequently supplied the
post-change full-suite transcript from backend (Python 3.12.10):

```text
.\.venv312\Scripts\python.exe -m pytest
175 passed, 1 warning in 29.68s
```

175 collected, zero failures/xfails; all eight test_costing_http.py cases pass in
this run. No separate narrow HTTP timing was supplied or claimed. Existing
Starlette warning remains. Full-suite and HTTP gates for slice 4 are met by
user-run evidence, not a sandbox execution. Overall Step 7, browser and
fresh-install proof remain outstanding. STOPPED before openings slice.

User commands from backend:

```powershell
.\.venv312\Scripts\python.exe -m pytest tests/test_costing_http.py -q
.\.venv312\Scripts\python.exe -m pytest
```

Files changed for slice 4: backend/app/services/boq_engine/formulas.py,
backend/tests/test_formula_safety.py, backend/tests/test_costing_http.py,
docs/reports/step7.md, PROJECT_STATUS.md. These docs also include the preceding
user-supplied slice 3 results. Preexisting tracked bytecode is excluded.
Suggested commit: `Step 7: reject constant zero divisors in BOQ formulas`.

## Remaining Step 7 implementation — combined pass

User explicitly requested completing the rest of Step 7 in one pass, superseding
the earlier stop-after-each-slice workflow. Branch observed read-only as
feat/rules-cost. Git writes remain user-managed; no branch/commit/merge/tag commands
were run. The preceding 175-pass user transcript is baseline evidence only.
No production DB opened and no application server started. All database work here
uses disposable test files, including legacy schema and snapshot-trigger tests.

### Final behavior

- Templates validate formula safety, allowed measurements/units, rates and unique
  non-reserved keys before persistence. Reserved summary/template/manual-* keys
  cannot collide with diff/manual outputs. Numeric config inputs and rate keys
  reject before saving. Generation revalidates stored rules and configuration.
- Explicit opening associations use confirmed CAD units, checked wall placement,
  positive dimensions, count 1 per symbol, sill height and overlap rejection.
  Decimal opening-area accumulation avoids floating accumulation drift. Canonical
  line direction, translated/rotated drawings and mm/cm/m/ft are covered. Missing
  dimensions/nonfinite geometry stop with ValueError, not a server KeyError.
  Detection and legacy gross quantity formulas remain unchanged.
- Decimal costs preserve zero rates, per-line half-up rounding, category totals,
  subtotal, optional user-entered manual items and 0–100% contingency. A 50-digit
  local Decimal context supports totals at the documented input bounds.
- Configured and legacy generation both save version snapshots. Legacy generation
  and its snapshot now share one transaction. Legacy outputs remain clearly
  gross/uncosted; snapshot mode is an explicit field, never inferred from a
  user-entered template name. Configured regeneration uses its stored template.
- SQLite's no-update trigger complements the ORM guard, blocking Core/bulk UPDATE.
  Fresh creation and existing-schema upgrade install it idempotently. Drawing
  deletion cascades versions, preventing orphan history exposure after SQLite ID
  reuse (the new test explicitly proves reuse before checking absence).
- Version list/read/diff and selected-version Excel are authenticated and scoped
  to the drawing. Diff includes rate-source/date provenance even if quantities
  do not change. Version/compare selection persists separately and does not make
  quantities stale. New generation selects its newly saved version.
- Both generic current and selected historical Excel export use stored versions.
  Generic current export retains review/unit/stale gates. Explicit historical
  export remains available after current data becomes stale and identifies the
  selected version. Old Step 6 data without a snapshot needs regeneration first.
- New BOQ workspace provides template copies/formulas/source/date, editable rates,
  opening association selectors, manual-item drafts, contingency, real Save and
  Generate actions, stored version selection/diff/trace and Excel download.
  Reload reads all saved state from the database. Unsaved drafts are labelled.
  SAMPLE RATES and assumed-dimension warnings remain visible. Decimal snapshot
  values are displayed exactly; the UI does not calculate BOQ quantities/totals.

### Tests first and measured commands

All backend commands below ran in backend with Python 3.12.10. Every warning was
the existing Starlette TestClient/httpx deprecation; no dependency was added.

```text
# Baseline before remaining changes:
.\.venv312\Scripts\python.exe -m pytest tests/test_formula_safety.py tests/test_rules_cost.py tests/test_costing_router.py tests/test_step7_schema_upgrade.py -q
54 passed, 1 warning in 3.38s

# Initial remaining-work regression tests, before implementation:
.\.venv312\Scripts\python.exe -m pytest tests/test_step7_completion.py -q --tb=short
12 failed, 9 passed, 1 warning in 1.52s
# Failures: invalid saved config/rates, duplicate keys, opening count, missing historical Excel handler.

.\.venv312\Scripts\python.exe -m pytest tests/test_step7_completion.py tests/test_rules_cost.py tests/test_costing_router.py tests/test_formula_safety.py -q --tb=short
73 passed, 1 warning in 3.12s

# Additional regression before legacy snapshot fix:
.\.venv312\Scripts\python.exe -m pytest tests/test_step7_completion.py::test_legacy_generation_also_creates_a_stored_snapshot -q --tb=short
1 failed, 1 warning in 0.61s
# current_boq_version_id was None.

.\.venv312\Scripts\python.exe -m pytest tests/test_step7_completion.py tests/test_rules_cost.py tests/test_costing_router.py tests/test_formula_safety.py tests/test_step7_schema_upgrade.py -q --tb=short
76 passed, 1 warning in 3.53s

# Added large-total and provenance diff regressions before their fixes:
.\.venv312\Scripts\python.exe -m pytest tests/test_step7_completion.py -q --tb=short
2 failed, 22 passed, 1 warning in 1.69s
# Decimal InvalidOperation on large subtotal; template source changes missing from diff.

# Bulk-update regression before DB trigger:
.\.venv312\Scripts\python.exe -m pytest tests/test_step7_completion.py::test_snapshot_cannot_be_overwritten_via_bulk_sql -q --tb=short
1 failed, 1 warning in 0.63s
# Bulk SQL bypassed ORM guard.

# Drawing lifetime regression before cascade:
.\.venv312\Scripts\python.exe -m pytest tests/test_step7_completion.py::test_deleting_drawing_removes_versions_before_sqlite_reuses_its_id -q --tb=short
1 failed, 1 warning in 0.64s
# An old version survived after a replacement drawing reused its ID.

# Reserved-key regressions before rejection:
.\.venv312\Scripts\python.exe -m pytest tests/test_step7_completion.py -q --tb=short
3 failed, 33 passed, 1 warning in 2.37s

# Snapshot-mode regression before explicit mode field:
.\.venv312\Scripts\python.exe -m pytest tests/test_step7_completion.py::test_user_template_name_cannot_change_snapshot_mode_or_export_types -q --tb=short
1 failed, 1 warning in 1.11s
# A user template name could select legacy export mode; fixed with explicit snapshot mode.

# Final focused run after all source changes:
.\.venv312\Scripts\python.exe -m pytest tests/test_step7_completion.py tests/test_step7_schema_upgrade.py tests/test_rules_cost.py tests/test_formula_safety.py tests/test_costing_router.py tests/test_auth_unit.py tests/test_units_detection_unit.py tests/test_viewer_preferences.py -q --tb=short
119 passed, 1 warning in 6.16s

# HTTP collection only, not execution:
.\.venv312\Scripts\python.exe -m pytest tests/test_costing_http.py --collect-only -q
12 tests collected in 0.05s

# Full collection only, not a full-suite pass:
.\.venv312\Scripts\python.exe -m pytest --collect-only -q | Select-Object -Last 3
216 tests collected in 0.22s
```

The eight-file focused command was also run at intermediate checkpoints as new
regressions were added/fixed: 106 passed in 4.70s, 107 in 4.75s, 113 in 4.68s,
114 in 5.40s and 118 in 5.49s, each with the same one warning. The final 119-pass
result above supersedes those checkpoints.

Independent all-default-rules fixture: masonry 3.3741 m3, plaster/paint each
29.34 m2, doors/windows each 1, flooring 6 m2. Sample-rate subtotal 43533.40,
5% contingency 2176.67, grand total 45710.07 INR. No expected value is obtained
from the app under test. Historical workbook tests compare every configured line
cell, each category/summary value and every decoded trace against stored JSON
after live rates, name, measurements and projection rows change. Literal string
cells reject Excel formula interpretation. Existing snapshot edit guard remains.

Frontend tests first and real output (frontend directory):

```text
node scripts/test_boq_workspace.cjs
# Before implementation: exit 1, Cannot find module '../src/components/BOQWorkspace.tsx'.

# After implementation, final frontend verification:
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
npm run build
> tsc -b && vite build
vite v5.4.21 building for production...
1642 modules transformed.
dist/index.html                   0.49 kB | gzip: 0.33 kB
dist/assets/index-BlGlb6PX.css   27.48 kB | gzip: 5.55 kB
dist/assets/index-BDeY0ISS.js   318.38 kB | gzip: 98.98 kB
built in 4.33s
```

Build exit 0, zero TypeScript errors. An earlier initial UI build also passed in
4.08s (1642 modules); final build above supersedes it. Render checks invoke real
components without hook/API mocks. They do not establish browser interaction.
`git diff --check` exited 0 with only LF/CRLF conversion warnings at the checkpoint.

### Acceptance and remaining execution

| Gate | Evidence / status |
| --- | --- |
| Formula injection/dimension safety | PASS: prior user HTTP evidence plus current focused guards |
| Opening deductions and multiple outputs | PASS: independent net/gross and six-rule fixture, units/rotations/overlap guards |
| Rates, zero, rounding, category totals, manual items, contingency | PASS: focused arithmetic/persistence tests |
| Immutable history and diff | PASS: fresh-session snapshots, bulk-update trigger, delete/reuse guard, provenance diff |
| Excel equals selected stored version | PASS: all line/summary/trace values synchronously, plus user full-suite HTTP export test |
| Fresh/current schema upgrade | PASS: disposable Step 6 schema, full current columns, repeated upgrade including trigger |
| Frontend build / rendered controls | PASS: five Node checks and build exit 0 |
| Post-completion full pytest | PASS: user terminal, 216 passed, 1 warning in 35.64s |
| Live saved templates/rates/version selection after reload | PENDING browser interaction evidence; DB reload tests are green |
| Download/open workbook in browser | PENDING; synchronous workbook equality is established |
| Fresh requirements installation | Still unverified: earlier sandbox fastapi install failed; existing installed pin matches |

Run from backend in user terminal (do not use the sandbox for TestClient/asyncio):

```powershell
.\.venv312\Scripts\python.exe -m pytest tests/test_costing_http.py tests/test_verification_gate.py tests/test_core_regression.py -q
.\.venv312\Scripts\python.exe -m pytest
```

User subsequently supplied post-completion full-suite output from backend:

```text
.\.venv312\Scripts\python.exe -m pytest
216 passed, 1 warning in 35.64s
```

Python 3.12.10; 216 collected; zero failures and zero xfails. All 12 costing HTTP
tests, core regressions, verification gates and known-defect guards passed in this
run. Existing Starlette TestClient/httpx warning retained. This is user-run evidence,
not a sandbox execution; no separate narrow HTTP timing supplied or required.
No known failing tests remain. Browser checklist and documented limits are in
docs/STEP7_RULES_COST.md. Step 7 is IMPLEMENTED and automated checks are green;
browser acceptance remains pending. Not marked DONE or merged/tagged. No Step 8.

### Files changed in the combined completion pass

```text
backend/app/models/models.py
backend/app/models/snapshot_guard.py (new)
backend/app/routers/boq.py
backend/app/routers/costing.py
backend/app/schema_upgrade.py
backend/app/schemas/costing.py
backend/app/services/boq_engine/configuration.py (new)
backend/app/services/boq_engine/rules.py
backend/app/services/boq_engine/versions.py
backend/app/services/quantity_engine/openings.py
backend/tests/test_costing_http.py
backend/tests/test_step7_completion.py (new)
frontend/scripts/test_boq_workspace.cjs (new)
frontend/src/api.ts
frontend/src/components/BOQWorkspace.tsx (new)
frontend/src/pages/BOQView.tsx
frontend/src/types.ts
docs/PLAN.md
docs/SQLITE_UPGRADE.md
docs/STEP7_RULES_COST.md (new)
docs/reports/step7.md
PROJECT_STATUS.md
```

The report/status also retain the last user-supplied slice 4 result. Requirements
and main.py already had the needed dependency/registration; unchanged in this pass.
Preexisting tracked Python 3.14 bytecode changes must be excluded from commits.
Suggested commit once final tests pass:
`Step 7: complete audited rules, costing and immutable BOQ workspace`.

### Final user confirmation and Git checkpoint

User replied "done" to the three browser checks (saved rates/associations after
refresh; two-version comparison after refresh; older-version workbook matching).
Recorded as user-reported confirmation, not agent-observed browser execution or
a detailed transcript. No error-path/browser timing evidence supplied.

Read-only Git observation: feat/rules-cost, commit
`1cf8dbd Step 7: complete audited rules, costing and immutable BOQ workspace`.
Source changes are committed; only preexisting tracked Python 3.14 bytecode
changes were reported before this documentation update. No Git writes by agent.

Step 7 is ready for user merge/tag: user full suite 216 passed, frontend build and
five Node checks passed, browser checklist confirmed by user. Fresh-venv package
installation remains unverified; this reproducibility limitation is retained.
No merge/tag is claimed. Step 8 has not started. Next planned branch:
feat/validation; deterministic cleanup, persisted layer mappings, advisory flags
and benchmark rerun, with separate policies for quantity-changing cleanup and
read-only advisory validation.
