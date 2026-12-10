"""Owner-scoped real HTTP persistence; execute in user terminal, not sandbox."""
import json
import ezdxf
import pytest
from sqlalchemy.orm import Session
from app.database import engine
from app.models.models import Drawing,User
from tests.conftest import upload
from tests.dxf_factory import _to_bytes


def messy_bytes():
    doc=ezdxf.new();doc.header['$INSUNITS']=6;doc.layers.add('ODD')
    for a,b in [((0,0),(4,0)),((4,0),(4,4)),((4,4),(0,4)),((0,4),(0,0))]:
        doc.modelspace().add_line(a,b,dxfattribs={'layer':'ODD'})
        doc.modelspace().add_line(b,a,dxfattribs={'layer':'ODD'})
    return _to_bytes(doc)


def test_http_mapping_persistence_review_reset_and_advisory_purity(client):
    response=upload(client,messy_bytes())
    assert response.status_code==200,response.text
    did=response.json()['id'];base=f'/api/drawings/{did}'
    initial=client.get(base+'/layer-mapping')
    assert initial.status_code==200,initial.text
    assert initial.json()['inventory'][0]['name']=='ODD'
    mapping={'layers':{'ODD':{'type':'wall','wall_mode':'centerline'}}}
    saved=client.put(base+'/layer-mapping',json=mapping)
    assert saved.status_code==200,saved.text
    assert client.get(base+'/layer-mapping').json()['layers']==mapping['layers']
    elements=client.get(base+'/elements').json()['elements']
    assert len([e for e in elements if e['type']=='wall'])==4
    assert sum(e['measurements']['length'] for e in elements if e['type']=='wall')==16
    for e in elements:
        assert client.post(f"/api/elements/{e['id']}/verify",json={}).status_code==200
    generated=client.post(base+'/boq/generate')
    assert generated.status_code==200,generated.text
    assert generated.json()['items'][0]['quantity']==pytest.approx(11.04)
    before=client.get(base+'/boq').json()
    versions=client.get(base+'/boq-versions').json()
    assert client.get(base+'/validation').json()['stale'] is True
    checked=client.post(base+'/validation/recheck')
    assert checked.status_code==200 and checked.json()['advisory_only'] is True
    assert checked.json()['stale'] is False
    assert client.get(base+'/boq').json()==before
    assert client.get(base+'/boq-versions').json()==versions
    assert client.put(base+'/layer-mapping',json=mapping).status_code==200
    assert all(e['verification_status']=='pending' for e in client.get(base+'/elements').json()['elements'])
    assert client.get(base).json()['boq_stale'] is True
    assert client.get(base+'/boq-versions').json()==versions


@pytest.mark.parametrize('path,method,body',[
    ('layer-mapping','get',None),('layer-mapping','put',{'layers':{}}),
    ('validation','get',None),('validation/recheck','post',None)])
def test_http_mapping_and_validation_require_owner_and_auth(client,path,method,body):
    with Session(engine) as db:
        user=User(username='foreign',password_hash='unused');db.add(user);db.flush()
        drawing=Drawing(owner_id=user.id,name='foreign',filename='unused.dxf',filepath='unused')
        db.add(drawing);db.commit();did=drawing.id
    kwargs={'json':body} if body is not None else {}
    response=client.request(method,f'/api/drawings/{did}/{path}',**kwargs)
    assert response.status_code==404,response.text
    anonymous=client.request(method,f'/api/drawings/{did}/{path}',headers={'Authorization':''},**kwargs)
    assert anonymous.status_code==401,anonymous.text


def test_http_unknown_mapping_layer_rejected_without_data_loss(client):
    response=upload(client,messy_bytes());did=response.json()['id'];base=f'/api/drawings/{did}'
    invalid=client.put(base+'/layer-mapping',json={'layers':{'NONEXISTENT':{'type':'wall'}}})
    assert invalid.status_code==422
    assert client.get(base+'/layer-mapping').json()['layers']=={}
    assert client.get(base).json()['status']=='uploaded'
