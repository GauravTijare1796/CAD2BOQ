"""Confirmed defects, written as the behaviour we WANT.

Each test is marked xfail(strict=True): it is expected to fail today.
When you fix a defect, the test starts passing, pytest reports XPASS(strict) as a failure,
and you delete the xfail marker -> the test becomes a permanent regression guard.
One defect = one commit. Never remove a marker without fixing the defect.
"""
import pytest

from app.models.models import AuditLog, BOQItem, Drawing
from tests.conftest import upload, upload_and_process, boq_by_sr, elements, verify_all
from tests.dxf_factory import build_plan, CORRUPT_DXF

defect = lambda code, why: pytest.mark.xfail(strict=True, reason=f"{code}: {why}")


def test_upload_cannot_write_outside_upload_dir(client, upload_dir):
    upload(client, build_plan("mm"), "../escaped.dxf")
    assert not (upload_dir.parent / "escaped.dxf").exists()


def test_oversized_upload_rejected(client):
    r = upload(client, b"0\nSECTION\n" + b"x" * (51 * 1024 * 1024), "big.dxf")
    assert r.status_code in (400, 413)


def test_same_filename_does_not_overwrite(client):
    a = upload(client, build_plan("mm"), "plan.dxf").json()
    b = upload(client, build_plan("m"), "plan.dxf").json()
    assert a["id"] != b["id"]
    from app.database import SessionLocal
    s = SessionLocal()
    try:
        paths = {d.filepath for d in s.query(Drawing).all()}
    finally:
        s.close()
    assert len(paths) == 2


def test_upload_honours_custom_name(client):
    r = client.post("/api/drawings/upload", data={"name": "My House"},
                    files={"file": ("plan.dxf", build_plan("mm"), "application/dxf")})
    assert r.json()["name"] == "My House"


def test_export_blocked_while_elements_pending(client):
    out = upload_and_process(client, build_plan("mm"))
    assert client.get(f"/api/drawings/{out['id']}/export/excel").status_code == 409


def test_boq_does_not_count_unreviewed_elements(client):
    out = upload_and_process(client, build_plan("mm"))
    r = client.get(f"/api/drawings/{out['id']}/boq")
    assert r.status_code == 409 or r.json()["items"] == []


def test_unitless_drawing_assumes_metres_and_keeps_walls(client):
    out = upload_and_process(client, build_plan("unitless"))
    walls = [e for e in elements(client, out["id"]) if e["type"] == "wall"]
    assert len(walls) == 5 and out["unit_confident"] is False


def test_metre_drawing_without_room_layer_derives_rooms(client):
    out = upload_and_process(client, build_plan("m", room_layer=False))
    assert any(e["type"] == "room" for e in elements(client, out["id"]))


def test_edit_sets_modified_and_audits(client, db):
    out = upload_and_process(client, build_plan("mm"))
    el = next(e for e in elements(client, out["id"]) if e["type"] == "wall")
    client.patch(f"/api/elements/{el['id']}", json={"measurements": {"height": 3.5}})
    after = next(e for e in elements(client, out["id"]) if e["id"] == el["id"])
    assert after["verification_status"] == "modified"
    assert db.query(AuditLog).filter_by(element_id=el["id"], action="edit").count() == 1


def test_block_door_geometry_is_renderable(client):
    out = upload_and_process(client, build_plan("mm", door_style="insert"))
    doors = [e for e in elements(client, out["id"]) if e["type"] == "door"]
    assert doors and all(d["geometry"].get("points") for d in doors)


def test_door_made_of_two_entities_counts_once(client):
    out = upload_and_process(client, build_plan("mm", door_style="line_arc"))
    assert boq_by_sr(client, out["id"])[2]["quantity"] == 2


def test_get_boq_does_not_mutate_stored_rows(client, db):
    out = upload_and_process(client, build_plan("mm"))
    verify_all(client, out["id"])
    client.post(f"/api/drawings/{out['id']}/boq/generate")
    client.get(f"/api/drawings/{out['id']}/boq")
    row = db.query(BOQItem).filter_by(drawing_id=out["id"], sr_no=1).one()
    row.description = "MARKER-EDITED-BY-TEST"      # witness: a pure read must leave this alone
    db.commit()
    client.get(f"/api/drawings/{out['id']}/boq")
    db.expire_all()
    assert db.query(BOQItem).filter_by(drawing_id=out["id"], sr_no=1).one().description == "MARKER-EDITED-BY-TEST"


def test_unauthenticated_request_denied(client):
    client.headers.pop('Authorization', None)
    assert client.get("/api/drawings").status_code in (401, 403)


def test_cors_rejects_unknown_origin(client):
    r = client.options("/api/drawings", headers={"Origin": "http://evil.example",
                                                 "Access-Control-Request-Method": "GET"})
    assert r.headers.get("access-control-allow-origin") not in ("*", "http://evil.example")


def test_demo_reset_keeps_user_drawings(client, db):
    upload_and_process(client, build_plan("mm"), "mine.dxf")
    demo_token = client.post('/api/auth/demo').json()['access_token']
    response = client.post('/api/demo/reset', headers={'Authorization': f'Bearer {demo_token}'})
    assert response.status_code == 200, response.text
    db.expire_all()
    assert db.query(Drawing).filter_by(filename="mine.dxf").count() == 1


def test_corrupt_dxf_rejected_at_upload(client):
    assert upload(client, CORRUPT_DXF, "bad.dxf").status_code in (400, 422)
