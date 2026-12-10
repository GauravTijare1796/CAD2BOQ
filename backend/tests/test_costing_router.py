"""Registered costing handlers with real transactions and fresh SQLite sessions."""
import json

import pytest
from fastapi import HTTPException
from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session

from app.database import Base
from app.models.models import BOQRule, BOQTemplate, BOQVersion, Drawing, Element, User
from app.routers import costing
from app.schemas.costing import ConfigIn, TemplateIn


@pytest.fixture
def database(tmp_path):
    engine = create_engine('sqlite:///' + (tmp_path / 'costing.db').as_posix())
    Base.metadata.create_all(engine)
    with Session(engine) as db:
        db.add_all([User(id=1, username='owner', password_hash='unused'),
                    User(id=2, username='other', password_hash='unused')])
        db.flush()
        db.add_all([Drawing(id=10, owner_id=1, name='wall', filename='wall.dxf', filepath='unused',
                            status='processed', unit='m', unit_confident=True),
                    Drawing(id=20, owner_id=2, name='other', filename='other.dxf', filepath='unused')])
        db.flush()
        db.add(Element(drawing_id=10, element_id='W', type='wall', verification_status='verified',
                       measurements_json='{"length":4,"height":3,"thickness":0.23}',
                       geometry_json='{"points":[[0,0],[4,0]]}'))
        db.commit()
    yield engine
    engine.dispose()


def template_body():
    return TemplateIn(name='Saved local rates', source='User sample', source_date='2026-12-10', rules=[{
        'key': 'masonry', 'element_type': 'wall', 'description': 'Masonry',
        'formula': 'length * height * thickness', 'unit': 'm3', 'category': 'Walls', 'rate': '100'}])


def test_default_templates_persist_without_a_later_write(database):
    with Session(database) as db:
        first = costing.list_templates(10, db, db.get(User, 1))
    with Session(database) as db:
        stored = db.scalars(select(BOQTemplate)).all()
        assert len(stored) == 1, 'Listing must persist the default before request session closes'
        assert len(stored[0].rules) == 6
        assert costing.list_templates(10, db, db.get(User, 1)) == first
    with Session(database) as db:
        assert len(db.scalars(select(BOQTemplate)).all()) == 1


def test_template_config_and_versions_survive_request_session_close(database):
    with Session(database) as db:
        template = costing.post_template(10, template_body(), db, db.get(User, 1))
    config = ConfigIn(template_id=template['id'], rates={'masonry': '100'}, contingency_percent='0')
    with Session(database) as db:
        assert costing.list_templates(10, db, db.get(User, 1))[0] == template
        assert costing.write_config(10, config, db, db.get(User, 1)) == config.model_dump()
    with Session(database) as db:
        assert costing.read_config(10, db, db.get(User, 1)) == config.model_dump()
        assert db.get(Drawing, 10).boq_stale is True
        first = costing.create_version(10, db, db.get(User, 1))['id']
    with Session(database) as db:
        before = costing.get_version(10, first, db, db.get(User, 1))
        # Independently calculated: 4 * 3 * .23 = 2.76; rate 100 => 276.
        assert before['items'][0]['quantity'] == '2.7600'
        assert before['summary']['grand_total'] == '276.00'
        assert db.get(Drawing, 10).current_boq_version_id == first
        assert db.get(Drawing, 10).boq_stale is False
        config.rates['masonry'] = '0'
        costing.write_config(10, config, db, db.get(User, 1))
    with Session(database) as db:
        second = costing.create_version(10, db, db.get(User, 1))['id']
    with Session(database) as db:
        assert [v['id'] for v in costing.list_versions(10, db, db.get(User, 1))] == [second, first]
        assert costing.get_version(10, first, db, db.get(User, 1)) == before
        assert costing.get_version(10, second, db, db.get(User, 1))['summary']['grand_total'] == '0.00'
        diff = costing.diff_versions(10, second, first, db, db.get(User, 1))
        assert next(row for row in diff if row['key'] == 'masonry')['changes']['rate'] == {'before':'100', 'after':'0'}
        assert json.loads(db.get(BOQVersion, first).snapshot_json) == before


@pytest.mark.parametrize('operation', ['list_templates', 'post_template', 'read_config', 'write_config',
                                      'list_versions', 'create_version', 'get_version', 'diff_versions'])
def test_costing_handlers_reject_another_owners_drawing(database, operation):
    with Session(database) as db:
        user = db.get(User, 2)
        calls = {
            'list_templates': lambda: costing.list_templates(10, db, user),
            'post_template': lambda: costing.post_template(10, template_body(), db, user),
            'read_config': lambda: costing.read_config(10, db, user),
            'write_config': lambda: costing.write_config(10, ConfigIn(), db, user),
            'list_versions': lambda: costing.list_versions(10, db, user),
            'create_version': lambda: costing.create_version(10, db, user),
            'get_version': lambda: costing.get_version(10, 1, db, user),
            'diff_versions': lambda: costing.diff_versions(10, 2, 1, db, user),
        }
        with pytest.raises(HTTPException) as error:
            calls[operation]()
        assert error.value.status_code == 404
        assert db.scalars(select(BOQTemplate)).all() == []
        assert db.scalars(select(BOQVersion)).all() == []


def test_foreign_template_config_is_not_saved(database):
    with Session(database) as db:
        foreign = costing.post_template(20, template_body(), db, db.get(User, 2))
    with Session(database) as db:
        with pytest.raises(HTTPException) as error:
            costing.write_config(10, ConfigIn(template_id=foreign['id']), db, db.get(User, 1))
        assert error.value.status_code == 404
    with Session(database) as db:
        assert db.get(Drawing, 10).boq_config_json is None


def test_costing_routes_are_registered_with_authentication():
    from app.main import app
    paths = app.openapi()['paths']
    suffixes = {'templates': ['get', 'post'], 'boq-config': ['get', 'put'],
                'boq-versions': ['get', 'post'], 'boq-versions/{version_id}': ['get'],
                'boq-versions/{version_id}/diff': ['get']}
    for suffix, methods in suffixes.items():
        for method in methods:
            operation = paths['/api/drawings/{drawing_id}/' + suffix][method]
            assert operation['security']
