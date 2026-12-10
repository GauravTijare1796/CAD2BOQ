"""Small pre-Alembic upgrade; runs against the configured engine on startup."""
from sqlalchemy import inspect, text


def upgrade_sqlite_boq_stale(engine):
    if engine.dialect.name != "sqlite":
        return
    with engine.begin() as connection:
        inspector = inspect(connection)
        if "drawings" not in inspector.get_table_names():
            return

        # --- drawings table column additions ---
        columns = {c['name'] for c in inspector.get_columns('drawings')}
        if 'boq_stale' not in columns:
            connection.execute(text(
                "ALTER TABLE drawings ADD COLUMN boq_stale BOOLEAN NOT NULL DEFAULT 1"
            ))
        if 'unit_override' not in columns:
            connection.execute(text("ALTER TABLE drawings ADD COLUMN unit_override VARCHAR(20)"))
        if 'owner_id' not in columns:
            connection.execute(text('ALTER TABLE drawings ADD COLUMN owner_id INTEGER REFERENCES users(id)'))
        if 'is_demo_sample' not in columns:
            connection.execute(text('ALTER TABLE drawings ADD COLUMN is_demo_sample BOOLEAN NOT NULL DEFAULT 0'))
        if 'viewer_preferences_json' not in columns:
            connection.execute(text('ALTER TABLE drawings ADD COLUMN viewer_preferences_json TEXT'))
        if 'boq_config_json' not in columns:
            connection.execute(text('ALTER TABLE drawings ADD COLUMN boq_config_json TEXT'))
        if 'current_boq_version_id' not in columns:
            connection.execute(text('ALTER TABLE drawings ADD COLUMN current_boq_version_id INTEGER'))

        # --- boq_items new columns ---
        if 'boq_items' in inspector.get_table_names():
            item_cols = {c['name'] for c in inspector.get_columns('boq_items')}
            if 'rule_id' not in item_cols:
                connection.execute(text('ALTER TABLE boq_items ADD COLUMN rule_id INTEGER REFERENCES boq_rules(id)'))
            if 'calc_status' not in item_cols:
                connection.execute(text(
                    "ALTER TABLE boq_items ADD COLUMN calc_status VARCHAR(40) NOT NULL DEFAULT 'calculated'"
                ))
            if 'trace_json' not in item_cols:
                connection.execute(text('ALTER TABLE boq_items ADD COLUMN trace_json TEXT'))

        # --- new tables: boq_templates, boq_rules, boq_versions ---
        tables = set(inspector.get_table_names())

        if 'boq_templates' not in tables:
            connection.execute(text("""
                CREATE TABLE boq_templates (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    owner_id INTEGER NOT NULL REFERENCES users(id),
                    name VARCHAR(120) NOT NULL,
                    source VARCHAR(255) NOT NULL,
                    source_date VARCHAR(10) NOT NULL
                )
            """))

        if 'boq_rules' not in tables:
            connection.execute(text("""
                CREATE TABLE boq_rules (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    template_id INTEGER NOT NULL REFERENCES boq_templates(id),
                    key VARCHAR(40) NOT NULL,
                    element_type VARCHAR(20) NOT NULL,
                    description VARCHAR(512) NOT NULL,
                    formula VARCHAR(255) NOT NULL,
                    unit VARCHAR(20) NOT NULL,
                    category VARCHAR(80) NOT NULL,
                    rate VARCHAR(40) NOT NULL
                )
            """))

        if 'boq_versions' not in tables:
            connection.execute(text("""
                CREATE TABLE boq_versions (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    drawing_id INTEGER NOT NULL REFERENCES drawings(id) ON DELETE CASCADE,
                    created_by VARCHAR(64) NOT NULL,
                    created_at DATETIME,
                    snapshot_json TEXT NOT NULL
                )
            """))
