r"""Manual loopback-only HTTP/browser acceptance with disposable storage.

Run from backend: .\.venv312\Scripts\python.exe -m scripts.smoke_step5 --serve
No production DB is used. This script has not been run in the restricted sandbox.
"""
import argparse
import os
import secrets
from pathlib import Path
import socket
import subprocess
import sys
import tempfile
import time

import httpx
from tests.dxf_factory import build_plan


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--serve', action='store_true')
    args = parser.parse_args()
    port = 8015
    # Fail if occupied: never send checks to an unrelated existing backend.
    with socket.socket() as probe:
        probe.bind(('127.0.0.1', port))
    temp = Path(tempfile.mkdtemp(prefix='cad2boq_step5_'))
    env = dict(os.environ, DATABASE_URL=f"sqlite:///{(temp / 'review.db').as_posix()}",
               UPLOAD_DIR=str(temp / 'uploads'), SAMPLE_DXF_DIR=str(temp / 'samples'),
               SECRET_KEY=secrets.token_urlsafe(48), DEBUG='false')
    with (temp / 'server.log').open('w', encoding='utf-8') as log:
        process = subprocess.Popen(
            [sys.executable, '-m', 'uvicorn', 'app.main:app', '--host', '127.0.0.1', '--port', str(port)],
            cwd=Path(__file__).resolve().parents[1], env=env, stdout=log, stderr=subprocess.STDOUT,
            creationflags=subprocess.CREATE_NO_WINDOW if os.name == 'nt' else 0)
        try:
            with httpx.Client(base_url=f'http://127.0.0.1:{port}/api', timeout=5, trust_env=False,
                              follow_redirects=False) as client:
                deadline = time.monotonic() + 30
                while True:
                    try:
                        if client.get('/health').status_code == 200:
                            break
                    except httpx.TransportError:
                        pass
                    if process.poll() is not None or time.monotonic() >= deadline:
                        raise RuntimeError(f'Startup failed: {temp / "server.log"}')
                    time.sleep(.1)

                def checked(method, url, status=200, **kwargs):
                    response = client.request(method, url, **kwargs)
                    assert response.status_code == status, response.text
                    print(f'{method} {url} -> {status}', flush=True)
                    return response

                checked('GET', '/drawings', 401)
                alice = {'username': 'review-alice', 'password': 'review-alice-password'}
                bob = {'username': 'review-bobby', 'password': 'review-bobby-password'}
                checked('POST', '/auth/register', 201, json=alice)
                checked('POST', '/auth/register', 201, json=bob)
                a = checked('POST', '/auth/login', json=alice).json()
                b = checked('POST', '/auth/login', json=bob).json()
                client.headers['Authorization'] = 'Bearer ' + a['access_token']
                b_headers = {'Authorization': 'Bearer ' + b['access_token']}

                def upload():
                    drawing = checked('POST', '/drawings/upload', files={
                        'file': ('unitless-blocks.dxf', build_plan('unitless', door_style='insert'), 'application/dxf')}).json()
                    did = drawing['id']
                    out = checked('POST', f'/drawings/{did}/process').json()
                    assert out['unit'] == 'm' and not out['unit_confident']
                    return did

                did = upload()
                base = f'/drawings/{did}'
                for method, suffix in [('GET', ''), ('PATCH', ''), ('DELETE', ''), ('POST', '/process'), ('POST', '/unit'), ('GET', '/elements'), ('GET', '/boq'), ('POST', '/boq/generate'), ('GET', '/traceability'), ('GET', '/export/excel')]:
                    kwargs = {'headers': b_headers}
                    if method in ('POST', 'PATCH'):
                        kwargs['json'] = {'name': 'forbidden', 'unit': 'm'}
                    checked(method, base + suffix, 404, **kwargs)
                assert checked('GET', '/drawings', headers=b_headers).json()['drawings'] == []
                demo = checked('POST', '/auth/demo').json()
                demo_headers = {'Authorization': 'Bearer ' + demo['access_token']}
                checked('POST', '/demo/reset', 403)
                checked('POST', '/demo/reset', headers=demo_headers)
                checked('GET', base, headers=demo_headers, status=404)
                checked('GET', base)

                checked('POST', base + '/boq/generate', 409)
                checked('GET', base + '/export/excel', 409)
                response = checked('POST', base + '/unit', json={'unit': 'm'}).json()
                assert response['warning'] and response['drawing']['unit_confident']
                drawing = checked('GET', base).json()
                assert drawing['unit'] == 'm' and drawing['unit_source'] == 'user-entered'
                elements = checked('GET', base + '/elements').json()['elements']
                assert all(e['verification_status'] == 'pending' for e in elements)
                doors = [e for e in elements if e['type'] == 'door']
                assert len(doors) == 2 and all(e['geometry']['points'] for e in doors)
                for element in elements:
                    checked('POST', f"/elements/{element['id']}/verify", json={'verified_by': 'step4-reviewer'})
                boq = checked('POST', base + '/boq/generate').json()
                quantities = {item['element_type']: item['quantity'] for item in boq['items']}
                assert quantities == {'wall': 20.7, 'door': 2, 'window': 2, 'room': 36}
                checked('POST', base + '/unit', json={'unit': 'm'})
                elements = checked('GET', base + '/elements').json()['elements']
                assert all(e['verification_status'] == 'pending' for e in elements)
                checked('GET', base + '/export/excel', 409)
                print('PASS: authenticated two-user isolation, shared demo reset, unit review and 20.7 m3 / 36 m2 quantities.', flush=True)
                if args.serve:
                    browser_id = upload()
                    print(f'Browser: http://127.0.0.1:5175/login; sign in as review-alice / review-alice-password, then open /drawing/{browser_id}', flush=True)
                    print(f'Isolated backend: http://127.0.0.1:{port}; logs: {temp}', flush=True)
                    print('Press Ctrl+C when browser review is complete.', flush=True)
                    process.wait()
        finally:
            process.terminate()
            try:
                process.wait(timeout=10)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait(timeout=5)


if __name__ == '__main__':
    main()
