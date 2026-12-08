"""Step 2: upload hardening (D01-D04, D16). Extra guards beyond the original defect tests."""
import re
from pathlib import Path

import pytest

from app.config import settings
from app.models.models import Drawing
from tests.conftest import upload
from tests.dxf_factory import build_plan, CORRUPT_DXF

SAMPLES = Path(__file__).resolve().parents[1] / "uploads"


def test_stored_file_has_server_generated_name(client, upload_dir):
    r = upload(client, build_plan("mm"), "My Plan (final).dxf")
    assert r.status_code == 200
    files = list(upload_dir.glob("*"))
    assert len(files) == 1 and re.fullmatch(r"[0-9a-f]{32}\.dxf", files[0].name)
    assert r.json()["filename"] == "My Plan (final).dxf"  # original name kept for display only


@pytest.mark.parametrize("evil", ["../../evil.dxf", "..\\..\\evil.dxf", "/etc/evil.dxf", "C:\\Windows\\evil.dxf"])
def test_path_tricks_never_leave_upload_dir(client, upload_dir, tmp_root, evil):
    before = set(tmp_root.rglob("*.dxf"))
    r = upload(client, build_plan("mm"), evil)
    assert r.status_code == 200
    assert r.json()["filename"] == "evil.dxf"  # directory part stripped
    created = set(tmp_root.rglob("*.dxf")) - before
    assert len(created) == 1 and next(iter(created)).parent == upload_dir


def test_upload_size_limit_is_configurable(client, upload_dir, monkeypatch):
    monkeypatch.setattr(settings, "MAX_UPLOAD_MB", 1)
    r = upload(client, b"0\nSECTION\n" + b"x" * (2 * 1024 * 1024), "big.dxf")
    assert r.status_code == 413
    assert list(upload_dir.glob("*")) == []  # partial file removed


def test_extension_check_is_case_insensitive(client):
    assert upload(client, build_plan("mm"), "PLAN.DXF").status_code == 200


def test_blank_custom_name_falls_back_to_filename(client):
    r = client.post("/api/drawings/upload", data={"name": "   "},
                    files={"file": ("house.dxf", build_plan("mm"), "application/dxf")})
    assert r.json()["name"] == "house"


def test_corrupt_upload_creates_no_database_row(client, db):
    assert upload(client, CORRUPT_DXF, "bad.dxf").status_code == 422
    assert db.query(Drawing).count() == 0


@pytest.mark.skipif(not SAMPLES.exists(), reason="sample folder not present")
def test_every_valid_sample_in_project_still_uploads(client):
    files = sorted(SAMPLES.glob("*.dxf"))
    assert files, "no samples found"
    for f in files:
        r = upload(client, f.read_bytes(), f.name)
        expected = 422 if f.name == "sample_corrupt.dxf" else 200
        assert r.status_code == expected, f"{f.name}: {r.status_code} {r.text}"
