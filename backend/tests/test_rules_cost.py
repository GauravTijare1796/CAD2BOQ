"""Independent arithmetic and disposable-DB Step 7 guards; no TestClient."""
import json
from decimal import Decimal
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from app.database import Base
from app.models.models import Drawing, Element, User


@pytest.mark.parametrize('expression', ["__import__('os')", 'length.real', 'abs(length)',
    'length[0]', '2 ** 100000', 'True', 'length / 0', 'unknown + 1'])
def test_formula_injection_and_invalid_arithmetic(expression):
    from app.services.boq_engine.formulas import evaluate_formula
    with pytest.raises(ValueError):
        evaluate_formula(expression, {'length': 4}, 'm')


def test_formula_dimensions_and_values():
    from app.services.boq_engine.formulas import evaluate_formula
    assert evaluate_formula('length * height * thickness', {'length': 4, 'height': 3, 'thickness': .23}, 'm3') == Decimal('2.76')
    for expression, inputs, unit in [('length + area', {'length': 4, 'area': 12}, 'm'),
                                    ('length * height', {'length': 4, 'height': 3}, 'm3'),
                                    ('length', {'length': -1}, 'm'),
                                    ('area', {'area': float('nan')}, 'm2')]:
        with pytest.raises(ValueError):
            evaluate_formula(expression, inputs, unit)


def element(name, kind, measurements, points):
    return Element(element_id=name, type=kind, verification_status='verified',
                   measurements_json=json.dumps(measurements), geometry_json=json.dumps({'points': points}))


def test_net_wall_and_two_faces_hand_calculation():
    from app.services.quantity_engine.openings import wall_inputs
    wall = element('W', 'wall', {'length': 4, 'height': 3, 'thickness': .23}, [[0, 0], [4, 0]])
    door = element('D', 'door', {'width': .9, 'height': 2.1, 'count': 1}, [[1, 0], [1.9, 0]])
    window = element('N', 'window', {'width': 1.2, 'height': 1.2, 'count': 1}, [[2.5, 0], [3.7, 0]])
    result = wall_inputs([wall, door, window], {'D': 'W', 'N': 'W'}, 'm')['W']
    # 12 - 1.89 - 1.44 = 8.67 m2; masonry 1.9941 m3; both faces 17.34 m2.
    from app.services.boq_engine.formulas import evaluate_formula
    assert result['opening_area'] == pytest.approx(3.33)
    assert evaluate_formula('(length * height - opening_area) * thickness', result, 'm3') == Decimal('1.9941')
    assert evaluate_formula('2 * (length * height - opening_area)', result, 'm2') == Decimal('17.34')


def test_openings_reject_unassigned_overlap_and_impossible_dimensions():
    from app.services.quantity_engine.openings import wall_inputs
    wall = element('W', 'wall', {'length': 4, 'height': 3, 'thickness': .23}, [[0, 0], [4, 0]])
    door = element('D', 'door', {'width': 1, 'height': 2}, [[1, 0], [2, 0]])
    other = element('N', 'window', {'width': 1, 'height': 1}, [[1, 0], [2, 0]])
    with pytest.raises(ValueError, match='associate'):
        wall_inputs([wall, door], {}, 'm')
    with pytest.raises(ValueError, match='overlap'):
        wall_inputs([wall, door, other], {'D': 'W', 'N': 'W'}, 'm')
    door.measurements_json = json.dumps({'width': 1, 'height': 4})
    with pytest.raises(ValueError):
        wall_inputs([wall, door], {'D': 'W'}, 'm')


@pytest.fixture
def store(tmp_path):
    engine = create_engine('sqlite:///' + (tmp_path / 'rules.db').as_posix())
    Base.metadata.create_all(engine)
    with Session(engine) as db:
        owner = User(username='rules-owner', password_hash='not-used')
        db.add(owner); db.flush()
        drawing = Drawing(owner_id=owner.id, name='Independent 4m wall', filename='fixture.dxf', filepath='unused',
                          unit='m', unit_confident=True, status='processed')
        db.add(drawing); db.flush()
        drawing.elements = [element('W', 'wall', {'length': 4, 'height': 3, 'thickness': .23}, [[0, 0], [4, 0]]),
                            element('D', 'door', {'width': .9, 'height': 2.1, 'count': 1}, [[1, 0], [1.9, 0]])]
        db.commit()
        yield db, drawing, owner
    engine.dispose()


def test_decimal_cost_zero_rate_and_contingency():
    from app.services.boq_engine.versions import cost_summary
    rows = [{'quantity': '1.2345', 'rate': '10.01', 'category': 'A'},
            {'quantity': '2', 'rate': '0', 'category': 'B'}]
    out = cost_summary(rows, '5')
    assert rows[0]['amount'] == '12.36' and rows[1]['amount'] == '0.00'
    assert out == {'categories': {'A': '12.36', 'B': '0.00'}, 'subtotal': '12.36',
                   'contingency_percent': '5', 'contingency': '0.62', 'grand_total': '12.98'}
    with pytest.raises(ValueError):
        cost_summary([{'quantity': '1', 'rate': '-1', 'category': 'A'}], '0')


def test_templates_generation_snapshots_diff_and_excel(store):
    from app.services.boq_engine.versions import seed_template, generate_version, version_diff, export_version
    from app.models.models import BOQVersion
    from openpyxl import load_workbook
    db, drawing, owner = store
    template = seed_template(db, owner.id)
    config = {'template_id': template.id, 'opening_map': {'D': 'W'}, 'rates': {}, 'manual_items': [], 'contingency_percent': '0'}
    first = generate_version(db, drawing, owner, config)
    snapshot = json.loads(first.snapshot_json)
    rows = {r['key']: r for r in snapshot['items']}
    # (4*3 - .9*2.1)*.23 = 2.3253; two net faces = 20.22.
    assert Decimal(rows['masonry']['quantity']) == Decimal('2.3253')
    assert Decimal(rows['plaster']['quantity']) == Decimal('20.22')
    assert len([r for r in snapshot['items'] if r['element_type'] == 'wall']) == 3
    assert rows['masonry']['traces'][0]['source_entity_id'] is None
    before = first.snapshot_json
    config['rates']['masonry'] = '0'
    config['manual_items'] = [{'description': 'Site clearance', 'unit': 'm2', 'quantity': '10', 'rate': '2.50', 'category': 'Site'}]
    second = generate_version(db, drawing, owner, config)
    assert first.snapshot_json == before and first.id != second.id
    diff = version_diff(json.loads(first.snapshot_json), json.loads(second.snapshot_json))
    assert any(d['key'] == 'masonry' and 'rate' in d['changes'] for d in diff)
    assert any(d['status'] == 'added' for d in diff)
    wb = load_workbook(export_version(first))
    assert wb.sheetnames == ['Bill of Quantities', 'Traceability']
    assert wb['Bill of Quantities']['D5'].value == '2.3253'
    assert wb['Bill of Quantities']['E5'].value == rows['masonry']['rate']
    db.expire_all()
    assert db.get(BOQVersion, first.id).snapshot_json == before
    first.snapshot_json = '{}'
    with pytest.raises(ValueError, match='immutable'):
        db.flush()
    db.rollback()


def test_template_owner_boundary_and_config_persistence(store):
    from app.routers.costing import get_config, save_config, templates, create_template, versions
    from app.schemas.costing import ConfigIn, TemplateIn
    from fastapi import HTTPException
    db, drawing, owner = store
    values = templates(drawing.id, db, owner)
    saved = save_config(drawing.id, ConfigIn(template_id=values[0]['id'], opening_map={'D': 'W'}), db, owner)
    db.expire_all()
    assert get_config(drawing.id, db, owner) == saved
    bad = User(username='intruder', password_hash='unused'); db.add(bad); db.commit()
    with pytest.raises(HTTPException) as error:
        versions(drawing.id, db, bad)
    assert error.value.status_code == 404
    with pytest.raises(HTTPException):
        create_template(drawing.id, TemplateIn(name='unsafe', rules=[{'key':'x', 'element_type':'wall', 'description':'x',
            'formula':"__import__('os')", 'unit':'m3', 'category':'Masonry', 'rate':'0'}]), db, owner)
