"""Real HTTP behavior through TestClient; run in user terminal if sandbox blocks."""
import pytest
from tests.conftest import upload_and_process, elements
from tests.dxf_factory import build_plan


def test_registration_login_and_anonymous_denied(client):
    client.headers.pop('Authorization', None)
    assert client.get('/api/drawings').status_code == 401
    payload = {'username': 'second-user', 'password': 'second-user-password'}
    assert client.post('/api/auth/register', json=payload).status_code == 201
    assert client.post('/api/auth/register', json=payload).status_code == 409
    assert client.post('/api/auth/login', json={**payload, 'password': 'incorrect-password'}).status_code == 401
    login = client.post('/api/auth/login', json=payload)
    assert login.status_code == 200
    token = login.json()['access_token']
    assert client.get('/api/auth/me', headers={'Authorization': f'Bearer {token}'}).json()['username'] == payload['username']
    assert client.get('/api/drawings', headers={'Authorization': 'Bearer malformed'}).status_code == 401
    assert client.post('/api/auth/register', json={'username': 'demo', 'password': 'reserved-password'}).status_code in (409, 422)


@pytest.mark.parametrize('method,suffix', [
    ('GET', ''), ('PATCH', ''), ('DELETE', ''), ('POST', '/process'),
    ('POST', '/unit'), ('PATCH', '/viewer-preferences'), ('GET', '/elements'), ('GET', '/boq'),
    ('POST', '/boq/generate'), ('GET', '/traceability'), ('GET', '/export/excel'),
])
def test_cross_user_drawing_routes_return_404(client, method, suffix):
    drawing = upload_and_process(client, build_plan('mm'))
    client.post('/api/auth/register', json={'username': 'other-user', 'password': 'other-user-password'})
    token = client.post('/api/auth/login', json={'username': 'other-user', 'password': 'other-user-password'}).json()['access_token']
    kwargs = {'headers': {'Authorization': f'Bearer {token}'}}
    if method in ('PATCH', 'POST'):
        kwargs['json'] = {'theme': 'dark'} if suffix == '/viewer-preferences' else {'name': 'stolen', 'unit': 'm'}
    assert client.request(method, f"/api/drawings/{drawing['id']}{suffix}", **kwargs).status_code == 404
    assert client.get('/api/drawings', headers=kwargs['headers']).json()['drawings'] == []


@pytest.mark.parametrize('method,suffix', [('PATCH', ''), ('POST', '/verify'), ('POST', '/reject')])
def test_cross_user_element_routes_return_404(client, method, suffix):
    drawing = upload_and_process(client, build_plan('mm'))
    element = elements(client, drawing['id'])[0]
    demo_token = client.post('/api/auth/demo').json()['access_token']
    response = client.request(method, f"/api/elements/{element['id']}{suffix}",
                              headers={'Authorization': f'Bearer {demo_token}'}, json={'reason': 'no access', 'measurements': {'height': 9}})
    assert response.status_code == 404


def test_actor_is_authenticated_and_demo_is_separate(client, db):
    from app.models.models import AuditLog
    drawing = upload_and_process(client, build_plan('mm'))
    element = elements(client, drawing['id'])[0]
    response = client.patch(f"/api/elements/{element['id']}", json={'measurements': {'height': 3.5}, 'performed_by': 'forged-user'})
    assert response.status_code == 200
    assert response.json()['verified_by'] == 'test-user'
    assert db.query(AuditLog).filter_by(element_id=element['id'], action='edit').one().user == 'test-user'
    assert client.post('/api/demo/reset').status_code == 403
    demo_token = client.post('/api/auth/demo').json()['access_token']
    demo_headers = {'Authorization': f'Bearer {demo_token}'}
    assert client.post('/api/demo/reset', headers=demo_headers).status_code == 200
    assert client.get(f"/api/drawings/{drawing['id']}", headers=demo_headers).status_code == 404
    assert client.get(f"/api/drawings/{drawing['id']}").status_code == 200


def test_allowed_cors_origin(client):
    response = client.options('/api/drawings', headers={'Origin': 'http://localhost:5173', 'Access-Control-Request-Method': 'GET'})
    assert response.status_code == 200
    assert response.headers['access-control-allow-origin'] == 'http://localhost:5173'


def test_viewer_preferences_http_roundtrip(client):
    drawing = upload_and_process(client, build_plan('mm'))
    base = f"/api/drawings/{drawing['id']}"
    response = client.patch(base + '/viewer-preferences', json={'theme': 'dark', 'zoom': 2, 'labels': 'all'})
    assert response.status_code == 200, response.text
    restored = client.get(base).json()
    assert restored['viewer_preferences']['theme'] == 'dark'
    assert restored['viewer_preferences']['zoom'] == 2
    assert restored['viewer_preferences']['labels'] == 'all'
    assert restored['unit'] == drawing['unit']
    assert restored['verified_elements'] == drawing['verified_elements']
    assert restored['boq_stale'] == drawing['boq_stale']
    assert client.patch(base + '/viewer-preferences', json={'zoom': 999}).status_code == 422
