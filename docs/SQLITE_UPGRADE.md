# Step 3 SQLite upgrade

`app.schema_upgrade.upgrade_sqlite_boq_stale(engine)` inspects the configured
SQLite drawings table during startup, after create_all and before reading rows.
If absent, it adds `boq_stale BOOLEAN NOT NULL DEFAULT 1`. Existing rows are
preserved and require explicit regeneration. Running it twice is harmless.
Fresh databases receive the column through SQLAlchemy metadata.

The helper takes an engine, not client input or a hard-coded file path. It does not
open any other database. Tests use a disposable legacy database; this development
session must not run the server or upgrade helper against cad2boq.db.

Back up an existing database before applying any deployment migration. Alembic and
PostgreSQL schema migrations remain Step 9. No legacy production database has been
upgraded as part of Step 3 validation.

## Step 4 unit override

The same idempotent helper also adds nullable `unit_override VARCHAR(20)`.
NULL means use the DXF header (or provisional metres); a saved choice survives
reprocessing. Existing drawing rows are retained. New databases receive both
columns through SQLAlchemy metadata. The Step 4 legacy upgrade test uses a
disposable database; cad2boq.db was not opened or upgraded.


## Step 5 ownership

The idempotent SQLite helper additionally adds nullable owner_id (referencing
users.id) and is_demo_sample BOOLEAN NOT NULL DEFAULT 0. Metadata creates the new
users table. Old drawing rows keep NULL ownership: they are retained but invisible
to every account. There is deliberately no automatic assignment to the first user
or the public demo user. Claiming legacy private records requires a separately
reviewed administrator migration/backup; no public claim endpoint is provided.
The upgrade was tested on disposable legacy databases only. cad2boq.db was not
opened or migrated by the agent. PostgreSQL migrations remain Step 9.


## Step 5 viewer follow-up

Viewer preferences add nullable viewer_preferences_json TEXT to drawings using
the same idempotent SQLite upgrade. Existing rows default to an empty dictionary;
the UI supplies light theme, selected-only labels, grid on, CAD text off, and a
fitted camera. Only the owner can update preferences through the authenticated
PATCH /drawings/{id}/viewer-preferences endpoint. These display settings do not
change measurements, quantities, review status or boq_stale. Reprocessing resets
zoom/pan for new bounds while retaining the display toggles. The legacy upgrade
check now also verifies this column is added without changing old rows. Tests
use disposable DBs only; restart the isolated smoke backend for manual review.

## Step 7 rules, costs and versions

The helper adds nullable `boq_config_json TEXT` and `current_boq_version_id INTEGER`
to drawings, plus nullable `category VARCHAR(80)`, `rule_id INTEGER REFERENCES
boq_rules(id)` and `trace_json TEXT` to boq_items. It adds `calc_status VARCHAR(40)
NOT NULL DEFAULT 'calculated'` so existing rows remain readable. Rate and amount
already existed in Step 6 and are retained unchanged, including NULL values.
Legacy rows receive NULL configuration/version/category/rule/trace fields. No
historical snapshot, category, rate or quantity is invented or recalculated.

Missing `boq_templates`, `boq_rules` and `boq_versions` tables are created using
their SQLAlchemy table definitions, preserving model nullability, foreign keys
and indexes (including `ix_boq_versions_drawing_id`). Existing tables are not
dropped or rebuilt. This path supports a Step 6 database, plus repeated calls;
it is not a general repair tool for arbitrary incompatible partial schemas.
`current_boq_version_id` remains a nullable integer, matching the current model.

Tests load frozen Step 6 SQL from commit `8abc176` into a disposable SQLite file.
They exercise both the helper directly and the startup order (`create_all`, then
upgrade), compare all old column values across all six legacy tables, check
current column names/nullability/indexes and foreign-key integrity, persist and
reopen new templates/rules/versions, and compare schema/data after a second call.
The frozen fixture is independent of current model metadata; the test must not
generate a fresh schema from the code being tested. The hand calculation retained
in the fixture is 4 × 3 × 0.23 = 2.76 m3, at rate 100 = amount 276.

Only disposable databases were upgraded during this validation. No cad2boq.db
access or application startup was performed. User-supplied post-change full-suite
result: `129 passed, 1 warning in 47.19s`; see `reports/step7.md` for evidence.

### Step 7 completion: snapshot guard

The helper installs the idempotent `boq_versions_no_update` BEFORE UPDATE trigger.
Fresh SQLite table creation also installs it through an after_create DDL event.
Existing version rows are retained unchanged. The trigger blocks ordinary and
bulk SQL updates; the ORM before_update guard remains. Drawing deletion removes
versions through the ORM cascade, preventing exposure if SQLite reuses its ID.
No DELETE trigger, new columns or destructive rebuilds are required for this guard.
Disposable upgrade/idempotence and bulk-update tests pass. User post-completion
full-suite evidence: `216 passed, 1 warning in 35.64s` under Python 3.12.10.

## Step 8 mapping and advisory flags

The idempotent helper adds nullable `layer_mapping_json TEXT` and
`cleanup_report_json TEXT` plus `validation_stale BOOLEAN NOT NULL DEFAULT 1` to
drawings. It creates `validation_flags` from model metadata, including the
drawing foreign key and index. Existing drawing, measurement, BOQ and version
rows are not rebuilt or recalculated. Old drawings have no cleanup report until
explicit reprocessing; old diagnostics start stale.

ValidationFlag rows store code/severity/message, optional element identifier,
JSON diagnostic details and creation time. They are scoped to the drawing and
deleted with it by the ORM cascade. Recheck replaces flags and clears only
validation_stale; it never clears boq_stale or modifies calculations/reviews.
Review/edit operations mark diagnostics stale. Mapping/reprocessing retains
historical snapshots while resetting current element reviews and derived data.

Disposable minimal legacy and full Step 6 schema tests cover added columns/table,
retained rows and repeated upgrades. No cad2boq.db was opened or migrated by the
agent. User post-Step-8 results: 6 HTTP tests passed in 1.61s and full suite
237 passed in 33.67s, each with the existing one Starlette warning (Python 3.12.10).
