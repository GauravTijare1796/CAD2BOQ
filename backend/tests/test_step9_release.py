"""Release contracts against disposable databases and stored snapshots."""
import json
import sqlite3
from pathlib import Path

import pytest
from sqlalchemy import create_engine, inspect, text
from sqlalchemy.orm import Session
from tests.test_rules_cost import store


def test_pdf_uses_selected_snapshot_quantities_totals_and_source_after_live_edits(store):
    from app.services.boq_engine.pdf_exporter import export_pdf
    from app.services.boq_engine.versions import seed_template,generate_version
    from pypdf import PdfReader
    db,drawing,owner=store
    template=seed_template(db,owner.id)
    config={'template_id':template.id,'opening_map':{'D':'W'},'rates':{'masonry':'100','plaster':'0','paint':'0','doors':'0'},'contingency_percent':'5'}
    first=generate_version(db,drawing,owner,config)
    before=first.snapshot_json
    # (12 - .9*2.1)*.23 = 2.3253; *100 = 232.53; 5%=11.63 => 244.16.
    template.source='CHANGED_SOURCE'
    template.rules[0].rate='999999'
    drawing.name='CHANGED_DRAWING'
    db.commit()
    output=export_pdf(first)
    assert output.getvalue().startswith(b'%PDF-')
    content='\n'.join(page.extract_text() for page in PdfReader(output).pages)
    for value in ['2.3253','232.53','11.63','244.16','SAMPLE RATES','2026-12-10','Traceability','W','D','opening_area']:
        assert value in content,value
    assert 'CHANGED_SOURCE' not in content and 'CHANGED_DRAWING' not in content and '999999' not in content
    assert first.snapshot_json==before


def test_pdf_escapes_markup_and_paginates_long_stored_rows(store):
    from app.services.boq_engine.pdf_exporter import export_pdf
    from app.services.boq_engine.versions import seed_template,generate_version
    from pypdf import PdfReader
    db,drawing,owner=store
    template=seed_template(db,owner.id)
    template.rules[0].description='Ã‰tage <wall> & cafÃ©'
    manual=[{'description':'Site item '+str(i)+' '+('long description '*15),'unit':'item','quantity':'1','rate':'0','category':'Site'} for i in range(50)]
    version=generate_version(db,drawing,owner,{'template_id':template.id,'opening_map':{'D':'W'},'manual_items':manual})
    reader=PdfReader(export_pdf(version))
    assert len(reader.pages)>1
    content='\n'.join(page.extract_text() for page in reader.pages)
    assert 'Ã‰tage <wall> & cafÃ©' in content and 'Site item 49' in content

