# Step 7 — rules, rates and stored BOQ versions

## Use the BOQ screen

1. Process the drawing, confirm units and review all elements. Open Bill of Quantities.
2. Select a saved template. The six defaults are illustrative Indian work items:
   masonry, doors, windows, flooring, plaster and paint. Default rates are
   SAMPLE RATES, not a certified CPWD/DSR schedule. Source/date are shown.
3. Associate every accepted door/window with its accepted wall. Dimensions and
   assumed default sizes can be edited in Verification. Association is an explicit
   human choice checked against CAD geometry; no AI measures a quantity.
4. Enter per-rule INR rates, optional manual items and contingency. Manual quantities
   are user-entered. Save configuration, or Save & generate immutable version.
   Unsaved form drafts are identified; only Save writes them to the database.
5. For mappings/formulas or source/date, expand Create / edit rules as a new template.
   Load selected rules into the draft, edit, and Save new template and select it.
   Template edits create a new template rather than mutate an existing snapshot.
6. Choose a stored version and Compare from version. Both selections persist to
   the drawing; refresh restores them. Diff includes quantity/rate/amount,
   description/category/unit/formula/trace, summary and template provenance changes.
7. Export selected version to Excel. This explicitly historical record can be
   exported after live measurements/rates change. It reads only the selected
   stored snapshot. Generic current export retains stale/review gates.

## Arithmetic and audit policy

- Every configured line stores rule ID/formula, input measurements, source element
  IDs/DXF handles, geometry, review status and measurement provenance. A wall may
  produce masonry, plaster and paint as separate traceable outputs.
- Net masonry = (length × height − associated opening area) × thickness.
  Plaster and paint each use two net wall faces. Flooring uses room area; doors
  and windows use reviewed counts. Measurements are metres; CAD coordinates are
  converted from the confirmed drawing unit before spatial checks.
- Formulas permit known measurements, constants and binary + - * / only, with
  dimension checks, 255 characters and 80 AST nodes maximum. Calls, attributes,
  imports, arbitrary names, indexing and powers reject. Constant zero divisors
  reject at creation; variable zero divisors reject on actual inputs.
- Quantities use Decimal, quantized per element to 0.0001 (default half-even).
  Line quantity sums those rounded quantities. Amounts round quantity × rate to
  0.01 with ROUND_HALF_UP. Category subtotals and subtotal sum rounded line amounts;
  contingency rounds subtotal × percent / 100 to 0.01 with ROUND_HALF_UP; grand
  total adds subtotal and contingency. Percent is 0–100.
- Quantity/rate inputs are finite, nonnegative and at most 1e12. Zero rate is valid.
  Duplicate keys and reserved summary/template/manual-* keys reject before
  persistence. Invalid rates/config values return 422 without saving them.
- Configured versions store decimal strings as the authority. The mutable legacy
  BOQItem float projection supports compatibility and is not the source for
  historical cost exports. Excel stores configured decimal strings literally,
  preserving them exactly. These cells are text, not live Excel calculation
  formulas. Untrusted strings are never treated as Excel formulas.
- Legacy generation also snapshots its existing gross/uncosted quantities
  atomically. It does not silently apply opening deductions or sample rates.
  Legacy workbook quantity cells remain numeric for compatibility. Current export
  requires a stored version; an old Step 6 drawing must be regenerated first.

## Geometry limits and assumptions

Opening deduction requires a straight wall represented by two CAD points.
Polyline/curved wall associations stop with an explicit error rather than invent
an opening location. Repeated opening symbols must be separate elements with count
1. Width/height must fit the wall, including sill height. A missing window sill is
assumed 0.9 m and missing door sill 0 m. Default wall height/thickness and opening
dimensions remain assumed unless extraction or user entry provenance says otherwise.

Spatial policy: the nearest opening geometry anchor must be within 0.15 m
perpendicular to its wall, with 0.05 m endpoint tolerance. Wall direction is
canonicalized. Overlapping opening rectangles with intersection area above
1e-8 m2 stop generation. Vertically separated openings can share a horizontal
span. Rejected elements are excluded. Ambiguity requires human review.

SQLite protects snapshot rows with a BEFORE UPDATE trigger, including bulk SQL;
the ORM guard also rejects edits. Deleting a drawing deletes its snapshots to
prevent reassignment when SQLite reuses a drawing ID. There is no version editing
endpoint. This does not protect against an administrator who can drop schema
objects. PostgreSQL database-level parity remains Step 9.

## Final verification

The agent did not open cad2boq.db or start an application server. In backend, run:

```powershell
.\.venv312\Scripts\python.exe -m pytest tests/test_costing_http.py tests/test_verification_gate.py tests/test_core_regression.py -q
.\.venv312\Scripts\python.exe -m pytest
```

Restart backend/frontend through your normal local setup. In the browser: save
a template copy with source/date, opening association, zero rate, manual item
and 5% contingency; refresh and verify all values. Generate two versions with
different rates; select the first, compare to the second and refresh. Confirm the
first is unchanged. Export it and check quantity/rate/amount/category totals
against the selected screen. Edit an element, confirm current data is stale, and
confirm historical export still identifies the selected older version. Report
placement errors rather than assigning an opening to an unrelated wall.

Measured output and outstanding acceptance gates are in reports/step7.md.
