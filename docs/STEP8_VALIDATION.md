# Step 8 — cleanup, layer mapping and advisory checks

## Use the screen

Drawing Detail and Verification both show Drawing validation and layer mapping.
Expand Layer mappings / cleanup policy, select a semantic type for nonstandard
layers and choose Save mapping & reprocess. A saved mapping survives reload and
unit changes. Automatic restores the original layer-name rules; Ignore explicitly
suppresses that layer. Keys are exact CAD layer names, never filesystem paths.

Saving reprocesses the original DXF in a transaction. It resets reviews, element
measurement edits and opening-to-wall associations, clears the mutable current
BOQ projection, resets viewer pan/zoom, and marks the current BOQ stale. Review
again before generation. Templates/rates/manual BOQ items and historical immutable
versions remain stored. A failed save rolls back its mapping and generated rows.

Parallel lines are preserved by default. Choose Double-line wall faces only when
the CAD layer represents paired wall faces. This is a user interpretation, not an
automatic claim about the drawing. The displayed thickness then comes from the
face separation and is labelled extracted; default height remains assumed.

Recheck advisory flags stores a new diagnostic result without changing element
measurements, calculations, reviews, quantities or BOQ versions/staleness. Flags
are advisory prompts, not building-code compliance findings. Edits/reviews mark
them out of date until rechecked. The Verification cards show per-element badges.

## Deterministic geometry policy, version 1

- All tolerances below are physical metres; CAD coordinates stay in their original
  units. Header units or the saved user override determine conversion. Unknown
  units remain provisional and still block final approval.
- Same-layer collinear two-point walls with positive overlap are unioned; a
  collinearity residual tolerance of 1e-6 m is used. Exact reversed multi-point
  copies are also deduplicated. Different layers are not silently collapsed.
- Endpoints belonging to different wall entities within 0.010 m snap to a stable
  lexicographically chosen endpoint. Clusters use a bounded radius, not chained
  transitive movement. Closed polylines move both copies of a closing vertex
  together. This is endpoint-to-endpoint snapping, not general curve repair or
  projection onto a wall interior. Adjacent segments are not unioned solely
  because they meet; T junctions are not split into extra wall elements.
- Double-line mode considers coextensive parallel two-point wall faces on the
  same layer, 0.05–0.60 m apart with projected span endpoints within 0.010 m.
  Only mutually unique pairs become a centerline with measured thickness.
  Multiple candidates stay separate and are flagged. Curves, partial-face pairs,
  cyclic copies with different starting vertices and general topology recovery
  remain limitations, rather than guessed measurements.
- Every changed wall retains source handles, original geometries and cleanup
  operations in its properties. Its cleaned length is labelled geometry-derived.
  The original CAD entity type is retained even when the resulting geometry is
  represented as a two-point line. Derived rooms list wall source handles.
- TEXT/MTEXT labels strictly inside exactly one detected room attach as metadata
  with their text handles. Multiple distinct labels are retained and flagged;
  no single name is guessed. Boundary labels are not automatically assigned.
  Labels never change room area or quantity calculations.

## Diagnostic scope

Persisted flags cover unmapped layers, original segments below 0.1 m, missing or
nonpositive dimensions, disconnected wall endpoints, rooms without nearby doors,
unresolved parallel faces, ambiguous thickness/labels and applied cleanup. Gap
checks use a 0.010 m proximity test against other walls; room-door checks use
0.15 m distance to the room boundary. These heuristics are not an exhaustive
architectural validation. Original tiny segments may be merged into longer walls,
so a tiny-segment flag does not claim the segment was necessarily omitted.

Raw-layer and tiny-segment diagnostics need the processing report. Existing Step 7
drawings have no such report until reprocessed. Recheck only assesses the stored
elements/report; it does not secretly rerun geometry cleanup or recalculate a BOQ.

## Benchmark evidence

`backend/benchmark/step8_before.json` captures the pre-cleanup pipeline after exact
checkout bytes were restored. The initial checksum-failure run is retained in
`step8_before_checkout_error.json`. All 80 affected DXF/annotation files matched
their existing manifest hashes after CRLF-to-LF restoration; reference quantities
and checksums were not changed. `.gitattributes` prevents future conversion of
the generated benchmark artifacts.

The raw default pipeline reduced mismatched synthetic drawings from 15 to 10;
all 20 clean cases still pass their quantity tolerance, with zero execution
errors and no detected regressions under the existing matching protocol. The
remaining ten cases require layer semantics or a double-line choice. A separately
labelled configured experiment supplies those choices and has zero mismatches.
It is not raw accuracy. Five unitless cases remain provisional. Real N=0:
real-world performance has not been evaluated.

Run from backend:

```powershell
.\.venv312\Scripts\python.exe benchmark/evaluate.py
.\.venv312\Scripts\python.exe benchmark/compare_step8.py
```

`--strict-all` on evaluate.py intentionally fails while raw mismatches remain.
The comparison report lists every case and preserves before/after metrics/traces.

## Final user verification

From backend, execute the HTTP tests and full suite outside the agent sandbox:

```powershell
.\.venv312\Scripts\python.exe -m pytest tests/test_step8_http.py -q
.\.venv312\Scripts\python.exe -m pytest
```

Restart local servers so the schema upgrade/new routes are loaded. Use a test
drawing, save a custom mapping, refresh and confirm it persists. Verify that
reprocessing resets reviews/measurement edits/opening associations and makes the
BOQ stale, while old versions remain readable. Review a known double-face layer
before selecting its policy and inspect thickness provenance. Confirm a room
label is visible and advisory badges appear on both screens. Generate a BOQ,
recheck flags, and confirm quantities/reviews/version contents stay unchanged.

Exact measured commands, changed files and pending gates: reports/step8.md.
