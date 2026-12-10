"""Small pre-Alembic upgrade; runs against the configured engine on startup."""
from sqlalchemy import inspect, text


def upgrade_sqlite_boq_stale(engine):
    if engine.dialect.name != "sqlite":
        return
    with engine.begin() as connection:
        inspector = inspect(connection)
        if "drawings" not in inspector.get_table_names():
            return
        if "boq_stale" not in {c["name"] for c in inspector.get_columns("drawings")}:
            connection.execute(text(
                "ALTER TABLE drawings ADD COLUMN boq_stale BOOLEAN NOT NULL DEFAULT 1"
            ))
        if "unit_override" not in {c["name"] for c in inspect(connection).get_columns("drawings")}:
            connection.execute(text("ALTER TABLE drawings ADD COLUMN unit_override VARCHAR(20)"))
        columns = {c['name'] for c in inspect(connection).get_columns('drawings')}
        if 'owner_id' not in columns:
            connection.execute(text('ALTER TABLE drawings ADD COLUMN owner_id INTEGER REFERENCES users(id)'))
        if 'is_demo_sample' not in columns:
            connection.execute(text('ALTER TABLE drawings ADD COLUMN is_demo_sample BOOLEAN NOT NULL DEFAULT 0'))
        if 'viewer_preferences_json' not in {c['name'] for c in inspect(connection).get_columns('drawings')}:
            connection.execute(text('ALTER TABLE drawings ADD COLUMN viewer_preferences_json TEXT'))
