# CAD2BOQ — status ledger (update after every step)

Environment: Python 3.12, pytest. Run `cd backend && python -m pytest`.

| Step | Scope | Status | Test result when finished |
|------|-------|--------|---------------------------|
| 1 | Safety-net tests (16 passing + 16 xfail defects D01-D16) | DONE | 16 passed, 16 xfailed |
| 2 | Upload hardening D01 D02 D03 D04 D16 | DONE (tag step2-upload) | 31 passed, 11 xfailed |
| 3 | Verification gate + audit: D05 D06 D09 D12 | TODO | expect 0 xfail for those 4 |
| 4 | Units, detection, viewer: D07 D08 D10 D11 + frontend F1-F4 | TODO | |
| 5 | Auth, CORS, demo reset: D13 D14 D15 | TODO | |
| 6 | Benchmark + evaluation script | TODO | |
| 7 | Rules engine, rate table, cost, BOQ versions | TODO | |
| 8 | Validation report, layer-mapping UI, geometry cleanup | TODO | |
| 9 | PDF export, PostgreSQL, Docker | TODO | |
| 10 | Optional: DWG (ODA), LightGBM layer classifier, image spike | TODO | |

Cut order if time runs out (cut from the END): 10 -> PDF export -> classifier. Steps 1-8 are a defensible product.

Remaining defects: D05 D06 D07 D08 D09 D10 D11 D12 D13 D14 D15.
Frontend defects (no backend test): F1 units label wrong, F2 viewer hides blocks/circles/arcs/text,
F3 defaults shown as if extracted, F4 "confidence" is a fixed rule score, F5 check door #2 position in scripts/generate_sample_dxf.py.
