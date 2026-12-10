"""Step 3 contracts. Quantities below are calculated by hand, not by the app."""
import io
import json

import pytest
from openpyxl import load_workbook
from sqlalchemy import create_engine, text

from app.models.models import AuditLog, BOQItem, Element
from tests.conftest import elements, upload_and_process, verify_all
from tests.dxf_factory import build_plan


def processed(client):
    return upload_and_process(client, build_plan("mm"))["id"]


def generate(client, did):
    result = client.post(f"/api/drawings/{did}/boq/generate")
    assert result.status_code == 200, result.text
    return result.json()


@pytest.mark.parametrize("route,method", [("boq", "get"), ("export/excel", "get"), ("boq/generate", "post")])
def test_pending_gate_lists_ids_and_never_creates_boq(client, db, route, method):
    did = processed(client)
    expected_ids = [e["element_id"] for e in elements(client, did)]
    r = getattr(client, method)(f"/api/drawings/{did}/{route}")
    assert r.status_code == 409
    assert r.json()["pending_element_ids"] == expected_ids
    assert "review" in r.json()["detail"].lower()
    assert db.query(BOQItem).filter_by(drawing_id=did).count() == 0


def test_only_explicit_generation_writes_and_get_preserves_marker(client, db):
    did = processed(client)
    verify_all(client, did)
    before = client.get(f"/api/drawings/{did}/boq").json()
    assert before["items"] == [] and before["boq_stale"] is True
    assert db.query(BOQItem).count() == 0
    generated = generate(client, did)
    assert generated["boq_stale"] is False
    assert next(i for i in generated["items"] if i["sr_no"] == 1)["quantity"] == pytest.approx(20.7)
    row = db.query(BOQItem).filter_by(drawing_id=did, sr_no=1).one()
    row.description = "read-only witness"
    db.commit()
    r = client.get(f"/api/drawings/{did}/boq")
    assert next(i for i in r.json()["items"] if i["sr_no"] == 1)["description"] == "read-only witness"
    db.expire_all()
    assert db.get(BOQItem, row.id).description == "read-only witness"


def test_reject_excludes_wall_from_generation_and_excel(client):
    did = processed(client)
    verify_all(client, did)
    wall = next(e for e in elements(client, did) if e["type"] == "wall" and e["measurements"]["length"] == 9)
    r = client.post(f"/api/elements/{wall['id']}/reject", json={"reason": "duplicate", "rejected_by": "reviewer"})
    assert r.status_code == 200
    out = generate(client, did)
    assert out["all_verified"] is True  # Rejected is a terminal review state.
    # Remaining length: 30 - 9 = 21 m; 21 * 3 * .23 = 14.49 m3.
    item = next(i for i in out["items"] if i["sr_no"] == 1)
    assert item["quantity"] == pytest.approx(14.49)
    assert wall["element_id"] not in item["source_element_ids"]
    r = client.get(f"/api/drawings/{did}/export/excel")
    assert r.status_code == 200
    wb = load_workbook(io.BytesIO(r.content))
    assert wb["Bill of Quantities"]["D5"].value == pytest.approx(14.49)
    trace_ids = [row[0] for row in wb["Traceability"].iter_rows(min_row=5, values_only=True)]
    assert wall["element_id"] not in trace_ids


def test_edit_persists_recalculates_and_records_before_after_actor(client, db):
    did = processed(client)
    verify_all(client, did)
    generate(client, did)
    wall = next(e for e in elements(client, did) if e["type"] == "wall" and e["measurements"]["length"] == 9)
    r = client.patch(f"/api/elements/{wall['id']}", json={"measurements": {"height": 3.5}, "performed_by": "Gaurav"})
    assert r.status_code == 200
    assert r.json()["verification_status"] == "modified"
    db.expire_all()
    stored = db.get(Element, wall["id"])
    # 9 * 3.5 * .23 = 7.245 m3, up from 6.21 m3.
    assert stored.quantity_calc.quantity == pytest.approx(7.245)
    log = db.query(AuditLog).filter_by(element_id=wall["id"], action="edit").one()
    detail = json.loads(log.details_json)
    assert log.user == "test-user"  # Authenticated identity replaces caller-supplied actor.
    assert detail["before"]["measurements"]["height"] == 3.0
    assert detail["after"]["measurements"]["height"] == 3.5
    assert detail["before"]["quantity"]["quantity"] == pytest.approx(6.21)
    assert detail["after"]["quantity"]["quantity"] == pytest.approx(7.245)
    stale = client.get(f"/api/drawings/{did}/boq").json()
    assert stale["boq_stale"] is True
    assert next(i for i in stale["items"] if i["sr_no"] == 1)["quantity"] == pytest.approx(20.7)
    r = client.get(f"/api/drawings/{did}/export/excel")
    assert r.status_code == 409 and "regenerate boq" in r.json()["detail"].lower()
    refreshed = generate(client, did)
    assert next(i for i in refreshed["items"] if i["sr_no"] == 1)["quantity"] == pytest.approx(21.735)
    assert client.get(f"/api/drawings/{did}/export/excel").status_code == 200


@pytest.mark.parametrize("action,body", [("verify", {"verified_by": "reviewer"}), ("reject", {"reason": "duplicate"})])
def test_review_transition_marks_boq_stale(client, action, body):
    did = processed(client)
    verify_all(client, did)
    if action == "verify":
        el = elements(client, did)[0]
        client.post(f"/api/elements/{el['id']}/reject", json={"reason": "recheck"})
    generate(client, did)
    el = elements(client, did)[0]
    assert client.post(f"/api/elements/{el['id']}/{action}", json=body).status_code == 200
    assert client.get(f"/api/drawings/{did}/boq").json()["boq_stale"] is True
    assert client.get(f"/api/drawings/{did}/export/excel").status_code == 409


def test_type_only_edit_replaces_calculation_and_audits(client, db):
    did = processed(client)
    wall = next(e for e in elements(client, did) if e["type"] == "wall")
    r = client.patch(f"/api/elements/{wall['id']}", json={"type": "door", "performed_by": "reviewer"})
    assert r.status_code == 200 and r.json()["verification_status"] == "modified"
    db.expire_all()
    calc = db.get(Element, wall["id"]).quantity_calc
    assert calc.unit == "nos" and calc.quantity == 1


def test_reprocessing_invalidates_generated_boq(client):
    did = processed(client)
    verify_all(client, did)
    generate(client, did)
    assert client.post(f"/api/drawings/{did}/process").status_code == 200
    assert client.get(f"/api/drawings/{did}").json()["boq_stale"] is True
    assert client.get(f"/api/drawings/{did}/export/excel").status_code == 409


def test_upgrade_legacy_sqlite_is_idempotent_and_preserves_rows(tmp_path):
    from app.schema_upgrade import upgrade_sqlite_boq_stale
    engine = create_engine(f"sqlite:///{(tmp_path / 'legacy.db').as_posix()}")
    with engine.begin() as conn:
        conn.execute(text("CREATE TABLE drawings (id INTEGER PRIMARY KEY, name TEXT)"))
        conn.execute(text("INSERT INTO drawings VALUES (1, 'preserve me')"))
    upgrade_sqlite_boq_stale(engine)
    upgrade_sqlite_boq_stale(engine)
    with engine.connect() as conn:
        assert conn.execute(text("SELECT name, boq_stale FROM drawings")).one() == ("preserve me", 1)
    engine.dispose()
