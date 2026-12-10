"""Synchronous route/service guards on an isolated DB; no event loop."""
import pytest
from sqlalchemy import create_engine, text
from sqlalchemy.orm import Session
from fastapi import HTTPException
from app.database import Base
from app.models.models import Drawing, User
from app.routers import drawings
from app.schemas import schemas
from app.services.boq_engine.workflow import review_conflict
from app.services.element_review import edit_element
from app.routers.boq import generate_boq, export_excel
from tests.dxf_factory import build_plan


def test_unit_selection_persists_resets_and_survives_reprocess(tmp_path):
    engine = create_engine('sqlite:///' + (tmp_path / 'unit.db').as_posix())
    Base.metadata.create_all(engine)
    path = tmp_path / 'drawing.dxf'
    path.write_bytes(build_plan('unitless'))
    with Session(engine) as db:
        owner = User(username='unit-owner', password_hash='unused-no-login')
        db.add(owner); db.commit()
        owner_id = owner.id
        drawing = Drawing(owner_id=owner_id, name='unit test', filename='fixture.dxf', filepath=str(path))
        db.add(drawing)
        db.commit()
        did = drawing.id
        drawings.process_drawing(did, db, owner)
        assert not drawing.unit_confident
        for element in drawing.elements:
            element.verification_status = 'verified'
        db.commit()
        assert 'unit' in review_conflict(drawing)['detail'].lower()
        assert generate_boq(did, db, owner).status_code == 409
        assert export_excel(did, db, owner).status_code == 409
        response = drawings.select_unit(did, schemas.UnitSelection(unit='m'), db, owner)
        assert response['warning']
    with Session(engine) as db:
        owner = db.get(User, owner_id)
        drawing = db.get(Drawing, did)
        assert drawing.unit == 'm' and drawing.unit_confident
        assert drawing.verified_elements == 0 and drawing.boq_stale
        assert all(e.verification_status == 'pending' for e in drawing.elements)
        wall = next(e for e in drawing.elements if e.type == 'wall')
        edit_element(db, wall, schemas.ElementUpdate(measurements={'height': 3.5}))
        db.refresh(wall)
        assert wall.properties['measurement_sources']['height'] == 'user-entered'
        assert wall.properties['measurement_sources']['length'] == 'extracted'
        assert wall.properties['measurement_sources']['thickness'] == 'assumed (default)'
        drawings.process_drawing(did, db, owner)
        assert drawing.unit == 'm' and drawing.unit_confident
        assert sum(e.measurements.get('length', 0) for e in drawing.elements if e.type == 'wall') == 30
    engine.dispose()


def test_unit_override_changes_header_scale_and_clears_boq(tmp_path):
    engine = create_engine('sqlite:///' + (tmp_path / 'override.db').as_posix())
    Base.metadata.create_all(engine)
    path = tmp_path / 'millimetres.dxf'
    path.write_bytes(build_plan('mm'))
    with Session(engine) as db:
        owner = User(username='unit-owner', password_hash='unused-no-login')
        db.add(owner); db.commit()
        owner_id = owner.id
        drawing = Drawing(owner_id=owner_id, name='override', filename='fixture.dxf', filepath=str(path))
        db.add(drawing)
        db.commit()
        drawings.process_drawing(drawing.id, db, owner)
        for element in drawing.elements:
            element.verification_status = 'verified'
        db.commit()
        generate_boq(drawing.id, db, owner)
        assert len(drawing.boq_items) == 4
        drawings.select_unit(drawing.id, schemas.UnitSelection(unit='cm'), db, owner)
        assert drawing.unit == 'cm' and drawing.unit_confident
        assert not drawing.boq_items
        # Identical coordinates now interpreted as cm, ten times the lengths.
        assert sum(e.measurements.get('length', 0) for e in drawing.elements if e.type == 'wall') == 300
        assert sum(e.quantity_calc.quantity for e in drawing.elements if e.type == 'wall') == pytest.approx(207)
        assert sum(e.quantity_calc.quantity for e in drawing.elements if e.type == 'room') == pytest.approx(3600)
    engine.dispose()


def test_invalid_unit_is_rejected():
    with pytest.raises(ValueError):
        schemas.UnitSelection(unit='banana')


def test_unit_override_migration_is_idempotent(tmp_path):
    from app.schema_upgrade import upgrade_sqlite_boq_stale
    engine = create_engine('sqlite:///' + (tmp_path / 'legacy.db').as_posix())
    with engine.begin() as connection:
        connection.execute(text('CREATE TABLE drawings (id INTEGER PRIMARY KEY, name TEXT)'))
        connection.execute(text("INSERT INTO drawings VALUES (1, 'retained')"))
    upgrade_sqlite_boq_stale(engine)
    upgrade_sqlite_boq_stale(engine)
    with engine.connect() as connection:
        assert connection.execute(text('SELECT name, unit_override FROM drawings')).one() == ('retained', None)
    engine.dispose()
