# CAD2BOQ — rules for any AI coding agent (Codex, Kiro, Antigravity)

## What this project is
Web app that turns a 2D architectural DXF into an auditable Bill of Quantities.
Principle: **AI interprets. Geometry calculates. Rules map. Humans verify.**
No ML/LLM may ever produce a measurement or quantity. Every BOQ number must trace:
CAD entity -> detected element -> measurement -> formula -> quantity -> BOQ line.

## Environment
- Python 3.12 (NOT 3.14). Node 20+. Backend: FastAPI, SQLAlchemy, ezdxf, shapely, openpyxl. Frontend: React 18, TS, Vite, Tailwind.
- `cd backend && python -m pytest` must be green before and after every task.
- `cd frontend && npm run build` must show 0 TypeScript errors for any task touching the frontend.

## How to work (read before every task)
1. ONE task per session. Stop when its acceptance criteria are met. Do not start the next task.
2. Read `PROJECT_STATUS.md` first, update it last.
3. Tests first. Known defects already have a failing test in `backend/tests/test_known_defects.py`
   marked `xfail(strict=True)`. Fix the code, run pytest, then DELETE that test's marker so it becomes a permanent guard.
   Never delete a marker without fixing the defect.
4. Do not change existing calculation or detection logic except to fix the defect named in the task.
5. Expected values in tests are hand-calculated (see `tests/dxf_factory.py`). Never derive an expected value by running the code under test.
6. No stubs, mocks or fake buttons. Every UI action must persist to the database and survive a page refresh.
7. Tests use an isolated temp DB and upload folder (`tests/conftest.py`). Never touch `cad2boq.db`. Never put client text in a file path.
8. New dependency: say why, and record name+version in `docs/DEPENDENCIES.md`.
9. One defect/feature = one commit on its own branch. Commit message: `Step N: <what> (<defect ids>)`.
10. Final report must contain: files changed, exact commands run with real output, remaining failures,
    acceptance criteria met/not met. Never claim success from screenshots alone. If something cannot be done, say so.
11. If a test you wrote passes immediately when it should fail, the test is wrong — fix the test (this happened once: SQLite reuses row ids after delete).

## Module boundaries
`cad_engine` (parse/detect) -> `quantity_engine` (formulas) -> `boq_engine` (rules/export).
Routers only orchestrate; no geometry or quantity maths in routers.

## Honesty rules (the project is examined by an external)
- Never write a claim in code, UI or report that is not built and measured.
- "Confidence" in UI must read "Rule match score" until a trained model exists.
- Assumed values (wall height 3.0 m, thickness 0.23 m, door/window sizes) must be shown as "assumed", never as extracted.
