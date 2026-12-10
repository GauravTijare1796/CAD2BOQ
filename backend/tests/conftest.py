"""Test isolation: every run uses a throw-away database and upload folder.
The environment variables MUST be set before the app is imported."""
import os
import shutil
import tempfile
from pathlib import Path

_TMP = Path(tempfile.mkdtemp(prefix="cad2boq_tests_"))
os.environ["DATABASE_URL"] = f"sqlite:///{(_TMP / 'test.db').as_posix()}"
os.environ["UPLOAD_DIR"] = (_TMP / "uploads").as_posix()
os.environ["SAMPLE_DXF_DIR"] = (_TMP / "samples").as_posix()

import pytest
from fastapi.testclient import TestClient

from app.database import Base, engine, SessionLocal
from app.main import app


@pytest.fixture()
def client():
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    up = Path(os.environ["UPLOAD_DIR"])
    shutil.rmtree(up, ignore_errors=True)
    up.mkdir(parents=True, exist_ok=True)
    # No `with` block on purpose: skips the startup hook that seeds the demo drawing,
    # so each test starts from an empty database.
    result = TestClient(app)
    payload = {'username': 'test-user', 'password': 'test-user-password'}
    registered = result.post('/api/auth/register', json=payload)
    assert registered.status_code == 201, registered.text
    login = result.post('/api/auth/login', json=payload)
    assert login.status_code == 200, login.text
    result.headers['Authorization'] = 'Bearer ' + login.json()['access_token']
    return result


@pytest.fixture()
def db():
    session = SessionLocal()
    try:
        yield session
    finally:
        session.close()


@pytest.fixture()
def upload_dir() -> Path:
    return Path(os.environ["UPLOAD_DIR"])


@pytest.fixture()
def tmp_root() -> Path:
    return _TMP


def upload(client, content: bytes, filename="plan.dxf"):
    return client.post("/api/drawings/upload", files={"file": (filename, content, "application/dxf")})


def upload_and_process(client, content: bytes, filename="plan.dxf") -> dict:
    r = upload(client, content, filename)
    assert r.status_code == 200, r.text
    did = r.json()["id"]
    p = client.post(f"/api/drawings/{did}/process")
    assert p.status_code == 200, p.text
    out = p.json()
    out["id"] = did
    return out


def boq_by_sr(client, did: int) -> dict:
    # Setup for legacy quantity tests: complete pending review and explicitly generate.
    # Preserve rejected/modified decisions made by the test.
    for el in elements(client, did):
        if el["verification_status"] == "pending":
            client.post(f"/api/elements/{el['id']}/verify", json={"verified_by": "tester"})
    generated = client.post(f"/api/drawings/{did}/boq/generate")
    assert generated.status_code == 200, generated.text
    r = client.get(f"/api/drawings/{did}/boq")
    assert r.status_code == 200, r.text
    return {i["sr_no"]: i for i in r.json()["items"]}


def elements(client, did: int) -> list:
    r = client.get(f"/api/drawings/{did}/elements")
    assert r.status_code == 200, r.text
    return r.json()["elements"]


def verify_all(client, did: int, user: str = "tester") -> None:
    """Use after the verification gate (defects D05/D06) is fixed: review every element before reading the BOQ."""
    for el in elements(client, did):
        client.post(f"/api/elements/{el['id']}/verify", json={"verified_by": user})
