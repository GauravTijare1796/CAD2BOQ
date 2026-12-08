# CAD2BOQ — status ledger (update after every step)

Environment: Python 3.12, pytest. Run `cd backend && python -m pytest`.

| Step | Scope | Status | Test result when finished |
|------|-------|--------|---------------------------|
| 1 | Safety-net tests (16 passing + 16 xfail defects D01-D16) | DONE | 16 passed, 16 xfailed |
| 2 | Upload hardening D01 D02 D03 D04 D16 | DONE (tag step2-upload) | 31 passed, 11 xfailed |
| 3 | Verification gate + audit: D05 D06 D09 D12 | READY FOR REVIEW (user Git; manual download check) | 46 passed, 7 xfailed |
| 4 | Units, detection, viewer: D07 D08 D10 D11 + frontend F1-F4 | TODO | |
| 5 | Auth, CORS, demo reset: D13 D14 D15 | TODO | |
| 6 | Benchmark + evaluation script | TODO | |
| 7 | Rules engine, rate table, cost, BOQ versions | TODO | |
| 8 | Validation report, layer-mapping UI, geometry cleanup | TODO | |
| 9 | PDF export, PostgreSQL, Docker | TODO | |
| 10 | Optional: DWG (ODA), LightGBM layer classifier, image spike | TODO | |

Cut order if time runs out (cut from the END): 10 -> PDF export -> classifier. Steps 1-8 are a defensible product.

Remaining defects: D07 D08 D10 D11 D13 D14 D15.
Frontend defects (no backend test): F1 units label wrong, F2 viewer hides blocks/circles/arcs/text,
F3 defaults shown as if extracted, F4 "confidence" is a fixed rule score, F5 check door #2 position in scripts/generate_sample_dxf.py.

## RESUME — Step 3 review checkpoint (2026-12-08)

- Implementation complete in working tree. Latest Python 3.12 run: **46 passed,
  7 xfailed, 1 warning in 22.19s**. Final npm build passed, zero TypeScript errors.
- D05/D06/D09/D12 fixed; their markers removed only after strict XPASS. Detection
  and calculation formulas and existing expected values remain unchanged.
- Actual isolated HTTP flow and Excel quantities verified. Actual browser review,
  edit, stale export-disable, regeneration and refresh persistence verified before
  interruption. Browser file-save completion remains unverified; reviewer should
  export/open the workbook manually before merge.
- Resumed smoke process was stopped by automatic review for untrusted telemetry
  with an unseen payload. No retry or bypass after rejection. Restored browser
  subsequently timed out. See report for exact evidence and limitations.
- Temporary Vite config removed; review Vite stopped; generated TS build caches ignored.
- No new dependencies; no production database opened by this agent.
- ALL Git writes are user-managed. Suggested commits and exact file lists are in
  docs/reports/step3.md. Exclude tracked Python 3.14 bytecode changes from commits.
- Last read-only root branch observation was main; verify root/branch in your terminal
  before committing. Agent did not run checkout/branch/commit/merge/tag.
- Next: user reviews Step 3 and performs manual download/Git operations, then replies
  continue to authorize Step 4. No Step 4 implementation has started.

READY FOR REVIEW: Step 3.
