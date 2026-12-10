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
