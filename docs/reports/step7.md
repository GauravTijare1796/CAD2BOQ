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
cases collected but not executed in sandbox. Post-change full suite and HTTP
execution pending user terminal. Overall Step 7, browser and fresh-install proof
remain outstanding. STOPPED before openings slice.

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
