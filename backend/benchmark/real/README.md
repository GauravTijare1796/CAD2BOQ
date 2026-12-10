# Permissioned real-drawing intake

Real N=0. Target: 15-25 permissioned architectural DXFs. No acquisition or
external dataset search was performed. Synthetic results do not establish
real-world performance.

1. Obtain files and explicit permission/licence from the civil department,
   owner or a documented source. Record source reference and allowed use/
   redistribution; do not publish restricted drawings.
2. Assign safe local IDs, with files/annotations below this directory. Keep all
   variants of a source in one split; resolve units independently.
3. Human annotators must inspect physical wall centrelines, room polygons and
   door/window bounding boxes in metres. Measure independently; document
   double-line conventions, uncertainties, annotator, date, checker and method
   in the truth JSON. Never copy application predictions as ground truth.
4. Follow generated ground_truth.json: schema_version=1, coordinate_unit=m,
   matching drawing_id, elements with unique IDs/type/geometry, and quantities
   wall_volume_m3, room_area_m2, door_count, window_count. Walls/rooms use points;
   openings use bbox [minx,miny,maxx,maxy]. Include independent formulas and
   height/thickness provenance. Keep gross-volume policy consistent or explicitly
   declare a different benchmark.
5. Append a manifest.csv row with source=real and all existing headers filled:
   provenance, permission, group, units, split, quality, scenario, relative paths,
   SHA-256 checksums and independent expected quantities. Units: mm/cm/m/ft/
   unitless; quality: clean/provisional/messy. Do not invent permission or force
   uncertain cases into clean.
6. Run evaluation and inspect every failure. Unregistered real DXFs cause a
   nonzero exit and remain excluded from metrics. Publish real results separately
   before/after correction. Errors remain visible rather than silently omitted.

Generation preserves registered real manifest rows. Back up reviewed annotations;
never replace manual truth with app output.
