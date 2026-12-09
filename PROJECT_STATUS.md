# CAD2BOQ — status ledger (update after every step)

Environment: Python 3.12, pytest. Run `cd backend && python -m pytest`.

| Step | Scope | Status | Test result when finished |
|------|-------|--------|---------------------------|
| 1 | Safety-net tests (16 passing + 16 xfail defects D01-D16) | DONE | 16 passed, 16 xfailed |
| 2 | Upload hardening D01 D02 D03 D04 D16 | DONE (tag step2-upload) | 31 passed, 11 xfailed |
| 3 | Verification gate + audit: D05 D06 D09 D12 | DONE (user: tag step3-verification-gate) | 46 passed, 7 xfailed |
| 4 | Units, detection, viewer: D07 D08 D10 D11 + F1-F5 | READY FOR REVIEW; live/browser pending | 71 passed, 3 xfailed (user terminal) |
| 5 | Auth, CORS, demo reset: D13 D14 D15 | TODO | |
| 6 | Benchmark + evaluation script | TODO | |
| 7 | Rules engine, rate table, cost, BOQ versions | TODO | |
| 8 | Validation report, layer-mapping UI, geometry cleanup | TODO | |
| 9 | PDF export, PostgreSQL, Docker | TODO | |
| 10 | Optional: DWG (ODA), LightGBM layer classifier, image spike | TODO | |

Cut order if time runs out (cut from the END): 10 -> PDF export -> classifier. Steps 1-8 are a defensible product.

Remaining known-defect xfails: D13 D14 D15.
F1-F5 implemented in Step 4: units/provenance labels, rendered CAD symbols,
Rule match score, demo door position. Browser acceptance remains unverified.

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


## RESUME - Step 4 review checkpoint (2026-12-09)

- Branch confirmed read-only as fix/units-detection on resumption. Earlier branch
  observations changed to main and triggered editing pauses. All Git writes remain
  user-managed; none were run by the agent.
- Step 3 merged/tagged per user. Step 4 D07/D08/D10/D11 markers removed only after
  user-supplied strict XPASS output. Only D13/D14/D15 remain marked.
- User full-suite evidence for the preceding revision: 69 passed, 3 xfailed,
  1 warning in 8.77s. Full pytest must not be rerun in the agent sandbox: Windows
  asyncio socketpair initialization blocks there. Final review then restored
  preexisting polyline opening-width extraction with two additional guards.
- Final focused result: 21 passed, 1 warning in 0.83s. User final full-suite
  evidence: 74 collected; 71 passed, 3 xfailed, 1 warning in 10.79s under Python
  3.12.10. Only D13/D14/D15 remain expected failures; no unexpected failures.
- Final npm build passed: zero TypeScript errors; component server-render checks
  passed for units/provenance, rule score, INSERT children, curves and upright text.
- Disposable-DB synchronous tests cover persisted unit choice, review/edit reset,
  stale/final-output gates, fresh-session persistence and idempotent schema upgrade.
- No server was started, cad2boq.db was not opened, no external endpoint was
  contacted, and no dependencies were added by the agent in Step 4.
- User reports the local flow is working ("all good") after receiving both launch
  commands. Detailed live HTTP/browser checks remain unverified without a transcript
  or individual checklist results. Manual isolated smoke
  command, review Vite configuration, checklist, exact results, changed source files
  and suggested commits are in docs/reports/step4.md.
- Exclude tracked Python 3.14 __pycache__ artifacts from source commits; runtime
  cleanup remains user-managed. No Step 5 work has started.

READY FOR REVIEW: Step 4 - live/browser gates outstanding.
