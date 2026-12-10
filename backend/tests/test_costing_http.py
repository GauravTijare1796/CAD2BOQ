"""Real HTTP costing persistence; run in the user's terminal (TestClient)."""
import pytest
from sqlalchemy.orm import Session

from app.database import engine
from app.models.models import BOQTemplate, Drawing, Element, User


def make_drawing():
    with Session(engine) as db:
        owner = db.query(User).filter_by(username='test-user').one()
        drawing = Drawing(owner_id=owner.id, name='HTTP wall', filename='wall.dxf', filepath='unused',
                          status='processed', unit='m', unit_confident=True)
        db.add(drawing)
        db.flush()
        db.add(Element(drawing_id=drawing.id, element_id='W', type='wall', verification_status='verified',
                       measurements_json='{"length":4,"height":3,"thickness":0.23}',
                       geometry_json='{"points":[[0,0],[4,0]]}'))
        db.commit()
        return drawing.id


def test_http_default_templates_and_versions_persist(client):
    did = make_drawing()
    base = f'/api/drawings/{did}'
    response = client.get(base + '/templates')
    assert response.status_code == 200, response.text
    templates = response.json()
    with Session(engine) as db:
        assert db.get(BOQTemplate, templates[0]['id']) is not None
    assert client.get(base + '/templates').json() == templates
    body = {'name':'HTTP custom', 'rules':[{'key':'wall', 'element_type':'wall',
        'description':'Masonry', 'formula':'length * height * thickness', 'unit':'m3',
        'category':'Walls', 'rate':'100'}]}
    created = client.post(base + '/templates', json=body)
    assert created.status_code == 201, created.text
    config = {'template_id':created.json()['id'], 'rates':{'wall':'100'}}
    saved = client.put(base + '/boq-config', json=config)
    assert saved.status_code == 200, saved.text
    assert client.get(base + '/boq-config').json() == saved.json()
    first = client.post(base + '/boq-versions')
    assert first.status_code == 201, first.text
    vid = first.json()['id']
    before = client.get(base + f'/boq-versions/{vid}')
    assert before.status_code == 200, before.text
    assert before.json()['summary']['grand_total'] == '276.00'  # 4 * 3 * .23 * 100
    config['rates']['wall'] = '0'
    assert client.put(base + '/boq-config', json=config).status_code == 200
    second = client.post(base + '/boq-versions')
    assert second.status_code == 201, second.text
    newer = second.json()['id']
    listed = client.get(base + '/boq-versions')
    assert listed.status_code == 200
    assert [v['id'] for v in listed.json()] == [newer, vid]
    assert client.get(base + f'/boq-versions/{vid}').json() == before.json()
    diff = client.get(base + f'/boq-versions/{newer}/diff', params={'compare_to':vid})
    assert diff.status_code == 200, diff.text
    assert next(row for row in diff.json() if row['key'] == 'wall')['changes']['rate'] == {'before':'100', 'after':'0'}


def test_http_costing_requires_auth_and_owner(client):
    did = make_drawing()
    with Session(engine) as db:
        other = User(username='other', password_hash='unused')
        db.add(other)
        db.flush()
        foreign = Drawing(owner_id=other.id, name='foreign', filename='other.dxf', filepath='unused')
        db.add(foreign)
        db.commit()
        foreign_id = foreign.id
    operations = [('get','templates',None), ('post','templates',{'name':'x','rules':[{
        'key':'wall','element_type':'wall','description':'x','formula':'length','unit':'m','category':'x'}]}),
        ('get','boq-config',None), ('put','boq-config',{}), ('get','boq-versions',None),
        ('post','boq-versions',None), ('get','boq-versions/999',None),
        ('get','boq-versions/999/diff?compare_to=998',None)]
    operations.extend([('get','boq-versions/999/excel',None),
        ('patch','boq-version-view',{'selected_version_id':None,'compare_version_id':None})])
    for method, suffix, body in operations:
        kwargs = {'json':body} if body is not None else {}
        denied = client.request(method, f'/api/drawings/{foreign_id}/{suffix}', **kwargs)
        assert denied.status_code == 404, denied.text
        anonymous = client.request(method, f'/api/drawings/{did}/{suffix}', headers={'Authorization':''}, **kwargs)
        assert anonymous.status_code == 401, anonymous.text


@pytest.mark.parametrize('expression', ["__import__('os')", 'length.real', 'abs(length)',
                                      'area', 'length / 0', 'length / (2 - 2)'])
def test_http_invalid_formula_is_not_persisted(client, expression):
    did = make_drawing()
    body = {'name':'Rejected formula', 'rules':[{'key':'wall', 'element_type':'wall',
        'description':'Invalid', 'formula':expression, 'unit':'m', 'category':'Walls', 'rate':'0'}]}
    response = client.post(f'/api/drawings/{did}/templates', json=body)
    assert response.status_code == 422, response.text
    with Session(engine) as db:
        assert db.query(BOQTemplate).count() == 0


def test_http_selected_excel_and_selection_survive_changed_current_data(client):
    from io import BytesIO
    from openpyxl import load_workbook
    from app.models.models import BOQVersion
    did = make_drawing()
    base = f'/api/drawings/{did}'
    template = client.get(base + '/templates').json()[0]
    config = {'template_id':template['id'],'rates':{'masonry':'100','plaster':'0','paint':'0'}}
    assert client.put(base + '/boq-config',json=config).status_code == 200
    created = client.post(base + '/boq-versions')
    assert created.status_code == 201, created.text
    first = created.json()['id']
    snapshot = client.get(base + f'/boq-versions/{first}').json()
    config['rates']['masonry'] = '0'
    assert client.put(base + '/boq-config',json=config).status_code == 200
    second = client.post(base + '/boq-versions').json()['id']
    view = {'selected_version_id':first,'compare_version_id':second}
    assert client.patch(base + '/boq-version-view',json=view).status_code == 200
    restored = client.get(base + '/boq-config').json()
    assert all(restored[key] == value for key,value in view.items())
    with Session(engine) as db:
        drawing = db.get(Drawing,did)
        drawing.name = 'Changed later'
        drawing.boq_stale = True
        db.commit()
    for suffix in ['excel', 'pdf']:
        assert client.get(base + f'/boq-versions/{first}/{suffix}').status_code == 409
    assert client.get(base + '/export/excel').status_code == 409
    assert client.post(base + '/boq-versions').status_code == 201
    response = client.get(base + f'/boq-versions/{first}/excel')
    assert response.status_code == 200, response.text
    sheet = load_workbook(BytesIO(response.content))['Bill of Quantities']
    fields = ['sr_no','description','unit','quantity','rate','amount','category','formula','calc_status']
    for index,row in enumerate(snapshot['items'],5):
        assert [sheet.cell(index,col).value for col in range(1,10)] == [row[key] for key in fields]
    assert 'Changed later' not in sheet['A1'].value
    from pypdf import PdfReader
    pdf = client.get(base + f'/boq-versions/{first}/pdf')
    assert pdf.status_code == 200, pdf.text
    text = '\n'.join(page.extract_text() for page in PdfReader(BytesIO(pdf.content)).pages)
    assert '276.00' in text and '2.7600' in text and 'SAMPLE RATES' in text
    assert 'Changed later' not in text
    assert client.get(base + '/boq-versions/999999/excel').status_code == 404
    denied = client.patch(base + '/boq-version-view',json={'selected_version_id':999999})
    assert denied.status_code == 404
    other_drawing = make_drawing()
    assert client.get(f'/api/drawings/{other_drawing}/boq-versions/{first}/excel').status_code == 404


@pytest.mark.parametrize('patch', [{'rates':{'masonry':'-1'}}, {'rates':{'unknown':'10'}},
                                  {'contingency_percent':'101'}])
def test_http_invalid_rate_configuration_is_not_saved(client,patch):
    did = make_drawing()
    base = f'/api/drawings/{did}'
    template = client.get(base + '/templates').json()[0]
    response = client.put(base + '/boq-config',json={'template_id':template['id'],**patch})
    assert response.status_code == 422, response.text
    assert client.get(base + '/boq-config').json()['template_id'] is None
