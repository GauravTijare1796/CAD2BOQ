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
