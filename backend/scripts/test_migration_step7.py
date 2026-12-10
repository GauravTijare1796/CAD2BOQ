"""Run from backend: .venv312\Scripts\python.exe scripts/test_migration_step7.py"""
import tempfile, os
from sqlalchemy import create_engine, text, inspect

tmp = tempfile.mktemp(suffix='.db')
engine = create_engine(f'sqlite:///{tmp}')

# Simulate a pre-Step-7 database: drawings/users/boq_items without new columns/tables
with engine.begin() as conn:
    conn.execute(text("CREATE TABLE users (id INTEGER PRIMARY KEY, username TEXT, password_hash TEXT, is_demo INTEGER, created_at TEXT)"))
    conn.execute(text("CREATE TABLE drawings (id INTEGER PRIMARY KEY, name TEXT, filename TEXT, filepath TEXT, status TEXT, unit TEXT, unit_confident INTEGER, boq_stale INTEGER NOT NULL DEFAULT 1)"))
    conn.execute(text("CREATE TABLE boq_items (id INTEGER PRIMARY KEY, drawing_id INTEGER, sr_no INTEGER, description TEXT, unit TEXT, quantity REAL, element_type TEXT, formula TEXT, source_element_ids TEXT, rate REAL, amount REAL)"))
    conn.execute(text("INSERT INTO users VALUES (1,'alice','hash',0,'2024-01-01')"))
    conn.execute(text("INSERT INTO drawings VALUES (1,'Test','f.dxf','/f','processed','m',1,0)"))

from app.schema_upgrade import upgrade_sqlite_boq_stale
upgrade_sqlite_boq_stale(engine)

insp = inspect(engine)
drawing_cols = {c['name'] for c in insp.get_columns('drawings')}
item_cols = {c['name'] for c in insp.get_columns('boq_items')}
tables = set(insp.get_table_names())

assert 'boq_config_json' in drawing_cols, 'boq_config_json missing'
assert 'current_boq_version_id' in drawing_cols, 'current_boq_version_id missing'
assert 'rule_id' in item_cols, 'rule_id missing'
assert 'calc_status' in item_cols, 'calc_status missing'
assert 'trace_json' in item_cols, 'trace_json missing'
assert 'boq_templates' in tables, 'boq_templates table missing'
assert 'boq_rules' in tables, 'boq_rules table missing'
assert 'boq_versions' in tables, 'boq_versions table missing'

# Second run must be idempotent
upgrade_sqlite_boq_stale(engine)

engine.dispose()
os.unlink(tmp)
print("PASS: migration adds all Step 7 columns and tables; idempotent on second run")
