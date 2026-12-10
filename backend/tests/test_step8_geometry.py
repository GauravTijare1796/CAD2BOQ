"""Independent physical expectations for Step 8; no server/TestClient."""
import copy
import pytest
from app.services.cad_engine.detector import ElementDetector


def line(handle, a, b, layer='WALL'):
    return {'handle':handle,'type':'LINE','layer':layer,'geometry':{'type':'line','points':[a,b]}}


def walls(elements):
    return [e for e in elements if e.type == 'wall']


def test_duplicate_and_reversed_walls_do_not_double_quantities_and_keep_sources():
    entities = [line('A',[0,0],[4,0]),line('B',[4,0],[0,0])]
    before = copy.deepcopy(entities)
    result = walls(ElementDetector().detect_all(entities,'m'))
    assert len(result) == 1
    assert result[0].measurements['length'] == 4
    assert result[0].measurements['length'] * 3 * .23 == pytest.approx(2.76)
    assert set(result[0].properties['source_entity_ids']) == {'A','B'}
    assert entities == before


def test_collinear_overlap_union_has_hand_calculated_four_metre_length():
    result = walls(ElementDetector().detect_all([line('A',[0,0],[3,0]),line('B',[1,0],[4,0])],'m'))
    assert sum(e.measurements['length'] for e in result) == 4
    assert len(result) == 1


@pytest.mark.parametrize('unit,factor',[('m',1),('mm',1000),('cm',100),('ft',1/.3048)])
def test_near_endpoints_snap_in_physical_units_and_close_a_room(unit,factor):
    def p(x,y): return [x*factor,y*factor]
    entities = [line('A',p(0,0),p(4,0)),line('B',p(4.004,0),p(4,4)),
                line('C',p(4,4),p(0,4)),line('D',p(0,4),p(0,0))]
    result = ElementDetector().detect_all(entities,unit)
    assert sum(e.measurements['length'] for e in walls(result)) == pytest.approx(16,abs=1e-4)
    assert sum(e.measurements['area'] for e in result if e.type == 'room') == pytest.approx(16,abs=1e-4)


def test_far_endpoints_and_distinct_parallel_walls_are_preserved_by_default():
    result = walls(ElementDetector().detect_all([line('A',[0,0],[4,0]),line('B',[0,.23],[4,.23])],'m'))
    assert len(result) == 2 and sum(e.measurements['length'] for e in result) == 8


def test_explicit_double_line_policy_extracts_thickness_and_centerline():
    entities = [line('A',[0,-.115],[4,-.115],'CUSTOM'),line('B',[0,.115],[4,.115],'CUSTOM')]
    result = walls(ElementDetector().detect_all(entities,'m',layer_mapping={'CUSTOM':{'type':'wall','wall_mode':'double_line'}}))
    assert len(result) == 1
    assert result[0].measurements == pytest.approx({'length':4,'height':3,'thickness':.23})
    assert result[0].geometry['points'] == [[0,0],[4,0]]
    assert result[0].properties['measurement_sources']['thickness'] == 'extracted'


def test_ambiguous_parallel_faces_are_not_guessed():
    detector = ElementDetector()
    result = detector.detect_all([line(str(i),[0,y],[4,y]) for i,y in enumerate([0,.23,.46])],
                                 'm',layer_mapping={'WALL':{'type':'wall','wall_mode':'double_line'}})
    assert len(walls(result)) == 3
    assert detector.cleanup_report['ambiguous_parallel_groups']


def test_text_label_associates_to_room_without_changing_area():
    square = [line('A',[0,0],[4,0]),line('B',[4,0],[4,4]),line('C',[4,4],[0,4]),line('D',[0,4],[0,0])]
    label = {'handle':'T','type':'TEXT','layer':'TEXT','geometry':{'type':'text','x':1,'y':1,'text':'Office','points':[[1,1]]}}
    room = next(e for e in ElementDetector().detect_all(square+[label],'m') if e.type == 'room')
    assert room.measurements['area'] == 16
    assert room.properties['room_label'] == 'Office'
    assert room.properties['label_source_entity_ids'] == ['T']


def test_explicit_ignore_suppresses_dimension_and_unmapped_geometry():
    entities = [line('A',[0,0],[4,0],'UNKNOWN')]
    detector = ElementDetector()
    assert detector.detect_all(entities,'m',layer_mapping={'UNKNOWN':{'type':'ignore'}}) == []
    assert detector.cleanup_report['unmapped_layers'] == []


def test_snapping_closed_polyline_moves_both_copies_of_the_closure_vertex():
    polygon={'handle':'P','type':'LWPOLYLINE','layer':'WALL',
        'geometry':{'type':'polyline','is_closed':True,'points':[[0,0],[4,0],[4,4],[0,4],[0,0]]}}
    result=ElementDetector().detect_all([polygon,line('A',[-1,0],[-.004,0])],'m')
    wall=next(e for e in walls(result) if e.source_entity_id=='P')
    assert wall.source_entity_type=='LWPOLYLINE'
    assert wall.geometry['points'][0]==wall.geometry['points'][-1]
    # Bottom width 4.004, top width 4, height 4: trapezoid area = 16.008.
    assert sum(e.measurements['area'] for e in result if e.type=='room')==pytest.approx(16.008)
