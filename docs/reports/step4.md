# Step 4 — Units, detection and viewer

Review checkpoint: 2026-12-09. Scope: D07/D08/D10/D11 and F1–F5 only.
All Git writes remain user-managed. Step 5 has not started.

## Result and evidence boundaries

The implementation and focused checks are complete. The user supplied a full-suite
result of **69 passed, 3 xfailed, 1 warning in 8.77s** for the preceding revision.
Final review subsequently added two regression guards and restored polyline opening
width extraction. The resulting focused suite is **21 passed, 1 warning in 0.83s**.
The user subsequently ran the final revision under Python 3.12.10: **71 passed,
3 xfailed, 1 warning in 10.79s**, with 74 tests collected. Only D13/D14/D15
remain expected failures. This is user-supplied terminal evidence.

The final frontend build and component server-render checks pass. Actual live HTTP
and browser checks remain **unverified**. Server rendering does not prove browser
layout, hit targets, refresh behavior or downloads. Manual instructions follow.

No production database was opened, no server was started, no external endpoint was
contacted, no dependencies were added, and no Git write commands were run by the
agent during Step 4. Earlier baseline attempts hung in the sandbox's Windows
asyncio socketpair initialization, before the health request could run. The user
explicitly requested that the full suite not be retried in this sandbox.

## Implemented behavior

- Unknown/missing/zero INSUNITS uses provisional metres, with unit_confident false,
  a parser warning and a visible selector. Final BOQ reads/generation/export are
  blocked until units are confirmed. Explicit choices are restricted to mm/cm/m/ft.
- POST /drawings/{id}/unit persists unit_override and reruns detection. Previously
  reviewed/edited elements reset to pending; previous BOQ rows are invalidated and
  the response warns about discarded reviews/edits. The override survives another
  process command and a fresh SQLAlchemy session.
- Room thresholds compare physical square metres. The reference plan has wall
  length 9+4+9+4+4=30 m, volume 30*3*.23=20.7 m3, and room area 5*4+4*4=36 m2,
  for all four declared units, with and without explicit room polygons.
- Raw CAD coordinates retain eight decimal places instead of four. This avoids
  premature feet-coordinate rounding (which previously yielded 36.0002 m2).
  Final stored lengths/areas/quantities retain their existing four-place rounding.
  Assertions use absolute tolerance 1e-4; reference expected values are unchanged.
- INSERT has four transformed axis-aligned bounding corners and supported virtual
  child geometry. Circle/arc display samples include endpoints/cardinal extrema;
  text includes insertion points and height. SVG renders children, curves, upright
  text, and closed polylines; stroke width scales with the viewport extent.
- Touching/overlapping same-layer opening boxes form one connected symbol. Source
  handle lists are retained in properties and exposed by traceability. Separate
  symbols with pivots 1 m apart remain separate in the tested 0.9 m leaf fixture.
  Arc radius or supported line/polyline geometry can provide opening width;
  otherwise defaults remain labelled as assumed.
- Measurement labels show their own m/m2/m3/nos units, independent of CAD units.
  Linear dimension values normalize to metres; angular values retain degrees.
  Extracted/default/user-entered provenance is persisted and displayed; editing
  only changes provenance for values actually changed. Unit provenance distinguishes
  the header from an explicit user choice.
- All visible score badges say Rule match score. Dashboard's unsupported claim of
  100% mathematical confidence was removed.
- Demo door #2 moved from (8500,0)–(9500,0) to (7000,0)–(8000,0), wholly on the
  9000 mm bottom wall. Door count and width remain two and 1000 mm respectively;
  wall length and room area did not change. No reference expectation was changed.
- The existing idempotent SQLite upgrade adds nullable unit_override. Tested only
  on disposable databases; see docs/SQLITE_UPGRADE.md. Alembic remains Step 9.

## Tests-first record and commands

Commands below use backend/.venv312 (Python 3.12.10). Commands are shown from their
stated working directory. No full-suite success is attributed to the agent.

From backend:

```powershell
.\.venv312\Scripts\python.exe -m pytest tests/test_units_detection_unit.py -q
```

Initial result: 8 failed, 3 passed, 1 warning in 0.98s. Some failures exposed missing
cm/ft fixture scaling rather than production defects. The fixture was corrected
first; all prior expectations were retained. Rerun before production changes:
**6 failed, 5 passed, 1 warning in 1.09s**. Failures included provisional units,
metre room derivation, duplicate doors, missing block points and feet precision.
Existing cases that already worked served as equivalence controls, not claimed
red-to-green defects.

```powershell
.\.venv312\Scripts\python.exe -m pytest tests/test_unit_selection.py -q
```

Before implementation: **3 failed, 1 warning in 0.61s**, for the missing unit gate,
request schema/selection behavior and legacy column upgrade.

```powershell
.\.venv312\Scripts\python.exe -m pytest tests/test_units_detection_unit.py tests/test_unit_selection.py -q
```

Intermediate checks: 14 passed in 0.40s; 18 passed in 0.49s; 19 passed in 0.67s
(each with the existing Starlette warning). A dimension-specific red test first
showed 2000 rather than 2 metres; the corresponding run had 1 failed / 17 passed.

The user ran the four original defect tests in their own terminal:

```powershell
.\.venv312\Scripts\python.exe -m pytest tests/test_known_defects.py -k "unitless_drawing or metre_drawing_without or block_door or door_made"
```

User-supplied actual output: **4 failed, 12 deselected, 1 warning in 0.84s**.
Each failure was XPASS(strict) for D07/D08/D10/D11. Only these four markers were
then removed. D13/D14/D15 markers remain.

User's subsequent full-suite command:

```powershell
.\.venv312\Scripts\python.exe -m pytest
```

User-supplied actual output (72 collected): **69 passed, 3 xfailed, 1 warning in
8.77s**. The pasted prompt had path/escape formatting artifacts; the test summary
and Python version were explicit. This command spelling is the requested command,
not a claim that the malformed pasted path was executed literally.

Final review identified a regression introduced by the new width helper:

```powershell
.\.venv312\Scripts\python.exe -m pytest tests/test_units_detection_unit.py -k opening_polyline -q
```

Before the corrective change: **2 failed, 15 deselected, 1 warning in 0.41s**;
door/window polylines used default .9/1.2 instead of hand-defined 1.1/1.5 m widths.
Restored endpoint-based extraction. Final combined focused command above:
**21 passed, 1 warning in 0.83s**. The user then ran `.\.venv312\Scripts\python.exe -m pytest` from backend:
**74 collected; 71 passed, 3 xfailed, 1 warning in 10.79s** (Python 3.12.10,
pytest 9.2.0). Xfails are D13 authentication, D14 CORS and D15 demo reset.
There are no unexpected failures in that supplied output.

From frontend:

```powershell
npm run build
node scripts/test_step4.cjs
```

Final actual output, both exit 0:

```text
> tsc -b && vite build
vite v5.4.21 building for production...
1639 modules transformed.
dist/index.html                   0.49 kB | gzip:  0.33 kB
dist/assets/index-DEIT3gt8.css   28.64 kB | gzip:  5.61 kB
dist/assets/index-CjveL5JH.js   290.49 kB | gzip: 90.73 kB
built in 3.93s
PASS: measurement units/provenance, Rule match score, INSERT child, circle, arc and upright text server rendering.
```

No TypeScript errors. The component check uses installed TypeScript/React to load
and server-render real components; no application/API actions are stubbed.

The smoke helper's argument/import path was checked without starting a server:
from backend, `.\.venv312\Scripts\python.exe -m scripts.smoke_step4 --help`
exited 0 and printed usage/options for -h and --serve. This is not HTTP evidence.
From frontend, `npx --no-install vite build --config vite.step4.config.ts` exited 0:
1639 modules transformed; the same artifacts above; built in 3.39s. This validates
loading the review configuration without starting a dev server or running HTTP.

From root: `git diff --check` exited 0 with no output. Read-only branch observations
initially confirmed fix/units-detection, later reported main and caused editing
pauses. The user restored the branch; the 2026-12-09 resumed check confirmed
fix/units-detection before the final corrective edit. No Git writes were performed.

## Manual live HTTP and browser checklist — unverified

The sandbox's known asyncio socketpair block prevents claiming a live run. A new
manual helper uses a fresh temp DB/uploads/samples, refuses an occupied loopback
port, uses httpx trust_env=False with redirects disabled, and stops its child server
in finally. Its HTTP flow has not been executed here. The default Vite config is
unchanged; the review config routes only to this disposable server.

In terminal A, from backend:

```powershell
.\.venv312\Scripts\python.exe -m scripts.smoke_step4 --serve
```

The script should assert provisional-unit blocking, persisted selection, pending
review, visible block geometry in API data, 20.7 m3 / 36 m2 BOQ quantities, and a
second selection resetting review. Preserve actual output; do not report the
script's expected PASS text as evidence until it runs. It prints a new provisional
browser drawing URL and remains running for review. Server logs/storage are in its
printed disposable directory. No production database/server is used.

In terminal B, from frontend:

```powershell
npm run dev -- --config vite.step4.config.ts
```

1. Open the printed http://127.0.0.1:5174/drawing/{id} URL.
2. Confirm the unknown-unit/metres-assumed banner and two visible block doors.
3. Choose m, confirm the reset warning, and refresh. Units should persist as
   user-entered, five walls should remain, and every element should be pending.
4. Open Verification: length/height/thickness are m, area m2, counts nos; height
   and thickness show assumed (default), and scores say Rule match score.
5. Edit one wall height, save, and refresh; its height provenance should now read
   user-entered while unchanged length/thickness retain their prior provenance.
6. Reconfirm m; verify the edit/reviews reset. Review all and generate BOQ. Check
   20.7000 m3, 36.0000 m2, two doors and two windows.
7. Refresh and verify persistence. Change units again and confirm BOQ requires
   review/regeneration before export. Stop both terminals after review.

Actual browser results, including zoom/pan, remain unverified.

## Changed files and suggested commits

Suggested backend slice:
`Step 4: confirm units and group renderable CAD symbols (D07 D08 D10 D11)`

- backend/app/models/models.py
- backend/app/routers/boq.py
- backend/app/routers/drawings.py
- backend/app/schema_upgrade.py
- backend/app/schemas/schemas.py
- backend/app/services/boq_engine/workflow.py
- backend/app/services/cad_engine/detector.py
- backend/app/services/cad_engine/parser.py
- backend/app/services/element_review.py
- backend/app/services/quantity_engine/calculator.py
- backend/scripts/generate_sample_dxf.py
- backend/tests/dxf_factory.py
- backend/tests/test_known_defects.py
- backend/tests/test_unit_selection.py (new)
- backend/tests/test_units_detection_unit.py (new)
- docs/SQLITE_UPGRADE.md

Suggested frontend/evidence slice:
`Step 4: display units, provenance and CAD symbols (F1 F2 F3 F4 F5)`

- frontend/src/api.ts
- frontend/src/types.ts
- frontend/src/components/ConfidenceBadge.tsx
- frontend/src/components/ElementEditor.tsx
- frontend/src/components/ElementTable.tsx
- frontend/src/components/SVGViewer.tsx
- frontend/src/components/Measurement.tsx (new)
- frontend/src/components/UnitSelector.tsx (new)
- frontend/src/pages/Dashboard.tsx
- frontend/src/pages/DrawingDetail.tsx
- frontend/src/pages/Traceability.tsx
- frontend/src/pages/Verification.tsx
- frontend/scripts/test_step4.cjs (new)
- frontend/vite.step4.config.ts (new; manual isolated review only)
- backend/scripts/smoke_step4.py (new; manual isolated review only)
- docs/PLAN.md
- docs/reports/step4.md (new)
- PROJECT_STATUS.md

These are suggestions only; no commits were made. Tracked Python 3.14 __pycache__
files also appear modified in git status. They are not source changes, were not
used as the test interpreter, and are excluded from the lists above. Do not stage
them or database/runtime artifacts with these slices. Runtime cleanup is
user-managed; the agent has not restored/deleted tracked bytecode.

## Acceptance gate

| Criterion | Status |
| --- | --- |
| D07/D08/D10/D11 repaired; markers removed after user-proven XPASS | Met |
| Four-unit hand-calculated geometry and calculator equivalence | Met, tolerance 1e-4 |
| Persisted choice, fresh-session review reset and stale BOQ behavior | Met in synchronous disposable-DB tests |
| Transformed block, sampled curves/text, grouping and demo door guards | Met in automated tests |
| Preserve polyline opening width extraction | Met in final focused tests |
| Default/extracted/user-entered labels and Rule match score | Implemented; build and component checks pass |
| Full suite with only D13/D14/D15 xfailed | Met: user final 71 passed / 3 xfailed in 10.79s |
| Final npm build: zero TypeScript errors | Met |
| Live isolated unit-selection HTTP flow | Unverified; manual command above |
| Browser banner, block rendering, refresh and edit provenance | Unverified; manual checklist above |
| Step 4 merge/tag | User-managed; not performed |

Limitations: grouping intentionally follows connected same-layer bounding boxes;
overlapping boxes from distinct physical symbols can still be ambiguous. Curves
are sampled for display, not promoted into new wall measurement formulas. Complex
unsupported block children may show only their bounds. Existing measurements need
reprocessing to populate the new provenance metadata; missing historical metadata
is labelled provenance unavailable. No real-world detection accuracy is claimed.

READY FOR REVIEW: Step 4 — live/browser gates outstanding.


## User follow-up � 2026-12-09

After a browser connection-refused screenshot, the user was given both isolated
backend and review-frontend launch commands. The user subsequently replied
"all good". Record this as a user report that the local flow is now working.
No smoke transcript or individual browser-check results were supplied; the agent
has not independently observed those actions. The detailed live/browser rows above
remain unverified rather than treating this brief confirmation as measured evidence
for every acceptance item. Automated test/build results are unchanged. No Step 5
work or Git writes were performed.
