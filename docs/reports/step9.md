# Step 9 slice 1 - selected stored-version PDF (2026-12-11)

Implemented; automated checks green with user-supplied full-suite/HTTP evidence.
Browser download confirmation remains outstanding. Stop here; slices 2-4 have not started. Git writes are user-managed.

## Scope and implementation

DECISIONS.md records the deliberate local SQLite release: no Docker, PostgreSQL
or Alembic; a later SQLAlchemy/PostgreSQL move is possible but untested.
At entry the working tree contained incomplete release work. Removed its untracked
Docker/compose/nginx/environment generator, Alembic and PostgreSQL migration files;
restored database/models/snapshot_guard/health/test isolation to committed SQLite
behavior via read-only `git show HEAD:<path>` and working-tree file writes.
No Git checkout/branch/commit/merge/tag commands were run. No production DB opened.

ReportLab exports only the requested BOQVersion.snapshot_json, with version ID,
creation timestamp, stored project name, source date, SAMPLE RATES, exact stored
quantities/rates/amounts/category subtotals/subtotal/contingency/grand total and
traceability. Embedded Vera fonts, markup escaping and repeated headers support
paginated output. Column widths fit the landscape A4 content area.
Selected-version PDF and Excel now both use review_conflict(export=True), returning
409 for pending/stale BOQs. Missing/foreign versions remain 404. Once the current
BOQ is fresh, an older selected version exports its own stored amounts. No export
regenerates a version. Current PDF also has the existing current-Excel gate.
The UI calls the selected version endpoint and disables both exports when blocked.

## Real command evidence

All Python commands below were executed from backend with Python 3.12 venv.

Baseline:
`.\.venv312\Scripts\python.exe -m pytest tests/test_rules_cost.py tests/test_costing_router.py -q`
=> `26 passed, 1 warning in 1.24s`.

`.\.venv312\Scripts\python.exe -c "import importlib.metadata as m; print('reportlab',m.version('reportlab')); print('pypdf',m.version('pypdf'))"`
=> `reportlab 4.4.3`, `pypdf 6.0.0`. No packages downloaded in this slice.

Tests first:
`.\.venv312\Scripts\python.exe -m pytest tests/test_pdf_export.py -q --tb=short`
=> `4 failed, 3 passed, 1 warning in 1.53s`: PDF/Excel selected routes each
returned 200 instead of 409 for pending/stale state. PDF projection already existed
at entry; passing projection tests are coverage, not a claimed new red/green cycle.
An initial version of the new test attempted asyncio streaming consumption and
hung in the documented sandbox condition; interrupted (exit 1, no output).
Revised to invoke real exporters synchronously and test handlers separately.

After gate fix:
`.\.venv312\Scripts\python.exe -m pytest tests/test_pdf_export.py tests/test_step9_release.py tests/test_rules_cost.py tests/test_costing_router.py -q --tb=short`
=> `35 passed, 1 warning in 2.69s`.

Final broad synchronous regression command:
`.\.venv312\Scripts\python.exe -m pytest tests/test_pdf_export.py tests/test_step9_release.py tests/test_step8_geometry.py tests/test_step8_validation.py tests/test_step7_completion.py tests/test_step7_schema_upgrade.py tests/test_rules_cost.py tests/test_formula_safety.py tests/test_costing_router.py tests/test_auth_unit.py tests/test_units_detection_unit.py tests/test_viewer_preferences.py -q --tb=short`
=> `143 passed, 1 warning in 7.25s`.
Prior run: `1 failed, 142 passed, 1 warning in 9.71s`: the legacy selected-export
test still asserted stale=True after its newly explicit generation. Updated the
assertion to False, consistent with generation, retaining stored-snapshot checks.

`.\.venv312\Scripts\python.exe -m pytest --collect-only -q`
=> `246 tests collected in 0.30s`. Collection is not full-suite execution.
Existing Starlette TestClient/httpx warning retained.

Frontend commands from frontend:
`node scripts/test_boq_workspace.cjs`
=> `PASS: real BOQ config/template controls and exact stored-version quantity/rate/totals render.`
`npm run build`
=> `tsc -b && vite build`, `1643 modules transformed`, `built in 3.49s`, exit 0,
zero TypeScript errors. Earlier build also passed in 4.57s.

## Acceptance evidence and limits

- PASS locally: extracted PDF text and workbook values match the selected snapshot.
  Independent arithmetic: (4*3-.9*2.1)*.23=2.3253 m3; rate 100 =>232.53;
  5% contingency=>11.63; grand total=>244.16. A later rate-200 version totals
  488.31; selecting the first still exports 244.16. All stored row fields checked.
- PASS locally: labels/project/version/date, category totals, zero rates, unchanged
  snapshot/count/current selection, pending/stale 409, ownership/membership 404,
  markup escaping and multi-page text retention. SQLite upgrade guards retained.
- NOT VERIFIED: real HTTP response stream consumption, full 246-test execution,
  browser download/open and refresh persistence in the PDF flow. Historical
  selection persistence is covered by existing synchronous SQLite checks.
- No remaining failures in the measured 143-test run. Other tests remain unrun.
- Windows setup/e2e/final documentation/benchmark rerun deferred to slices 2-4.

Run from the project root in your terminal:
```powershell
cd backend
.\.venv312\Scripts\python.exe -m pytest tests/test_costing_http.py -q
.\.venv312\Scripts\python.exe -m pytest
```
Full execution is left to the user because PROJECT_STATUS.md documents sandbox
asyncio/socketpair hangs. The streaming test attempt reproduced a hang here.
Manual: select an older stored version, export PDF/Excel and compare displayed
amounts; edit/review a measurement and confirm exports block until generation;
regenerate and reselect the older version; its stored amounts must stay unchanged.

## Changed source files for this slice

- backend/app/routers/boq.py
- backend/app/routers/costing.py
- backend/app/services/boq_engine/pdf_exporter.py (new)
- backend/requirements.txt
- backend/requirements-dev.txt
- backend/tests/test_pdf_export.py (new)
- backend/tests/test_step9_release.py (new; PDF-only tests)
- backend/tests/test_costing_http.py
- backend/tests/test_step7_completion.py
- frontend/src/api.ts
- frontend/src/components/BOQWorkspace.tsx
- docs/DEPENDENCIES.md
- docs/DECISIONS.md (new)
- docs/PLAN.md
- docs/reports/step9.md (new)
- PROJECT_STATUS.md (updated last)

Preexisting tracked Python 3.14 bytecode changes are excluded. Restored SQLite
files have no content diff despite possible working-tree stat/line-ending noise.

Suggested commit after user full-suite evidence:
`Step 9: export selected stored BOQ as PDF with review gates (S9-1)`


## User execution evidence - 2026-12-11

User supplied the terminal transcript under Windows Python 3.12.10, pytest 9.2.0:

Command from backend: `.\.venv312\Scripts\python.exe -m pytest tests/test_costing_http.py -q`
=> `12 passed, 1 warning in 3.26s`.

Command from backend: `.\.venv312\Scripts\python.exe -m pytest`
=> `246 passed, 1 warning in 37.39s` (246 collected).
Zero failures and zero xfails. Existing Starlette TestClient/httpx deprecation
warning retained. These are user-run results, not sandbox execution.
This supersedes the earlier unverified HTTP/full-suite status: actual HTTP export
response checks and all backend guards now pass. Browser PDF/Excel download/open
confirmation remains outstanding. No source changes or Git writes in this update.
Stopped at slice 1; slices 2-4 remain unstarted.

Files changed in this evidence-only update: docs/reports/step9.md, docs/PLAN.md,
PROJECT_STATUS.md. Suggested commit remains:
`Step 9: export selected stored BOQ as PDF with review gates (S9-1)`.
