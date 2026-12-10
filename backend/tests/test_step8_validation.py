"""Persisted mapping, advisory purity and upgrade tests on disposable files."""
import json
import ezdxf
import pytest
from sqlalchemy import create_engine, inspect, select
from sqlalchemy.orm import Session
from app.database import Base
from app.models.models import Drawing, Element, User, QuantityCalculation


def test_mapping_pipeline_persists_and_flags_never_mutate_quantities(tmp_path):
    from app.services.drawing_processing import process_drawing_data
    from app.services.validation import refresh_validation
    from app.routers.validation import save_layer_mapping, read_layer_mapping
    from app.schemas.validation import LayerMappingIn
    path = tmp_path / 'server-generated.dxf'
    doc = ezdxf.new(); doc.header['$INSUNITS']=6
    doc.layers.add('ODD')
    for a,b in [((0,0),(4,0)),((4,0),(4,4)),((4,4),(0,4)),((0,4),(0,0))]:
        doc.modelspace().add_line(a,b,dxfattribs={'layer':'ODD'})
        doc.modelspace().add_line(b,a,dxfattribs={'layer':'ODD'})
    doc.saveas(path)
    engine = create_engine('sqlite:///' + (tmp_path/'mapping.db').as_posix())
    Base.metadata.create_all(engine)
    try:
        with Session(engine) as db:
            db.add(User(id=1,username='owner',password_hash='unused'))
            db.flush()
            drawing = Drawing(id=1,owner_id=1,name='mapped',filename='drawing.dxf',filepath=str(path))
            db.add(drawing); db.commit()
            save_layer_mapping(1,LayerMappingIn(layers={'ODD':{'type':'wall'}}),db,db.get(User,1))
        with Session(engine) as db:
            drawing = db.get(Drawing,1)
            assert read_layer_mapping(1,db,db.get(User,1))['layers']['ODD']['type'] == 'wall'
            assert drawing.status == 'processed'
            assert len([e for e in drawing.elements if e.type=='wall']) == 4
            # Perimeter 16 m * 3 m * .23 m = 11.04 m3, duplicates removed.
            assert sum(e.quantity_calc.quantity for e in drawing.elements if e.type=='wall') == pytest.approx(11.04)
            for e in drawing.elements: e.verification_status='verified'
            drawing.verified_elements=len(drawing.elements); drawing.boq_stale=False
            db.commit()
            before = [(e.id,e.measurements_json,e.verification_status,e.quantity_calc.quantity if e.quantity_calc else None) for e in drawing.elements]
            refresh_validation(db,drawing)
            db.commit(); db.expire_all()
            assert before == [(e.id,e.measurements_json,e.verification_status,e.quantity_calc.quantity if e.quantity_calc else None) for e in db.get(Drawing,1).elements]
            assert db.get(Drawing,1).boq_stale is False
            save_layer_mapping(1,LayerMappingIn(layers={'ODD':{'type':'wall'}}),db,db.get(User,1))
            assert all(e.verification_status=='pending' for e in db.get(Drawing,1).elements)
            assert db.get(Drawing,1).boq_stale is True
    finally:
        engine.dispose()


def test_advisory_flags_cover_missing_dimensions_gaps_rooms_and_unmapped_layers():
    from app.services.validation import collect_flags
    wall = Element(element_id='W',type='wall',measurements_json='{"length":4,"height":3,"thickness":0.23}',geometry_json='{"points":[[0,0],[4,0]]}',verification_status='pending')
    door = Element(element_id='D',type='door',measurements_json='{}',geometry_json='{"points":[[10,10],[11,10]]}',verification_status='pending')
    room = Element(element_id='R',type='room',measurements_json='{"area":16}',geometry_json='{"points":[[0,0],[4,0],[4,4],[0,4]]}',verification_status='pending')
    drawing=Drawing(unit='m',unit_confident=True)
    drawing.elements=[wall,door,room]
    report={'unmapped_layers':['ODD'],'tiny_segments':[{'handle':'tiny','length_m':.05}], 'parallel_candidates':[], 'ambiguous_parallel_groups':[]}
    before=[(e.measurements_json,e.verification_status) for e in drawing.elements]
    codes={f['code'] for f in collect_flags(drawing,report)}
    assert {'wall_gap','room_without_door','tiny_wall','missing_dimensions','unmapped_layer'} <= codes
    assert before==[(e.measurements_json,e.verification_status) for e in drawing.elements]


def test_new_schema_upgrade_is_idempotent_and_preserves_legacy_row(tmp_path):
    from app.schema_upgrade import upgrade_sqlite_boq_stale
    engine=create_engine('sqlite:///' + (tmp_path/'legacy.db').as_posix())
    try:
        with engine.begin() as c:
            c.exec_driver_sql('CREATE TABLE drawings (id INTEGER PRIMARY KEY, name TEXT)')
            c.exec_driver_sql("INSERT INTO drawings VALUES (9,'retained')")
        upgrade_sqlite_boq_stale(engine); upgrade_sqlite_boq_stale(engine)
        columns={c['name'] for c in inspect(engine).get_columns('drawings')}
        assert {'layer_mapping_json','cleanup_report_json','validation_stale'} <= columns
        assert 'validation_flags' in inspect(engine).get_table_names()
        with engine.connect() as c:
            assert c.exec_driver_sql('SELECT id,name FROM drawings').all()==[(9,'retained')]
    finally: engine.dispose()
