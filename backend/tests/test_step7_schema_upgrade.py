"""Real Step 6 SQLite schema; no production DB, startup or TestClient."""
import sqlite3
from contextlib import closing
from pathlib import Path

import pytest
from sqlalchemy import create_engine, inspect, select
from sqlalchemy.orm import Session

from app.database import Base
from app.models.models import BOQItem, BOQRule, BOQTemplate, BOQVersion, Drawing
from app.schema_upgrade import upgrade_sqlite_boq_stale


def snapshot(engine):
    with engine.connect() as connection:
        schema = connection.exec_driver_sql(
            "SELECT type, name, sql FROM sqlite_master WHERE name NOT LIKE 'sqlite_%' ORDER BY type, name"
        ).all()
        data = {}
        for table in inspect(connection).get_table_names():
            data[table] = connection.exec_driver_sql(f'SELECT * FROM "{table}" ORDER BY id').all()
        return schema, data


@pytest.mark.parametrize('startup_create_all', [False, True])
def test_step6_upgrade_preserves_data_and_is_idempotent(tmp_path, startup_create_all):
    path = tmp_path / 'step6.db'
    with closing(sqlite3.connect(path)) as connection:
        connection.executescript((Path(__file__).parent / 'fixtures' / 'step6_schema.sql').read_text(encoding='utf-8'))
        connection.executescript("""
            INSERT INTO users(id, username, password_hash, is_demo) VALUES(7, 'legacy', 'retained', 0);
            INSERT INTO drawings(id, owner_id, name, filename, filepath, unit, unit_override,
                unit_confident, boq_stale, viewer_preferences_json)
                VALUES(11, 7, 'legacy plan', 'plan.dxf', 'unused', 'm', 'm', 1, 0, '{"theme":"dark"}');
            INSERT INTO elements(id, element_id, drawing_id, type, verification_status, measurements_json)
                VALUES(13, 'WALL-001', 11, 'wall', 'verified', '{"length":4,"height":3,"thickness":0.23}');
            INSERT INTO quantity_calculations(id, element_id, formula, formula_expression, inputs_json, quantity, unit)
                VALUES(17, 13, 'volume', 'length * height * thickness', '{"length":4,"height":3,"thickness":0.23}', 2.76, 'm3');
            INSERT INTO boq_items(id, drawing_id, sr_no, description, unit, quantity, element_type,
                source_element_ids, rate, amount)
                VALUES(19, 11, 1, 'legacy masonry', 'm3', 2.76, 'wall', '[13]', 100, 276);
            INSERT INTO audit_logs(id, drawing_id, element_id, action, details_json, user)
                VALUES(23, 11, 13, 'verify', '{"retained":true}', 'legacy');
        """)
    engine = create_engine('sqlite:///' + path.as_posix())
    try:
        _, before = snapshot(engine)
        old_columns = {t: [c['name'] for c in inspect(engine).get_columns(t)] for t in before}
        assert 'category' not in old_columns['boq_items']
        assert 'boq_config_json' not in old_columns['drawings']
        assert 'boq_templates' not in before
        if startup_create_all:
            Base.metadata.create_all(engine)  # Actual startup order, still cannot add columns.
        upgrade_sqlite_boq_stale(engine)
        inspector = inspect(engine)
        for table in Base.metadata.sorted_tables:
            assert table.name in inspector.get_table_names()
            actual = {c['name']: c for c in inspector.get_columns(table.name)}
            assert set(actual) == set(table.columns.keys()), table.name
            for column in table.columns:
                assert actual[column.name]['nullable'] == column.nullable
            actual_indexes = {i['name'] for i in inspector.get_indexes(table.name)}
            assert {i.name for i in table.indexes} <= actual_indexes
        with engine.connect() as connection:
            for table, columns in old_columns.items():
                projection = ', '.join('"' + c + '"' for c in columns)
                assert connection.exec_driver_sql(f'SELECT {projection} FROM "{table}" ORDER BY id').all() == before[table]
            assert connection.exec_driver_sql('PRAGMA foreign_key_check').all() == []
        with Session(engine) as session:
            drawing = session.get(Drawing, 11)
            assert drawing.boq_config_json is None and drawing.current_boq_version_id is None
            item = session.get(BOQItem, 19)
            assert item.calc_status == 'calculated'
            assert item.category is None and item.rule_id is None and item.trace_json is None
            template = BOQTemplate(owner_id=7, name='test', source='SAMPLE RATES', source_date='2026-12-10')
            session.add(template)
            session.flush()
            session.add(BOQRule(template_id=template.id, key='wall', element_type='wall',
                description='masonry', formula='length * height * thickness', unit='m3', category='walls', rate='100.00'))
            session.add(BOQVersion(drawing_id=11, created_by='legacy', snapshot_json='{"items":[]}'))
            session.commit()
        first = snapshot(engine)
        upgrade_sqlite_boq_stale(engine)
        assert snapshot(engine) == first
        with Session(engine) as session:
            assert session.scalar(select(BOQTemplate)).source == 'SAMPLE RATES'
            assert session.scalar(select(BOQRule)).rate == '100.00'
            assert session.scalar(select(BOQVersion)).snapshot_json == '{"items":[]}'
    finally:
        engine.dispose()
