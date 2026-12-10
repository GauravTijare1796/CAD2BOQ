"""Stored PDF/Excel parity and export gates, using real disposable SQLite rows."""
import io
import json

import pytest
from fastapi import HTTPException
from openpyxl import load_workbook
from pypdf import PdfReader
from sqlalchemy import select

from tests.test_rules_cost import store
from app.models.models import BOQVersion, User
from app.routers import costing, boq
from app.services.boq_engine.versions import seed_template, generate_version, export_version
from app.services.boq_engine.pdf_exporter import export_pdf


def make_version(store, rate='100'):
    db, drawing, owner = store
    template = seed_template(db, owner.id)
    return generate_version(db, drawing, owner, {
        'template_id': template.id, 'opening_map': {'D': 'W'},
        'rates': {'masonry': rate, 'plaster': '0', 'paint': '0', 'doors': '0'},
        'contingency_percent': '5'})


def test_selected_pdf_and_excel_equal_stored_rows_after_new_version(store):
    db, drawing, owner = store
    first = make_version(store)
    snapshot = first.snapshot_json
    second = make_version(store, '200')
    drawing.name = 'LIVE NAME MUST NOT LEAK'
    db.commit()
    pdf = costing.version_pdf(drawing.id, first.id, db, owner)
    excel = costing.version_excel(drawing.id, first.id, db, owner)
    assert pdf.media_type == 'application/pdf'
    assert f'version_{first.id}.pdf' in pdf.headers['content-disposition']
    text = '\n'.join(page.extract_text() for page in PdfReader(export_pdf(first)).pages)
    sheet = load_workbook(export_version(first), data_only=True).active
    # 4*3-.9*2.1=10.11 m2; *.23=2.3253 m3; *100=232.53;
    # contingency 5%=11.63 (rounded); grand total=244.16.
    assert [sheet.cell(5, c).value for c in (4, 5, 6)] == ['2.3253', '100', '232.53']
    values = {sheet.cell(r, 2).value: sheet.cell(r, 6).value for r in range(1, sheet.max_row + 1)}
    for key, expected in [('Category: Masonry', '232.53'), ('subtotal', '232.53'),
                          ('contingency', '11.63'), ('grand_total', '244.16')]:
        assert values[key] == expected
        assert expected in text
    for row in json.loads(snapshot)['items']:
        for key in ('quantity', 'rate', 'amount'):
            assert row[key] in text
    for value in ['Independent 4m wall', 'SAMPLE RATES', f'Stored version {first.id}',
                  str(first.created_at.date()), '2026-12-10', 'Traceability']:
        assert value in text
    assert 'LIVE NAME MUST NOT LEAK' not in text
    assert '488.31' not in text  # second version: 465.06 + 23.25
    assert first.snapshot_json == snapshot
    assert drawing.current_boq_version_id == second.id
    assert len(db.scalars(select(BOQVersion)).all()) == 2


@pytest.mark.parametrize('state', ['pending', 'stale'])
@pytest.mark.parametrize('kind', ['pdf', 'excel'])
def test_selected_export_has_same_gate_as_current_excel(store, state, kind):
    db, drawing, owner = store
    version = make_version(store)
    if state == 'pending':
        drawing.elements[0].verification_status = 'pending'
    else:
        drawing.boq_stale = True
    db.commit()
    expected = boq.export_excel(drawing.id, db, owner)
    response = getattr(costing, 'version_' + kind)(drawing.id, version.id, db, owner)
    assert response.status_code == expected.status_code == 409
    assert json.loads(response.body) == json.loads(expected.body)
    assert len(db.scalars(select(BOQVersion)).all()) == 1


@pytest.mark.parametrize('kind', ['pdf', 'excel'])
def test_selected_export_enforces_owner_and_version_membership(store, kind):
    db, drawing, owner = store
    version = make_version(store)
    other = User(username='other', password_hash='unused')
    db.add(other); db.commit()
    handler = getattr(costing, 'version_' + kind)
    for version_id, user in [(version.id, other), (version.id + 100, owner)]:
        with pytest.raises(HTTPException) as error:
            handler(drawing.id, version_id, db, user)
        assert error.value.status_code == 404
