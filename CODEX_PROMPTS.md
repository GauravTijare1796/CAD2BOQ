# Paste-ready prompts for Codex (Steps 3-10)

HOW TO USE
1. Put AGENTS.md and PROJECT_STATUS.md in the project root (next to backend/ and frontend/), and the Step 1+2 files in place.
2. Per step: `git checkout -b <branch>`, open a NEW Codex session, paste the prompt (it already says "read AGENTS.md").
3. Merge only when pytest + npm run build are green AND you tried the browser checklist. Then tag, then update PROJECT_STATUS.md.
4. If Codex runs out of credits mid-step: commit what is green, start a new session, and say "continue step N; read PROJECT_STATUS.md and run pytest to see where things stand".

Common footer — add this to the END of every prompt:
> Read AGENTS.md first. Run the existing tests before changing anything and tell me the result. Do only this step. Run pytest (and npm run build if you touched the frontend) and show the real output. List files changed and any acceptance criterion not met. Stop after this step.

---

## STEP 3 — Verification gate + audit (branch fix/verification-gate)  [D05 D06 D09 D12]
Fix defects D05, D06, D09, D12 (tests exist in backend/tests/test_known_defects.py).
1. BOQ generation and Excel export count ONLY elements with status verified or modified (later also manually-added). Rejected and pending are excluded.
2. If ANY element is still pending, `GET /drawings/{id}/boq` and `GET /drawings/{id}/export/excel` return 409 with JSON `{"detail": "...", "pending_element_ids": [...]}`. Frontend: BOQView shows a clear banner "N elements still need review" with a button to Verification, never a blank page.
3. `PATCH /elements/{id}`: set status `modified`, recalculate the QuantityCalculation from the new measurements (via QuantityCalculator, not in the router), write an AuditLog row action="edit" with before/after JSON, performed_by from request.
4. Split generate from read: add `POST /drawings/{id}/boq/generate` (creates the BOQ rows) and make `GET /boq` a pure read that never deletes or writes. Editing, verifying or rejecting an element marks the BOQ stale (add `boq_stale` flag on Drawing); frontend shows "BOQ out of date - regenerate".
5. Update existing tests ONLY in their setup: call `verify_all(client, id)` (in tests/conftest.py) before reading the BOQ.
Acceptance: markers for D05 D06 D09 D12 removed, pytest green. Browser: upload -> process -> open BOQ (409 prompt) -> verify all -> generate BOQ -> edit a wall height -> BOQ shows stale -> regenerate -> new quantity. Add tests: reject excludes element; edit recalculates quantity; export 409 lists pending ids.

## STEP 4 — Units, detection, viewer (branch fix/units-detection)  [D07 D08 D10 D11, F1-F4]
Backend:
- D07: header $INSUNITS missing/0 -> assume metres, set unit_confident=False (never silently mm). Add `POST /drawings/{id}/unit` {unit: mm|cm|m|ft} that stores the user's choice, sets unit_confident=True and re-runs detection (elements verified before are reset to pending; warn in the response).
- D08: derive rooms from walls using areas converted to METRES before comparing thresholds.
- D10: parser stores a `points` bounding box (4 corners) for INSERT, and points for CIRCLE/ARC (sampled polyline) and TEXT (position + height).
- D11: group the entities of one door/window symbol (same layer, touching/overlapping bounding boxes, leaf line + swing arc, block insert) into ONE element. Test: line+arc door counts 1; two doors 1 m apart count 2.
- Add tests proving the same plan drawn in mm, cm, m and ft gives equal wall volume and room area (hand-calculated: 30 m wall x 3 x 0.23 = 20.7 m3; rooms 36 m2).
Frontend:
- F1: every measurement shows its own unit (m, m2, m3, nos). F2: SVGViewer renders INSERT, circle, arc, text. F3: each value tagged extracted / assumed (default) / user-entered. F4: rename "Confidence" to "Rule match score" everywhere. F5: check door #2 in scripts/generate_sample_dxf.py lies on a wall inside the plan; fix if not (update the expected values in tests ONLY if the geometry change requires it and explain why).
- Unit selector banner shown when unit_confident is false.
Acceptance: D07 D08 D10 D11 markers removed, pytest + npm build green; browser: unitless sample shows banner, choosing m gives walls; a block door is visible in the viewer.

## STEP 5 — Auth, CORS, demo reset (branch feat/auth-safety)  [D13 D14 D15]
- JWT register/login (passlib[bcrypt] or argon2, PyJWT). Add `owner_id` to Drawing; EVERY drawings/elements/boq/export route requires a token and filters by owner. User B gets 404 (not 403) for user A's drawing.
- CORS: allow-list from settings (`CORS_ORIGINS`, default http://localhost:5173), no "*".
- Demo: `/demo/reset` only deletes and re-seeds the demo drawing owned by a demo user; add a "Try demo" login button for the viva. Never drop tables.
- Secret key from env var; fail startup in non-debug mode if it is the default.
- Update `tests/conftest.client` to log in a test user; add isolation tests (cross-user GET/PATCH/DELETE/export all 404) and an expired/invalid token test.
- Frontend: login/register pages, token in memory + localStorage, Axios interceptor, redirect to login on 401, logout.
Acceptance: D13 D14 D15 markers removed, all tests green, browser: two accounts cannot see each other's drawings.

## STEP 6 — Benchmark + evaluation (branch feat/benchmark)
Create `backend/benchmark/`:
1. `generate_benchmark.py`: ezdxf generator producing 40 parametric plans: units mm/cm/m/unitless, standard and messy layer names (A-WALL, WALL_EXT, LAYER_1), doors as lines/blocks/line+arc, duplicate lines, double-line walls, rotated plans. Each plan writes `ground_truth.json` with counts and quantities derived by HAND-WRITTEN formulas from the generator parameters, never from the app. Include a fixed random seed.
2. `manifest.csv`: drawing_id, source (synthetic|real), licence/permission, units, split (train|val|test; all variants of one plan in the same split), checksum, expected wall volume/room area/door/window counts.
3. `real/` folder + README: where teammates drop 15-25 real DXFs, each needs a manifest row with source and permission, and a hand-made ground_truth.json (count walls/doors/windows by eye, and measure at least the total wall length with a tape/CAD measure).
4. `evaluate.py`: runs the pipeline on every drawing (before any human correction), prints per-element-type precision, recall, F1 and per-quantity absolute and % error, and writes `benchmark/report.md`. Never one blended accuracy number. Report synthetic and real separately.
Acceptance: `python benchmark/evaluate.py` runs end to end; quantity error is 0 on clean geometry; failures are listed per drawing (do not hide them).

## STEP 7 — Rules engine, rates, cost, BOQ versions (branch feat/rules-cost)
- DB models BOQTemplate, BOQRule, BOQVersion; BOQItem gets rate, amount, category, rule_id, calc_status.
- Seed default Indian rules: brick masonry (m3), plaster (m2, both faces), flooring (m2), doors, windows, paint (m2). Add wall opening deduction: net masonry = gross - sum(door/window area x wall thickness) for openings on that wall; test with hand calculation.
- Formula evaluation with `simpleeval` (sandboxed); reject `__import__`, attribute access and function calls at rule creation. Test injection strings.
- Rate table: editable unit rates per BOQ line, Amount = Quantity x Rate, category subtotals, grand total, optional manual items (site clearance, contingency %). Sample rates are clearly labelled "SAMPLE RATES - replace with your local DSR/CPWD schedule" with a source and date field.
- BOQ generation creates an immutable BOQVersion snapshot; UI lists versions and shows a diff between two versions. Excel export reads from the stored version and must match it exactly (test it).
Acceptance: injection test, rate x qty = amount test, version diff test, Excel equals stored version.

## STEP 8 — Validation report, layer mapping, geometry cleanup (branch feat/validation)
- Geometry cleanup: merge duplicate/overlapping wall lines within a tolerance (no double-counting; test with a plan with every wall drawn twice), snap near endpoints, estimate thickness from parallel line pairs when present, attach TEXT/MTEXT room labels to room polygons.
- Validation pipeline writing a `validation_flags` table: gaps between wall endpoints, room with no door, tiny wall segments, missing dimensions, unmapped layers. ADVISORY ONLY: it may never change a quantity.
- Layer-mapping UI: for non-standard layers (e.g. LAYER_01) let the user map layer -> wall/door/window/room and re-run detection; the mapping is stored per drawing.
- Show flags as badges in DrawingDetail and Verification.
Acceptance: a messy plan (duplicate lines, gap, custom layers) gives correct wall length after mapping; validation flags listed; flags never alter BOQ.

## STEP 9 — PDF export, PostgreSQL, Docker (branch feat/release)
- PDF export of BOQ + cost summary (ReportLab), generated from the stored BOQVersion.
- Alembic migrations; run the same test suite against PostgreSQL (docker) as well as SQLite.
- Dockerfile for backend and frontend and `docker-compose.yml` (backend, frontend, postgres). Local venv + npm must still work.
- End-to-end test script: upload -> process -> verify all -> generate -> cost -> export Excel and PDF.
Acceptance: `docker compose up` starts everything; e2e test green.

## STEP 10 — OPTIONAL (only after steps 1-9 are done)
Pick ONE at a time, each with its own evaluation:
(a) DWG input: call the ODA File Converter CLI as a pre-parse stage DWG->DXF; clear error if not installed; test with paired DWG/DXF.
(b) LightGBM classifier for entities on non-standard layers: features = geometry + layer tokens, trained on benchmark TRAIN split, evaluated on the held-out TEST split, auto-fallback to rules when probability < 0.7. ML only CLASSIFIES; it never produces a quantity.
(c) Image detection spike, 3 days hard stop: YOLO for doors/windows on a public dataset, results shown as editable detections. If not working at day 3, present as future work.
