"""Behaviour that works TODAY. These tests lock it in so later changes cannot break it.
Expected values are hand-calculated in dxf_factory.py, not taken from the app's own output."""
import io
import json
import pytest
from openpyxl import load_workbook

from app.models.models import AuditLog
from tests.conftest import upload, upload_and_process, boq_by_sr, elements, verify_all
from tests.dxf_factory import (build_plan, build_empty, CORRUPT_DXF,
                               EXPECTED_WALL_VOLUME_M3, EXPECTED_ROOM_AREA_M2)


def test_health(client):
    assert client.get("/api/health").status_code == 200


def test_mm_plan_end_to_end_quantities(client):
    out = upload_and_process(client, build_plan("mm"))
    assert out["status"] == "processed"
    assert out["unit"] == "mm" and out["unit_confident"] is True
    boq = boq_by_sr(client, out["id"])
    assert boq[1]["element_type"] == "wall" and boq[1]["quantity"] == pytest.approx(EXPECTED_WALL_VOLUME_M3)
    assert boq[2]["element_type"] == "door" and boq[2]["quantity"] == 2
    assert boq[3]["element_type"] == "window" and boq[3]["quantity"] == 2
    assert boq[4]["element_type"] == "room" and boq[4]["quantity"] == pytest.approx(EXPECTED_ROOM_AREA_M2)


def test_metre_plan_gives_same_wall_volume_as_mm_plan(client):
    mm = upload_and_process(client, build_plan("mm"), "mm.dxf")
    m = upload_and_process(client, build_plan("m"), "m.dxf")
    assert boq_by_sr(client, m["id"])[1]["quantity"] == pytest.approx(boq_by_sr(client, mm["id"])[1]["quantity"])


def test_processing_is_deterministic(client):
    a = upload_and_process(client, build_plan("mm"), "a.dxf")
    b = upload_and_process(client, build_plan("mm"), "b.dxf")
    qa = {k: v["quantity"] for k, v in boq_by_sr(client, a["id"]).items()}
    qb = {k: v["quantity"] for k, v in boq_by_sr(client, b["id"]).items()}
    assert qa == qb


def test_wall_measurements_are_in_metres_with_defaults(client):
    out = upload_and_process(client, build_plan("mm"))
    walls = [e for e in elements(client, out["id"]) if e["type"] == "wall"]
    assert len(walls) == 5
    assert sorted(round(w["measurements"]["length"], 3) for w in walls) == [4.0, 4.0, 4.0, 9.0, 9.0]
    assert all(w["measurements"]["height"] == 3.0 and w["measurements"]["thickness"] == 0.23 for w in walls)


def test_corrupt_dxf_is_rejected_at_upload(client, upload_dir):
    r = upload(client, CORRUPT_DXF, "bad.dxf")
    assert r.status_code == 422 and "corrupt" in r.json()["detail"].lower()
    assert list(upload_dir.glob("*")) == []  # temp file removed


def test_empty_drawing_processes_with_zero_elements(client):
    out = upload_and_process(client, build_empty(), "empty.dxf")
    assert out["status"] == "processed" and out["total_elements"] == 0


def test_non_dxf_extension_rejected(client):
    assert upload(client, b"hello", "notes.txt").status_code == 400


def test_empty_file_rejected(client):
    assert upload(client, b"", "empty.dxf").status_code == 400


def test_unknown_drawing_returns_404(client):
    assert client.get("/api/drawings/99999").status_code == 404
    assert client.get("/api/drawings/99999/boq").status_code == 404


def _wall_of_length(client, did, length):
    return next(e for e in elements(client, did)
                if e["type"] == "wall" and abs(e["measurements"]["length"] - length) < 1e-6)


def test_verify_marks_element_and_writes_audit(client, db):
    out = upload_and_process(client, build_plan("mm"))
    el = elements(client, out["id"])[0]
    r = client.post(f"/api/elements/{el['id']}/verify", json={"verified_by": "tester"})
    assert r.status_code == 200 and r.json()["verification_status"] == "verified"
    assert db.query(AuditLog).filter_by(element_id=el["id"], action="verify").count() == 1


def test_reject_excludes_element_from_boq_and_logs_reason(client, db):
    out = upload_and_process(client, build_plan("mm"))
    wall9 = _wall_of_length(client, out["id"], 9.0)
    r = client.post(f"/api/elements/{wall9['id']}/reject", json={"reason": "duplicate", "rejected_by": "tester"})
    assert r.status_code == 200 and r.json()["verification_status"] == "rejected"
    expected = EXPECTED_WALL_VOLUME_M3 - 9.0 * 3.0 * 0.23
    assert boq_by_sr(client, out["id"])[1]["quantity"] == pytest.approx(expected)
    log = db.query(AuditLog).filter_by(element_id=wall9["id"], action="reject").one()
    assert json.loads(log.details_json)["reason"] == "duplicate"


def test_editing_height_recalculates_quantity(client):
    out = upload_and_process(client, build_plan("mm"))
    wall9 = _wall_of_length(client, out["id"], 9.0)
    r = client.patch(f"/api/elements/{wall9['id']}", json={"measurements": {"height": 4.0}})
    assert r.status_code == 200 and r.json()["measurements"]["height"] == 4.0
    expected = EXPECTED_WALL_VOLUME_M3 + 9.0 * 1.0 * 0.23
    assert boq_by_sr(client, out["id"])[1]["quantity"] == pytest.approx(expected)


def test_traceability_covers_every_element(client):
    out = upload_and_process(client, build_plan("mm"))
    r = client.get(f"/api/drawings/{out['id']}/traceability")
    assert r.status_code == 200 and r.json()["total"] == out["total_elements"]


def test_excel_export_has_boq_and_traceability_sheets(client):
    out = upload_and_process(client, build_plan("mm"))
    verify_all(client, out["id"])
    client.post(f"/api/drawings/{out['id']}/boq/generate")
    r = client.get(f"/api/drawings/{out['id']}/export/excel")
    assert r.status_code == 200
    wb = load_workbook(io.BytesIO(r.content))
    assert wb.sheetnames == ["Bill of Quantities", "Traceability"]


def test_delete_drawing(client):
    out = upload_and_process(client, build_plan("mm"))
    assert client.delete(f"/api/drawings/{out['id']}").status_code == 200
    assert client.get(f"/api/drawings/{out['id']}").status_code == 404
