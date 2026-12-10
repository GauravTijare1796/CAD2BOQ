# Step 5 - Authentication, CORS, demo isolation and viewer follow-ups

Checkpoint: 2026-12-10. Branch: feat/auth-safety, confirmed read-only. No Git
writes or Step 6 work by the agent. This consolidated report retains the measured
evidence after correcting a Windows encoding failure during report saving;
application source and test results were unaffected.

## Current result

- User final full suite: **103 passed, 1 warning in 22.13s**, zero xfails/failures,
  103 collected, Python 3.12.10 / pytest 9.2.0.
- Final focused backend: **32 passed, 1 warning in 1.63s**.
- Three Node viewer checks pass; final npm build passes with zero TS errors, 3.81s.
- User supplied passing isolated live HTTP smoke output for auth, two-user access,
  demo reset, unit/review reset and 20.7 m3 / 36 m2 quantities.
- User confirmed Alice refresh, Bob isolation, logout persistence and demo reset
  preserving Alice. The subsequent screenshot shows geometry became visible, but
  the NEW viewer controls/theme/refresh still require user observation.

No agent tool started an application server, opened/migrated cad2boq.db, contacted
an external endpoint or performed a Git write. User installed dependencies and
ran HTTP/full suites. The known Windows asyncio socketpair block is why those
suites were not retried in the agent sandbox. No new viewer dependencies added.

## Implemented authentication and ownership

Users persist with normalized unique usernames and Argon2id password hashes.
Registration rejects duplicates and the reserved demo name. JWT verification pins
HS256, issuer/audience, requires sub/iat/exp, checks expiry and the persisted user.
Missing, invalid, expired and unknown-user credentials return 401.

Uploads store owner_id. Drawing/element/unit/process/BOQ/traceability/export
lookups are owner-scoped: cross-user 404s and owner-only lists. Audit actors on
edit/verify/reject come from authentication, never caller names. The earlier
Gaurav payload in the audit test is correctly attributed to test-user. Numerical
expectations are unchanged.

CORS_ORIGINS is an explicit allow-list, default http://localhost:5173. Wildcards
are rejected. DEBUG=false rejects default/short (<32 character) SECRET_KEY before
startup. backend/.env.example documents environment names, not an auto-loaded
secret. Requirements pin PyJWT 2.10.1 and argon2-cffi 23.1.0; user-installed versions
and transitive dependencies are in docs/DEPENDENCIES.md.

Try demo uses a public shared identity whose random password cannot be used through
normal login. Registration cannot claim demo or submit is_demo. Its marked sample
belongs to that identity. Reset requires demo login and deletes/reseeds only its
marked sample/audits, never tables or private users/drawings. The UI explicitly
warns that all demo visitors can see/edit shared demo data.

SQLite upgrades add owner_id, is_demo_sample and the viewer column below. Legacy
rows retain NULL ownership: preserved but invisible to every account. No automatic
claim by the first registrant/demo. Reclamation requires a reviewed admin migration.
All upgrade tests use disposable DBs; no production upgrade was run by the agent.

Login/register, guarded routes, auth/me restoration, memory/localStorage tokens,
Bearer headers, matching-session 401 handling, cross-tab changes and logout are
connected to real API actions. Demo initialization completes before switching the
visible account. The actor input was removed because the server supplies identity.

## Requested viewer changes

The first blank-viewer bug was SVG transform order: actual rendered origin
[0,-100] was outside viewport [0,0,100,100], instead of expected [0,100]. Corrected
centre/flip/restore order. Earlier tests checked path presence, not transformed
visibility; a new real-render guard now covers it.

The screenshot then showed CAD room text overlapping generated IDs and a legend
over the plan. The user requested overlap reduction, +/- zoom, dark mode and
suggestions. Implemented within the drawing viewer:

- Separate toolbar: +/- (20%-800%), zoom percentage, Fit drawing, label modes,
  CAD text toggle, grid and dark/light viewer mode. Keyboard +/- and 0 while focused.
  This is viewer dark mode, not an application-wide theme.
- Selected-only IDs and CAD text off by default. All IDs prioritizes selection,
  tries alternate positions and suppresses collisions; zoom reveals more labels.
  Raw CAD text is optional, not claimed to have automatic collision removal.
- Screen-sized badges/strokes; legend and selected-element measurements outside
  the geometry; a subtle dotted grid. Details retain units and provenance.
- Drag deltas convert pixels to SVG units including letterboxing. Pointer capture
  and pressed-button checks avoid stuck drags.
- Theme, labels, CAD text, grid, zoom and pan persist through authenticated owner-
  scoped PATCH /drawings/{id}/viewer-preferences. Saves debounce 350ms, serialize,
  show Saving/View saved/error and offer a real retry. Wait for View saved before
  refresh. New drawing GET restores options. Reprocessing resets the camera while
  retaining display toggles. No measurement, quantity, review or BOQ-state changes
  from preference saves.
- Nullable viewer_preferences_json added idempotently. Existing rows use UI defaults.
  Restart the ISOLATED backend for the new field/route. No production DB operations.

## Tests-first and exact commands/results

Backend commands are from backend using the specified Python 3.12 environment.
Step 4 user full baseline: 71 passed / 3 xfailed in 10.79s. Focused baseline:

```powershell
.\.venv312\Scripts\python.exe -m pytest tests/test_units_detection_unit.py tests/test_unit_selection.py -q
```

Actual: **21 passed, 1 warning in 0.75s**.

```powershell
.\.venv312\Scripts\python.exe -m pytest tests/test_auth_unit.py -q
```

Before implementation: **3 failed, 2 passed, 1 warning in 0.71s** (missing auth
service/ownership upgrade). The two production-setting cases initially passed for
the wrong reason (unknown setting fields); assertions were tightened to require
the intended SECRET_KEY message. That incidental pass was not credited. An
intermediate **1 failed, 4 passed in 1.12s** caught missing owner/sample seed fields;
the seed was corrected. No quantity expectations were weakened.

```powershell
.\.venv312\Scripts\python.exe -m pytest tests/test_auth_unit.py tests/test_units_detection_unit.py tests/test_unit_selection.py -q
```

Actual auth-focused result: **26 passed, 1 warning in 1.23s**, exit 0.

User ran, outside the blocked sandbox:

```powershell
.\.venv312\Scripts\python.exe -m pytest tests/test_auth_http.py tests/test_known_defects.py -q
```

Actual supplied result: **29 passed, 3 strict XPASS failures, 1 warning in 13.23s**.
Only D13/D14/D15 failed as XPASS(strict); only their markers were then removed.
D13 explicitly removes fixture authentication. D15 switches to demo and asserts
reset succeeds before checking private data; a forbidden no-op is not accepted.
The next user full run was **95 passed, 1 warning in 40.21s**, zero xfails.

From frontend, blank-viewer guard:

```powershell
node scripts/test_viewer_transform.cjs
```

Red: exit 1, actual [0,-100], expected [0,100]. Green after correction: exit 0.
Offset bounds and centre-preserving zoom are also checked. No hooks/APIs mocked.
That revision built in 11.72s; the current final build is below.

New controls/persistence tests were written before implementation. From frontend,
`node scripts/test_viewer_controls.cjs` initially exited 1: missing Zoom in control.
From backend:

```powershell
.\.venv312\Scripts\python.exe -m pytest tests/test_viewer_preferences.py -q
```

Red: **6 failed, 1 warning in 0.45s** (ViewerPreferences absent). Guards cover fresh-
session persistence, owner-only access, unchanged review/BOQ state, invalid labels,
theme/zoom and non-finite pan. Legacy migration checks the viewer column. HTTP tests
add a cross-user 404 case and real PATCH/GET persistence plus invalid zoom 422.

```powershell
.\.venv312\Scripts\python.exe -m pytest tests/test_viewer_preferences.py tests/test_auth_unit.py tests/test_units_detection_unit.py tests/test_unit_selection.py -q
```

Final focused: **32 passed, 1 warning in 1.63s**, exit 0, real disposable DBs.

User final complete-suite command:

```powershell
.\.venv312\Scripts\python.exe -m pytest
```

Actual supplied result: **103 collected; 103 passed, 1 warning in 22.13s**, zero
failures/xfails, Python 3.12.10 / pytest 9.2.0. All 16 known-defect guards pass.
Only the existing Starlette TestClient/httpx deprecation warning remains. This
supersedes the preceding 95-test revision. Agent did not rerun the full suite.

Final frontend commands, all exit 0:

```powershell
node scripts/test_viewer_controls.cjs
node scripts/test_viewer_transform.cjs
node scripts/test_step4.cjs
npm run build
```

Actual final output:

```text
PASS: accessible zoom/fit/theme controls, quiet defaults, selected-label priority and collision-free dense labels.
PASS: rendered CAD origin stays in viewport; offset bounds reflect correctly; zoom keeps the viewport centre.
PASS: measurement units/provenance, Rule match score, INSERT child, circle, arc and upright text server rendering.
vite v5.4.21 building for production...
1641 modules transformed.
dist/index.html                   0.49 kB | gzip:  0.33 kB
dist/assets/index-p7IS1dY_.css   28.73 kB | gzip:  5.65 kB
dist/assets/index-B38RlrK-.js   301.36 kB | gzip: 94.08 kB
built in 3.81s
```

An intermediate TS2322 caught viewer props applied to ElementTable; now only
SVGViewer receives them. A React title warning was fixed using one string child.
No warning hidden. CAD-text regression explicitly enables the toggle rather than
dropping the assertion. Component SSR does not prove interactive browser behavior.

Other actual checks: smoke_step5 --help exited 0 without server/network; review
config build (`npx --no-install vite build --config vite.step5.config.ts`) exited
0 in 4.01s on the earlier auth revision. Latest normal build covers updated code.
Root `git diff --check` exits 0 with no output.

## User-run live HTTP evidence

Command from backend:

```powershell
.\.venv312\Scripts\python.exe -m scripts.smoke_step5 --serve
```

Transcript: anonymous GET /drawings 401, two registrations 201, both logins 200,
Alice upload/process 200 (ID 2). Bob's GET/PATCH/DELETE, process, unit, elements,
BOQ read/generate, traceability and Excel requests for ID 2 all 404. Bob list 200
and its empty-list assertion passed. Demo login 200; Alice reset 403; demo reset
200. Demo access to Alice's drawing 404, Alice subsequent GET 200. Unconfirmed-unit
generation/export 409, unit confirmation 200, drawing/elements GET 200, all eleven
verify requests 200, reviewed generation 200. Second unit choice reset review;
export returned 409. Actual final assertion output:

```text
PASS: authenticated two-user isolation, shared demo reset, unit review and 20.7 m3 / 36 m2 quantities.
POST /drawings/upload -> 200
POST /drawings/4/process -> 200
Browser: http://127.0.0.1:5175/login; sign in as review-alice / review-alice-password, then open /drawing/4
Isolated backend: http://127.0.0.1:8015; logs: C:\Users\Gaurav\AppData\Local\Temp\cad2boq_step5_7dghc0pc
Press Ctrl+C when browser review is complete.
```

This is user-supplied live loopback evidence, not agent observation. The helper
uses disposable storage, rejects an occupied port, disables proxies/redirects and
supplies a random child secret with DEBUG=false. --serve stayed running; no normal
exit claimed. New viewer preferences are verified through user TestClient tests,
not yet through a refreshed live browser after restarting for the new field/route.

## Manual check for the newest viewer

Stop old review processes with Ctrl+C, then keep BOTH terminals running:

```powershell
# From backend
.\.venv312\Scripts\python.exe -m scripts.smoke_step5 --serve
```

```powershell
# From frontend
npm run dev -- --config vite.step5.config.ts
```

Open the printed URL and sign in again (fresh smoke DB/secret). Check quiet default
labels, +/- zoom, Fit drawing, selection details, All IDs collision avoidance,
CAD text and dark/light viewer mode. Change settings and zoom/pan, wait for View
saved, then refresh to confirm restoration. Do not use cad2boq.db for review.
Historical Step 3/4 smoke helpers predate authentication; use Step 5.

User already confirmed Alice refresh, Bob isolation, logout persistence and demo
reset preserving Alice. UI registration was not separately confirmed, although
registration/login pass real HTTP tests. Latest viewer interactions need user
observation; no screenshot-only quantity or persistence claim is made.

## Changed files and suggested user-managed commits

Auth slice: `Step 5: authenticate owners and isolate shared demo reset (D13 D14 D15)`

- backend/.env.example (new)
- backend/requirements.txt
- backend/app/config.py
- backend/app/database.py
- backend/app/main.py
- backend/app/models/models.py
- backend/app/schema_upgrade.py
- backend/app/services/auth.py (new)
- backend/app/services/access.py (new)
- backend/app/routers/auth.py (new)
- backend/app/routers/drawings.py
- backend/app/routers/elements.py
- backend/app/routers/boq.py
- backend/app/routers/demo.py
- backend/scripts/seed_demo.py
- backend/tests/conftest.py
- backend/tests/test_auth_unit.py (new; also viewer migration guard)
- backend/tests/test_auth_http.py (new; also viewer HTTP guards)
- backend/tests/test_known_defects.py
- backend/tests/test_unit_selection.py (owner-aware setup; values retained)
- backend/tests/test_verification_gate.py (authenticated actor assertion)
- docs/DEPENDENCIES.md
- docs/SQLITE_UPGRADE.md

Frontend auth slice: `Step 5: connect account sessions and shared demo UI (D13 D15)`

- frontend/src/AuthContext.tsx (new)
- frontend/src/pages/Login.tsx (new)
- frontend/src/App.tsx
- frontend/src/api.ts
- frontend/src/components/Layout.tsx
- frontend/src/components/Sidebar.tsx
- frontend/src/components/ElementEditor.tsx
- frontend/src/pages/Dashboard.tsx
- frontend/vite.step5.config.ts (new, isolated review only)
- backend/scripts/smoke_step5.py (new, isolated review only)

Requested viewer slice:
`Step 5: improve viewer controls and persist display preferences (F2)`

- frontend/src/components/SVGViewer.tsx
- frontend/src/pages/DrawingDetail.tsx
- frontend/src/types.ts
- frontend/src/api.ts (viewer API)
- frontend/scripts/test_viewer_transform.cjs (new)
- frontend/scripts/test_viewer_controls.cjs (new)
- frontend/scripts/test_step4.cjs (explicit CAD-text toggle)
- backend/tests/test_viewer_preferences.py (new)
- backend/app/models/models.py (viewer field/property)
- backend/app/schemas/schemas.py (viewer request/response)
- backend/app/schema_upgrade.py (viewer column)
- backend/app/routers/drawings.py (viewer save/camera reset)
- backend/tests/test_auth_http.py (viewer HTTP cases)
- backend/tests/test_auth_unit.py (viewer migration guard)
- docs/SQLITE_UPGRADE.md (viewer migration)
- docs/PLAN.md
- docs/reports/step5.md
- PROJECT_STATUS.md

Shared files require appropriate hunk staging if separating commits. These are
suggestions only; no staging/commits by agent. Exclude preexisting tracked Python
3.14 bytecode, database/runtime artifacts and real secrets. All agent tests used
Python 3.12. No new packages for viewer improvements.

## Acceptance and limits

| Criterion | Status |
| --- | --- |
| D13/D14/D15 fixed; markers removed after strict XPASS | Met, user evidence |
| Hashes, invalid/expired JWTs, production secret validation | Met in tests |
| Cross-user drawing/element routes return 404 | Met in user HTTP suite |
| Demo reset preserves private users/drawings | Met in tests/live HTTP |
| Authenticated actors and configured CORS | Met in user HTTP suite |
| Full pytest with no known-defect xfails | Met: user 103 passed in 22.13s |
| Final frontend build, zero TypeScript errors | Met |
| Live two-user isolation/Try demo | Met: user transcript |
| Auth browser refresh/logout/isolation | User-confirmed |
| Viewer controls/label layout and DB preferences | Automated guards pass |
| Latest local viewer review | User reports working after restart; individual control results not separately supplied |
| Merge/tag step5-auth-safety | User-managed, not performed by agent |

JWTs last 60 minutes by default. Logout clears the browser token but cannot revoke
a copied JWT before expiry. localStorage needs protection from script injection.
No rate limiting, password recovery, email verification, per-visitor demo privacy
or broad production-security certification is claimed. CAD grouping limits remain
in Step 4's report. No detection/quantity formula changes in these follow-ups.

READY FOR REVIEW: Step 5.


## Final user follow-up - 2026-12-10

The first restart attempt failed with WinError 10048 because port 8015 remained
occupied. No agent tool could see the listener; the user was given a PowerShell
command that checked the uvicorn/app.main:app/--port 8015 command line before
stopping that review process. The user subsequently reported "done works properly".
Record this as user confirmation that the restarted local review flow is working.
It is not agent-observed browser evidence or a separately supplied outcome for
every new toggle. Automated results remain 103 passed, zero xfails; viewer checks
and build remain green. Step 5 is ready for user review/commit/merge. No Git writes
or Step 6 work were performed by the agent.


## User-requested upload and rename usability follow-up - 2026-12-10

The screenshot showed a selected DXF but the name field and submit control clipped
by the file card. Source inspection identified the full-height, vertically centred
flex page and shrinkable overflow-hidden card. Dashboard Rename/Delete actions
were separately hidden with opacity-0 until hover. These are frontend-only fixes;
backend/auth/detection/quantity source is unchanged from the 103-pass revision.

Implemented:

- Upload page uses natural document height in the scrollable main area, without
  the constrained h-full/justify-center flex layout. Compact selected-file details
  leave room for the name and visible Upload & continue button. Enter remains
  supported as an optional standard form action.
- Drawing name has an associated visible label, filename-based default, editable
  before upload, and a Save name button on the uploaded confirmation screen.
  Start analysis saves any changed name first through the real PATCH API.
- Explicit Choose DXF file, Change file and Remove controls. Empty/unsupported files
  and multi-file drops are rejected locally; content/size limits stay authoritative
  on the server. Removing a file resets the native picker for same-file reselection.
  Custom names are retained across file changes; autogenerated names update.
- Upload, save and processing states disable duplicate actions. Errors are visible;
  successful upload uses the stored server response. Processing error status is
  shown rather than claiming a completed analysis. The workflow correctly explains
  that elements must be reviewed before BOQ generation.
- Dashboard Rename/Delete actions are always visible text buttons. Rename has
  labelled input and Save/Cancel; failures keep the draft open. Delete confirmation
  has busy/error feedback. Names remain clickable to open a drawing. The table
  scrolls horizontally rather than hiding its actions on a narrow main area.
- Main flex content uses min-w-0. Shared-demo entry on the upload page now uses the
  existing authenticated demo switch after confirmation instead of calling the
  demo-only sample endpoint as a private user. It never uploads the selected file
  into demo. Removed the duplicate demo-reset button in How it works.
- Corrected Dashboard's misleading BOQs Generated label: its existing count of
  processed drawings now reads Processed Drawings. No aggregation logic changed.

Tests first, from frontend:

```powershell
node scripts/test_upload_usability.cjs
```

Before fixes: exit 1, AssertionError: Upload page must grow/scroll, not shrink and
clip its form. The initial MemoryRouter SSR harness emitted useLayoutEffect
warnings; it was replaced with the actual StaticRouter for server rendering and
still failed the intended clipping assertion. No warning filtering, hook mocks,
API mocks or simulated successful requests were used.

The guard checks non-constrained page layout, explicit upload/name/picker controls,
native File validation (valid uppercase DXF, empty file, wrong extension), and
always-visible accessible drawing actions. It is a server-render/layout-contract
check, not an actual screenshot, click or database-persistence observation.

Final commands from frontend, all exit 0:

```powershell
node scripts/test_upload_usability.cjs
node scripts/test_viewer_controls.cjs
node scripts/test_viewer_transform.cjs
node scripts/test_step4.cjs
npm run build
```

Actual final output:

```text
PASS: upload form grows without clipping, explicit upload/name controls, file validation and always-visible drawing actions.
PASS: accessible zoom/fit/theme controls, quiet defaults, selected-label priority and collision-free dense labels.
PASS: rendered CAD origin stays in viewport; offset bounds reflect correctly; zoom keeps the viewport centre.
PASS: measurement units/provenance, Rule match score, INSERT child, circle, arc and upright text server rendering.
vite v5.4.21 building for production...
1641 modules transformed.
dist/index.html                   0.49 kB | gzip:  0.33 kB
dist/assets/index-DzPusyva.css   27.30 kB | gzip:  5.52 kB
dist/assets/index-DxKpC8sm.js   304.20 kB | gzip: 95.02 kB
built in 6.24s
```

Zero TypeScript errors. `git diff --check` passes after removing trailing whitespace
from the deleted duplicate control. Backend files/dependencies unchanged in this
follow-up: preceding user result of 103 passed / zero xfails is retained, not
claimed as rerun. No full suite was retried in the blocked sandbox.

Files changed in this follow-up:

- frontend/src/pages/NewDrawing.tsx
- frontend/src/pages/Dashboard.tsx
- frontend/src/components/Layout.tsx
- frontend/scripts/test_upload_usability.cjs (new)
- docs/reports/step5.md
- docs/PLAN.md
- PROJECT_STATUS.md

Suggested user-managed commit:
`Step 5: expose upload and rename actions without clipping (UI)`

Manual browser acceptance remains unverified: refresh /new, select a file, rename
using the visible field, click Upload & continue (without Enter), optionally Save
name on confirmation, then Start analysis. Return to Dashboard, use the visible
Rename/Save buttons and refresh to confirm the stored name. Check the shorter
window can scroll to all controls; use Cancel and error paths. Try shared demo
should confirm the account switch. Existing APIs persist upload/rename/process;
this follow-up adds no new backend endpoint or fake success behavior. No Git writes,
server starts, external requests or production DB operations by the agent.

READY FOR REVIEW: Step 5 - upload/rename UI confirmation outstanding.


## Upload/rename user confirmation - 2026-12-10

After the refresh/test instructions for the updated upload and rename controls,
the user replied "done works properly". Record this as user confirmation of the
local UI flow, not agent-observed browser evidence or a separate transcript of
every error path. Existing numerical evidence remains 103 backend tests passing,
four Node UI checks passing and the frontend build passing. Step 5 is ready for
user review/commit/merge. No Git writes or Step 6 work performed by the agent.

READY FOR REVIEW: Step 5.
