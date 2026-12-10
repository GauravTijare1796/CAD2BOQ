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
