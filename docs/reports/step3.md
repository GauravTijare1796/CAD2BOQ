# Step 3 — verification gate and audit

Status: READY FOR REVIEW: Step 3. Working-tree implementation complete; user owns Git operations.
Date: 2026-12-08. Python: backend/.venv312/Scripts/python.exe (3.12.10).

## Delivered behavior

- GET BOQ, POST generation, and Excel export return 409 while any element is pending.
  JSON has top-level detail and pending_element_ids (human-readable element IDs).
- Only verified/modified elements enter BOQ quantities and exported traceability.
  Rejected is a terminal review state and is excluded from quantities.
- POST /api/drawings/{id}/boq/generate is the explicit write operation.
  GET /boq and Excel export read stored rows and never regenerate them.
- Drawing.boq_stale persists across requests. Edit/verify/reject transitions and
  reprocessing invalidate the BOQ. Stale export returns 409 requesting regeneration.
- PATCH records modified status, actor, before/after measurements and calculations;
  QuantityCalculator recalculates, including on type-only edits. Audit and update
  commit together. Self-reported actors remain untrusted until Step 5 auth.
- Frontend shows pending IDs and a route to Verification; reviewed drawings offer
  explicit generation. Stale quantities remain visibly stale and export is disabled.
  Measurement editing persists through the API and refresh; Save exposes errors.
- SQLite startup upgrade adds boq_stale only if missing and marks legacy rows stale.
  Tested on a disposable legacy database; production cad2boq.db was not opened by
  the agent. See docs/SQLITE_UPGRADE.md. Alembic remains Step 9.
- Detection and mathematical formulas were not changed. Reprocessing uses ORM
  cascades to remove prior quantity records before SQLite can reuse element IDs.

## Tests-first record and exact commands

Commands below were run from backend using only Python 3.12:

```powershell
.\.venv312\Scripts\python.exe -m pytest
```

Original baseline: `31 passed, 11 xfailed, 1 warning in 9.94s`.

```powershell
.\.venv312\Scripts\python.exe -m pytest tests/test_verification_gate.py -q
```

Before implementation: `11 failed, 1 warning in 3.21s`.
Failures: BOQ/export incorrectly returned 200, generation endpoint returned 404,
GET generated rows, edits stayed pending, and the SQLite upgrade helper was absent.
After implementation: `11 passed, 1 warning in 2.80s`.

Full suite before removing markers:
`4 failed, 42 passed, 7 xfailed, 1 warning in 10.54s`.
All four failures were XPASS(strict) for D05/D06/D09/D12. Only those markers were
removed, producing `46 passed, 7 xfailed, 1 warning in 21.91s`.

Final resumed run, same command:
`46 passed, 7 xfailed, 1 warning in 22.19s` (53 collected tests, exit 0).

The warning is Starlette's existing TestClient/httpx deprecation. Remaining xfails:
D07 units, D08 derived rooms, D10 block geometry, D11 duplicate door symbols,
D13 authentication, D14 CORS, D15 demo reset. No unexpected test failures.

Existing expected values were preserved. Setup changes only: boq_by_sr completes
pending review without overriding rejected/modified choices, then explicitly
POSTs generation; D12 and the existing Excel test also prepare reviewed/generated
rows before asserting read behavior.

Hand expectations: wall total 30 * 3 * .23 = 20.7 m3; rejected 9 m wall leaves
21 * 3 * .23 = 14.49 m3; edited 9 m wall gives 9 * 3.5 * .23 = 7.245 m3;
new total is 20.7 + 1.035 = 21.735 m3. No production formula calculated expectations.

From frontend:

```powershell
npm run build
```

First attempt found existing TS2503 (NodeJS.Timeout in DrawingDetail.tsx).
Changed only the timer type to ReturnType<typeof setInterval>.
Final output (exit 0, no TypeScript errors):

```text
> tsc -b && vite build
vite v5.4.21 building for production...
✓ 1637 modules transformed.
dist/index.html                   0.49 kB | gzip: 0.33 kB
dist/assets/index-CcTs97yK.css     28.52 kB | gzip: 5.61 kB
dist/assets/index-DLgfVSYx.js     288.38 kB | gzip: 90.08 kB
✓ built in 9.98s
```

npm emits an environment http-proxy configuration warning; no packages added to
suppress warnings. Dependencies unchanged; installed versions in DEPENDENCIES.md.
`git diff --check` exited 0 (only line-ending conversion warnings).

## Live HTTP evidence

Run from backend (before the environment disconnection):

```powershell
.\.venv312\Scripts\python.exe -m scripts.smoke_step3 --serve
```

The script launches sys.executable -m uvicorn app.main:app on 127.0.0.1:8013,
with DATABASE_URL, UPLOAD_DIR and SAMPLE_DXF_DIR all pointing into a new disposable
temp directory. No production DB or existing server is used.

Observed output:

```text
POST /drawings/upload -> 200
POST /drawings/2/process -> 200
GET /drawings/2/boq -> 409
GET /drawings/2/export/excel -> 409
GET /drawings/2/elements -> 200
POST /elements/14/verify -> 200
POST /elements/15/verify -> 200
POST /elements/16/verify -> 200
POST /elements/17/verify -> 200
POST /elements/18/verify -> 200
POST /elements/19/verify -> 200
POST /elements/20/verify -> 200
POST /elements/21/verify -> 200
POST /elements/22/verify -> 200
POST /elements/23/verify -> 200
POST /elements/24/verify -> 200
POST /drawings/2/boq/generate -> 200
PATCH /elements/14 -> 200
GET /drawings/2/boq -> 200
GET /drawings/2/export/excel -> 409
POST /drawings/2/boq/generate -> 200
GET /drawings/2/export/excel -> 200
GET /drawings/2/traceability -> 200
PASS: gross wall BOQ 20.7 -> 21.735 m3; edited wall 7.245 m3; Excel matches.
```

The first smoke attempt had an incorrect element-count assertion (13). Inspection
of the fixture shows 5 walls + 2 rooms + 2 doors + 2 windows = 11. Corrected this
new smoke assertion, not any existing regression expectation, and reran successfully.
The --serve mode intentionally stays alive for browser work; no clean normal exit
is claimed. A resumed attempt printed the same passing flow, but automatic approval
review subsequently stopped that process because an untrusted external telemetry
endpoint was contacted and its payload was not visible. The destination/payload
was not established. That action was not retried or bypassed after rejection.

## Browser evidence and remaining manual check

A temporary Vite configuration served 127.0.0.1:5174 and proxied ONLY to the isolated
8013 server. It has been deleted after review; the default vite.config.ts is unchanged.
The review Vite process was stopped. No test servers remain in tracked sessions.

Observed through actual browser controls before disconnection:

1. Open /drawing/3/boq: 11 elements still need review, IDs, Review pending elements.
2. Open Verification; Verify All Pending; accept confirmation: 11 verified, pending 0.
3. Open Review / generate BOQ: stale banner; export disabled; click Generate.
4. BOQ shows 20.7000 m3, 2 doors, 2 windows and 36.0000 m2.
5. Return to Verification; Edit measurements on WALL-001; height 3.5;
   Performed by browser-reviewer; Save changes: modified status and saved notice.
6. Refresh and return to BOQ: old 20.7000 remains, stale banner, export disabled.
7. Regenerate and refresh: 21.7350 m3 persists; export enabled.

Browser download completion is NOT verified: the download observation lost its
connection; reconnecting the restored browser later timed out. API export and the
actual workbook cell D5 were independently verified above and in pytest.
Reviewer should perform one manual Export to Excel click and open the downloaded
workbook before merge. This is a browser observation limitation, not a claimed pass.
The preexisting units/confidence/assumption display flaws remain Step 4; they were
visible in this review and are not described as repaired.

## Changed files / suggested commits

Backend slice, suggested message:
`Step 3: enforce review gates and auditable BOQ regeneration (D05 D06 D09 D12)`

- backend/app/database.py
- backend/app/schema_upgrade.py (new)
- backend/app/models/models.py
- backend/app/schemas/schemas.py
- backend/app/routers/boq.py
- backend/app/routers/elements.py
- backend/app/routers/drawings.py
- backend/app/services/element_review.py (new)
- backend/app/services/boq_engine/workflow.py (new)
- backend/app/services/boq_engine/rules.py
- backend/tests/conftest.py
- backend/tests/test_core_regression.py
- backend/tests/test_known_defects.py
- backend/tests/test_verification_gate.py (new)

Frontend/evidence slice, suggested message:
`Step 3: connect review UI and record acceptance evidence (D05 D06 D09 D12)`

- frontend/src/api.ts
- frontend/src/types.ts
- frontend/src/components/ElementEditor.tsx (new)
- frontend/src/pages/BOQView.tsx
- frontend/src/pages/Verification.tsx
- frontend/src/pages/DrawingDetail.tsx (timer type only)
- backend/scripts/smoke_step3.py (new)
- .gitignore (ignore generated *.tsbuildinfo)
- docs/DEPENDENCIES.md (new)
- docs/SQLITE_UPGRADE.md (new)
- docs/PLAN.md (historical setup status reconciled)
- docs/reports/step3.md
- PROJECT_STATUS.md

No Git writes performed during implementation. Last read-only observation reported
main despite the user's terminal reporting fix/verification-gate. The user must
verify the intended root/branch before committing. Do not blindly git add .:
preexisting tracked Python 3.14 bytecode changes are present and excluded from the
suggested file lists. Existing tracked runtime/database cleanup is user-managed.

## Acceptance gate

| Criterion | Result |
| --- | --- |
| D05/D06/D09/D12 markers removed after proven XPASS | Met |
| Full pytest green; unrelated xfails retained | Met: 46 passed / 7 xfailed |
| New rejection, recalculation, audit and pending-ID tests | Met |
| Pure GET; explicit generation; stale export block | Met |
| SQLite upgrade preserves legacy rows and is idempotent | Met on temporary DB |
| npm build, zero TypeScript errors | Met |
| Live isolated HTTP and Excel quantity verification | Met before interruption |
| Browser pending -> verify -> generate -> edit -> stale -> regenerate | Met before interruption |
| Final browser file-save observation | Unverified; manual reviewer check before merge |
| Commit / merge / tag | User-managed; not claimed |

Stop here. No Step 4 work has started. READY FOR REVIEW: Step 3.
