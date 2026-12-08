# START HERE (Windows)

You already have your project folder `v1` (with `backend/` and `frontend/`).
This zip is an OVERLAY: extract it INTO `v1`, choose "Replace files" when asked.
It adds/updates only: backend/app/config.py, backend/app/routers/drawings.py, backend/tests/*,
backend/pytest.ini, backend/requirements-dev.txt, AGENTS.md, PROJECT_STATUS.md, CODEX_PROMPTS.md, docs/, .gitignore.
Nothing else in your project is touched. (Steps 1 and 2 are both included, so you do NOT need the other two zips.)

## 1. Make a backup first
Copy your whole `v1` folder to `v1_backup`.

## 2. Extract this zip into v1 (replace when asked)

## 3. Python 3.12 environment (open a terminal in v1\backend)
    py -3.12 -m venv .venv312
    .venv312\Scripts\activate
    pip install -r requirements.txt -r requirements-dev.txt
    python -m pytest
Expected last line:  31 passed, 11 xfailed
(If `py -3.12` is not found, install Python 3.12 from python.org, tick "Add to PATH", reopen the terminal.)

## 4. Git (terminal in v1)
    git init
    git add .
    git commit -m "v1 baseline + safety net + upload hardening"
    git tag step2-upload

## 5. Try it in the browser
Backend:  cd backend, activate the env, then  python run.py
Frontend: cd frontend, then  npm install  and  npm run dev
Upload the same DXF twice -> two drawings. Upload backend/uploads/sample_corrupt.dxf -> clear error message.

## 6. Continue
Open CODEX_PROMPTS.md. Start with STEP 3: new branch, new Codex session, paste the prompt + footer.
