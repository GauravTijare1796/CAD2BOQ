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
        for name in ('layer_mapping_json','cleanup_report_json'):
            if name not in columns:
                connection.execute(text(f'ALTER TABLE drawings ADD COLUMN {name} TEXT'))
        if 'validation_stale' not in columns:
            connection.execute(text('ALTER TABLE drawings ADD COLUMN validation_stale BOOLEAN NOT NULL DEFAULT 1'))
        if 'boq_config_json' not in columns:
            connection.execute(text('ALTER TABLE drawings ADD COLUMN boq_config_json TEXT'))
        if 'current_boq_version_id' not in columns:
            connection.execute(text('ALTER TABLE drawings ADD COLUMN current_boq_version_id INTEGER'))

        # --- boq_items new columns ---
        if 'boq_items' in inspector.get_table_names():
            item_cols = {c['name'] for c in inspector.get_columns('boq_items')}
            if 'category' not in item_cols:
                connection.execute(text('ALTER TABLE boq_items ADD COLUMN category VARCHAR(80)'))
            if 'rule_id' not in item_cols:
                connection.execute(text('ALTER TABLE boq_items ADD COLUMN rule_id INTEGER REFERENCES boq_rules(id)'))
            if 'calc_status' not in item_cols:
                connection.execute(text(
                    "ALTER TABLE boq_items ADD COLUMN calc_status VARCHAR(40) NOT NULL DEFAULT 'calculated'"
                ))
            if 'trace_json' not in item_cols:
                connection.execute(text('ALTER TABLE boq_items ADD COLUMN trace_json TEXT'))

        # Use model definitions for new tables, including nullability, FKs and indexes.
        # checkfirst keeps both direct upgrades and create_all-before-upgrade safe.
        from app.models.models import BOQTemplate, BOQRule, BOQVersion, ValidationFlag
        for model in (BOQTemplate, BOQRule, BOQVersion, ValidationFlag):
            model.__table__.create(connection, checkfirst=True)
            for index in model.__table__.indexes:
                index.create(connection, checkfirst=True)
        from app.models.snapshot_guard import IMMUTABLE_VERSION_SQL
        connection.execute(text(IMMUTABLE_VERSION_SQL))
