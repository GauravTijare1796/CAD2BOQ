# Reproducible evaluation

Run offline from backend with Python 3.12:

```powershell
.\.venv312\Scripts\python.exe benchmark/generate_benchmark.py
.\.venv312\Scripts\python.exe benchmark/evaluate.py
.\.venv312\Scripts\python.exe benchmark/evaluate.py --strict-all
```

The default evaluator fails for a failed clean quantity gate, execution errors
or unregistered real DXFs. It can exit zero while messy cases mismatch.
`--strict-all` also fails for mismatches: currently exit 1 for 15 messy cases.
Read report.md and individual rows, never exit status alone. Neither script
uses a database, server or external endpoint.

Seed 1729 produces 40 DXFs: five base layouts with eight variants each, not
40 independent layouts. Groups stay in one split (24 train, 8 validation,
8 test); these labels do not imply model training. Variants cover mm/cm/m/feet/
unitless, rotations, recognized prefixed layers, unmapped layers, line/block/
leaf-and-arc doors, duplicate and double-line walls. Twenty cases are clean,
five have provisional units, fifteen are messy.

Truth comes from generator parameters and explicit physical formulas, without
application imports. For the 9 m by 4 m layout: five wall centrelines total
2*9+3*4=30 m; assumed height 3 m and thickness 0.23 m give gross volume
20.7 m3. Two rooms total 36 m2; two doors and two windows. Openings are not
deducted from gross volume. Double-line variants represent five physical walls;
counting ten is a measured failure.

Actual parser, detector and calculator run before correction. Independent
maximum-cardinality one-to-one matching uses metre-space geometry. Walls:
Hausdorff <=0.05 m and relative length error <=5%. Openings: bbox edges
<=0.05 m. Rooms: IoU >=0.90 and centroid distance <=0.05 m. Quantity tolerance:
absolute 0.0001 m3/m2; counts exact. Raw errors compare returned calculator
quantities (which may already be rounded); four-decimal display errors are also
reported. Undefined metrics and zero-base percentage errors are N/A.

manifest.csv records provenance, permissions, groups, units, splits, expected
totals and DXF/annotation SHA-256 checksums. Truth JSON includes element geometry.
results.json retains predictions, matches, measurement/formula traces, runtime
versions and production source hashes. CSVs retain per-drawing metrics/errors;
report.md separates clean, provisional, messy and real strata. Tests check byte
reproducibility across two directories, matching, checksums and failure retention.

Real N=0: real-world performance has not been evaluated. Follow real/README.md
for permissioned intake and independent annotations. No new dependency is needed.
Do not tune production logic to conceal benchmark failures.
