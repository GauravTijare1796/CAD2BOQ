"""Remaining Step 7 contracts, using independent arithmetic and real SQLite."""
import json
import math
from decimal import Decimal
from io import BytesIO

import pytest
from fastapi import HTTPException
from openpyxl import load_workbook
from sqlalchemy import select, update
from sqlalchemy.orm import Session

from tests.test_rules_cost import store, element
from app.models.models import BOQItem, BOQRule, BOQTemplate, BOQVersion, Drawing
from app.routers import costing
from app.schemas.costing import ConfigIn, TemplateIn
from app.services.boq_engine.versions import generate_version, seed_template, export_version
from app.services.quantity_engine.openings import wall_inputs


@pytest.mark.parametrize('patch', [{'rates':{'masonry':'-1'}}, {'rates':{'masonry':'NaN'}},
    {'rates':{'missing':'100'}}, {'contingency_percent':'101'},
    {'manual_items':[{'description':'Site','unit':'item','quantity':'-1','rate':'10'}]}])
def test_invalid_config_is_rejected_before_persistence(store, patch):
    db, drawing, owner = store
    template = seed_template(db, owner.id)
    db.commit()
    payload = {'template_id':template.id, 'opening_map':{'D':'W'}, **patch}
    with pytest.raises((HTTPException, ValueError)):
        costing.save_config(drawing.id, ConfigIn(**payload), db, owner)
    db.expire_all()
    assert db.get(Drawing, drawing.id).boq_config_json is None


def test_duplicate_rule_keys_are_rejected_without_partial_template(store):
    db, drawing, owner = store
    rule = {'key':'wall','element_type':'wall','description':'x', 'formula':'length',
            'unit':'m','category':'Walls','rate':'0'}
    with pytest.raises((HTTPException, ValueError)):
        costing.create_template(drawing.id, TemplateIn(name='Duplicate',rules=[rule,rule]), db, owner)
    assert db.scalars(select(BOQTemplate)).all() == []


@pytest.mark.parametrize('rate', ['-1','NaN','Infinity','1000000000001'])
def test_invalid_template_rate_is_rejected(store, rate):
    db, drawing, owner = store
    rule = {'key':'wall','element_type':'wall','description':'x', 'formula':'length',
            'unit':'m','category':'Walls','rate':rate}
    with pytest.raises((HTTPException, ValueError)):
        costing.create_template(drawing.id, TemplateIn(name='Invalid rate',rules=[rule]), db, owner)
    assert db.scalars(select(BOQRule)).all() == []


def test_opening_count_and_missing_dimensions_are_explicit_errors():
    wall = element('W','wall',{'length':4,'height':3,'thickness':.23},[[0,0],[4,0]])
    door = element('D','door',{'width':.9,'height':2.1,'count':2},[[1,0],[1.9,0]])
    with pytest.raises(ValueError, match='count'):
        wall_inputs([wall,door],{'D':'W'},'m')
    door.measurements_json = '{"width":0.9}'
    with pytest.raises(ValueError, match='dimension'):
        wall_inputs([wall,door],{'D':'W'},'m')


@pytest.mark.parametrize('unit,scale', [('m',1),('mm',1000),('cm',100),('ft',1/.3048)])
@pytest.mark.parametrize('reverse', [False, True])
def test_opening_deduction_is_unit_and_wall_direction_invariant(unit, scale, reverse):
    points = [[0,0],[4*scale,0]]
    wall = element('W','wall',{'length':4,'height':3,'thickness':.23},points[::-1] if reverse else points)
    door = element('D','door',{'width':.9,'height':2.1,'count':1},[[.1*scale,0],[1*scale,0]])
    window = element('N','window',{'width':1.2,'height':1.2,'count':1},[[2*scale,0],[3.2*scale,0]])
    result = wall_inputs([wall,door,window],{'D':'W','N':'W'},unit)['W']
    assert Decimal(str(result['opening_area'])) == Decimal('3.33')


def test_selected_version_export_and_view_persist_and_ignore_live_mutations(store):
    db, drawing, owner = store
    template = seed_template(db, owner.id)
    config = {'template_id':template.id,'opening_map':{'D':'W'},'rates':{},'manual_items':[], 'contingency_percent':'5'}
    first = generate_version(db,drawing,owner,config)
    original = first.snapshot_json
    snapshot = json.loads(original)
    config['rates'] = {'masonry':'0'}
    second = generate_version(db,drawing,owner,config)
    # Mutating every live input must not influence selected historical exports.
    template.rules[0].rate = '999'
    drawing.name = 'Changed later'
    drawing.elements[0].measurements_json = '{"length":9,"height":3,"thickness":0.23}'
    drawing.boq_stale = True
    db.query(BOQItem).filter_by(drawing_id=drawing.id).delete(synchronize_session=False)
    db.commit()
    assert costing.version_excel(drawing.id,first.id,db,owner).status_code == 409
    # Explicit generation clears the new export gate; first snapshot stays unchanged.
    generate_version(db,drawing,owner,config)
    response = costing.version_excel(drawing.id,first.id,db,owner)
    assert response.media_type == 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
    workbook = load_workbook(export_version(db.get(BOQVersion,first.id)))
    sheet = workbook['Bill of Quantities']
    keys = ['sr_no','description','unit','quantity','rate','amount','category','formula','calc_status']
    for index,row in enumerate(snapshot['items'],5):
        assert [sheet.cell(index,col).value for col in range(1,10)] == [row[key] for key in keys]
    for key,value in snapshot['summary']['categories'].items():
        assert any(row[1] == f'Category: {key}' and row[5] == value for row in sheet.iter_rows(values_only=True))
    for key in ('subtotal','contingency_percent','contingency','grand_total'):
        assert any(row[1] == key and row[5] == snapshot['summary'][key] for row in sheet.iter_rows(values_only=True))
    trace_rows = list(workbook['Traceability'].iter_rows(min_row=2,values_only=True))
    expected_traces = [(row,entry) for row in snapshot['items'] for entry in row['traces']]
    assert len(trace_rows) == len(expected_traces)
    for cells,(row,entry) in zip(trace_rows,expected_traces):
        assert cells[:3] == (row['key'],entry.get('element_id','manual'),entry.get('source_entity_id'))
        assert json.loads(cells[3]) == entry
    assert 'Changed later' not in sheet['A1'].value
    assert db.get(BOQVersion, first.id).snapshot_json == original
    from app.schemas.costing import VersionViewIn
    costing.save_version_view(drawing.id,VersionViewIn(selected_version_id=first.id,compare_version_id=second.id),db,owner)
    with Session(db.get_bind()) as fresh:
        saved = costing.get_config(drawing.id,fresh,owner)
        assert saved['selected_version_id'] == first.id
        assert saved['compare_version_id'] == second.id
        assert fresh.get(Drawing,drawing.id).boq_stale is False


def test_excel_untrusted_strings_are_literal_cells(store):
    db,drawing,owner = store
    template = seed_template(db, owner.id)
    template.rules[0].description = '=1+1'
    version = generate_version(db,drawing,owner,{'template_id':template.id,'opening_map':{'D':'W'}})
    workbook = load_workbook(export_version(version))
    assert workbook['Bill of Quantities']['B5'].value == '=1+1'
    assert workbook['Bill of Quantities']['B5'].data_type == 's'


def test_legacy_generation_also_creates_a_stored_snapshot(store):
    from app.routers.boq import generate_boq
    from app.models.models import QuantityCalculation
    db,drawing,owner = store
    drawing.elements[0].quantity_calc = QuantityCalculation(formula='volume',
        formula_expression='length * height * thickness', inputs_json='{"length":4,"height":3,"thickness":0.23}',
        quantity=2.76,unit='m3')
    db.commit()
    generate_boq(drawing.id,db,owner)
    db.expire_all()
    assert drawing.current_boq_version_id is not None
    version = db.get(BOQVersion,drawing.current_boq_version_id)
    stored = json.loads(version.snapshot_json)
    assert stored['items'][0]['quantity'] == '2.76'
    assert stored['items'][0]['calc_status'] == 'uncosted'
    assert 'Legacy gross' in stored['template']['name']


def test_large_valid_costs_round_without_decimal_context_failure():
    from app.services.boq_engine.versions import cost_summary
    rows = [{'quantity':'1000000000000','rate':'1000000000000','category':'A'} for _ in range(140)]
    result = cost_summary(rows,'100')
    assert result['subtotal'] == '140000000000000000000000000.00'
    assert result['grand_total'] == '280000000000000000000000000.00'


def test_diff_includes_rate_source_changes_even_when_quantities_match(store):
    from app.services.boq_engine.versions import version_diff
    db,drawing,owner = store
    template = seed_template(db,owner.id)
    config = {'template_id':template.id,'opening_map':{'D':'W'}}
    first = json.loads(generate_version(db,drawing,owner,config).snapshot_json)
    template.source = 'Updated independently verified local schedule'
    template.source_date = '2026-12-11'
    second = json.loads(generate_version(db,drawing,owner,config).snapshot_json)
    changes = version_diff(first,second)
    assert any(row['key'] == 'template' and 'source' in row['changes'] for row in changes)


def test_snapshot_cannot_be_overwritten_via_bulk_sql(store):
    from sqlalchemy.exc import IntegrityError
    db,drawing,owner = store
    template = seed_template(db,owner.id)
    version = generate_version(db,drawing,owner,{'template_id':template.id,'opening_map':{'D':'W'}})
    vid,original = version.id,version.snapshot_json
    with pytest.raises(IntegrityError,match='immutable'):
        db.execute(update(BOQVersion).where(BOQVersion.id == vid).values(snapshot_json='{}'))
        db.commit()
    db.rollback()
    assert db.get(BOQVersion,vid).snapshot_json == original


@pytest.mark.parametrize('angle', [0,45,90,180])
def test_rotated_and_translated_opening_has_same_net_area(angle):
    radians = math.radians(angle)
    def rotate(x,y):
        return [10+x*math.cos(radians)-y*math.sin(radians), 20+x*math.sin(radians)+y*math.cos(radians)]
    wall = element('W','wall',{'length':4,'height':3,'thickness':.23},[rotate(0,0),rotate(4,0)])
    door = element('D','door',{'width':.9,'height':2.1},[rotate(1,0),rotate(1.9,0)])
    result = wall_inputs([wall,door],{'D':'W'},'m')['W']
    assert result['opening_area'] == 1.89


def test_rejected_opening_is_not_deducted_and_vertical_nonoverlap_is_allowed():
    wall = element('W','wall',{'length':4,'height':3,'thickness':.23},[[0,0],[4,0]])
    low = element('L','window',{'width':1,'height':1,'sill_height':0},[[1,0],[2,0]])
    high = element('H','window',{'width':1,'height':1,'sill_height':1.5},[[1,0],[2,0]])
    assert wall_inputs([wall,low,high],{'L':'W','H':'W'},'m')['W']['opening_area'] == 2
    high.verification_status = 'rejected'
    assert wall_inputs([wall,low,high],{'L':'W'},'m')['W']['opening_area'] == 1


def test_nonfinite_geometry_stops_deduction():
    wall = element('W','wall',{'length':4,'height':3,'thickness':.23},[[0,0],[4,0]])
    door = element('D','door',{'width':.9,'height':2.1},[[float('nan'),0]])
    with pytest.raises(ValueError,match='geometry'):
        wall_inputs([wall,door],{'D':'W'},'m')


def test_deleting_drawing_removes_versions_before_sqlite_reuses_its_id(store):
    db,drawing,owner = store
    template = seed_template(db,owner.id)
    version = generate_version(db,drawing,owner,{'template_id':template.id,'opening_map':{'D':'W'}})
    did,vid = drawing.id,version.id
    db.delete(drawing)
    db.commit()
    replacement = Drawing(owner_id=owner.id,name='replacement',filename='new.dxf',filepath='unused')
    db.add(replacement)
    db.commit()
    assert replacement.id == did, 'This guard must exercise SQLite row-ID reuse'
    with Session(db.get_bind()) as fresh:
        assert fresh.get(BOQVersion,vid) is None, 'Old snapshots must not attach to the replacement drawing'


def test_all_default_rules_have_independent_quantities_costs_and_traces(store):
    db,drawing,owner = store
    drawing.elements.extend([
        element('N','window',{'width':1.2,'height':1.2,'count':1},[[2.5,0],[3.7,0]]),
        element('W2','wall',{'length':2,'height':3,'thickness':.23},[[0,2],[2,2]]),
        element('R','room',{'area':6},[[0,0],[3,0],[3,2],[0,2]])])
    template = seed_template(db,owner.id)
    snapshot = json.loads(generate_version(db,drawing,owner,{
        'template_id':template.id,'opening_map':{'D':'W','N':'W'},'contingency_percent':'5'}).snapshot_json)
    rows = {r['key']:r for r in snapshot['items']}
    # (12 - 1.89 - 1.44)*.23 + 2*3*.23 = 3.3741; both faces = 29.34.
    assert {key:Decimal(row['quantity']) for key,row in rows.items()} == {
        'masonry':Decimal('3.3741'),'doors':Decimal(1),'windows':Decimal(1),
        'flooring':Decimal(6),'plaster':Decimal('29.34'),'paint':Decimal('29.34')}
    assert snapshot['summary'] == {'categories':{'Masonry':'20244.60','Openings':'8500.00','Finishes':'14788.80'},
        'subtotal':'43533.40','contingency_percent':'5','contingency':'2176.67','grand_total':'45710.07'}
    assert len(rows['masonry']['traces']) == 2
    assert len(rows['masonry']['traces'][0]['opening_sources']) == 2


@pytest.mark.parametrize('key',['summary','template','manual-1'])
def test_reserved_rule_keys_cannot_collide_with_diff_and_manual_lines(store,key):
    db,drawing,owner = store
    rule = {'key':key,'element_type':'wall','description':'x','formula':'length',
            'unit':'m','category':'Walls','rate':'0'}
    with pytest.raises((HTTPException,ValueError)):
        costing.create_template(drawing.id,TemplateIn(name='Reserved',rules=[rule]),db,owner)


def test_user_template_name_cannot_change_snapshot_mode_or_export_types(store):
    db,drawing,owner = store
    template = seed_template(db,owner.id)
    template.name = 'Legacy gross is just my template name'
    version = generate_version(db,drawing,owner,{'template_id':template.id,'opening_map':{'D':'W'}})
    snapshot = json.loads(version.snapshot_json)
    assert snapshot['rate_label'].startswith('SAMPLE RATES')
    assert load_workbook(export_version(version))['Bill of Quantities']['D5'].value == '2.3253'
