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
