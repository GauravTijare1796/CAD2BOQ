"""Step 4 geometry guards: independent metre expectations, no TestClient."""
import ezdxf
import pytest
from app.services.cad_engine.parser import DXFParser
from app.services.cad_engine.detector import ElementDetector
from app.services.quantity_engine.calculator import QuantityCalculator
from tests.dxf_factory import build_plan


def parse(tmp_path, content):
    path = tmp_path / 'fixture.dxf'
    path.write_bytes(content)
    return DXFParser().parse(str(path))


def test_unknown_units_are_provisional_metres(tmp_path):
    result = parse(tmp_path, build_plan('unitless'))
    assert result.unit == 'm'
    assert result.unit_confident is False
    assert result.metadata['unit_warning']
    elements = ElementDetector().detect_all(result.entities, result.unit)
    assert len([e for e in elements if e.type == 'wall']) == 5


@pytest.mark.parametrize('unit', ['mm', 'cm', 'm', 'ft'])
@pytest.mark.parametrize('room_layer', [True, False])
def test_equal_physical_plan(tmp_path, unit, room_layer):
    result = parse(tmp_path, build_plan(unit, room_layer=room_layer))
    elements = ElementDetector().detect_all(result.entities, result.unit)
    # 9 + 4 + 9 + 4 + 4 = 30 m; 5*4 + 4*4 = 36 m2.
    assert sum(e.measurements['length'] * 3 * .23 for e in elements if e.type == 'wall') == pytest.approx(20.7, abs=1e-4)
    assert sum(e.measurements['area'] for e in elements if e.type == 'room') == pytest.approx(36, abs=1e-4)
    calculator = QuantityCalculator()
    assert sum(calculator.calculate(e.type, e.measurements).quantity for e in elements if e.type == 'wall') == pytest.approx(20.7, abs=1e-4)


def test_leaf_arc_groups_and_keeps_separate_doors(tmp_path):
    result = parse(tmp_path, build_plan('m', door_style='line_arc'))
    doors = [e for e in ElementDetector().detect_all(result.entities, 'm') if e.type == 'door']
    assert len(doors) == 2
    assert all(len(e.properties['source_entity_ids']) == 2 for e in doors)


def test_transformed_insert_bounds_and_curve_text_points(tmp_path):
    doc = ezdxf.new()
    block = doc.blocks.new('RECT')
    block.add_lwpolyline([(0, 0), (2, 0), (2, 1), (0, 1)], close=True)
    ref = doc.modelspace().add_blockref('RECT', (10, 20), dxfattribs={'rotation': 90, 'xscale': 2, 'yscale': 3})
    doc.modelspace().add_circle((0, 0), 2)
    doc.modelspace().add_arc((0, 0), 2, 0, 90)
    doc.modelspace().add_text('Room', dxfattribs={'insert': (3, 4), 'height': .5})
    path = tmp_path / 'shapes.dxf'
    doc.saveas(path)
    result = DXFParser().parse(str(path))
    geo = next(e['geometry'] for e in result.entities if e['handle'] == ref.dxf.handle)
    assert sorted(map(tuple, geo['points'])) == [(7, 20), (7, 24), (10, 20), (10, 24)]
    circle, arc, text = [e['geometry'] for e in result.entities[1:]]
    assert len(circle['points']) >= 17
    assert arc['points'][0] == pytest.approx([2, 0])
    assert arc['points'][-1] == pytest.approx([0, 2])
    assert text['height'] == .5 and text['points'][0] == [3, 4]


def test_separate_symbols_one_metre_apart_and_window_group(tmp_path):
    doc = ezdxf.new()
    doc.header['$INSUNITS'] = 6
    for x in [0, 1]:
        doc.modelspace().add_line((x, 0), (x + .9, 0), dxfattribs={'layer': 'DOOR'})
        doc.modelspace().add_arc((x, 0), .9, 0, 90, dxfattribs={'layer': 'DOOR'})
    doc.modelspace().add_line((0, 3), (1.2, 3), dxfattribs={'layer': 'WINDOW'})
    doc.modelspace().add_line((1.2, 3), (1.2, 3.1), dxfattribs={'layer': 'WINDOW'})
    path = tmp_path / 'separated.dxf'
    doc.saveas(path)
    elements = ElementDetector().detect_all(DXFParser().parse(str(path)).entities, 'm')
    assert len([e for e in elements if e.type == 'door']) == 2
    assert len([e for e in elements if e.type == 'window']) == 1


def test_missing_header_and_measurement_sources(tmp_path):
    doc = ezdxf.new()
    del doc.header['$INSUNITS']
    doc.modelspace().add_line((0, 0), (9, 0), dxfattribs={'layer': 'WALL'})
    path = tmp_path / 'missing.dxf'
    doc.saveas(path)
    result = DXFParser().parse(str(path))
    assert result.unit == 'm' and not result.unit_confident
    wall = ElementDetector().detect_all(result.entities, result.unit)[0]
    assert wall.properties['measurement_sources'] == {'length': 'extracted', 'height': 'assumed (default)', 'thickness': 'assumed (default)'}


def test_dimension_value_is_in_metres(tmp_path):
    doc = ezdxf.new()
    dim = doc.modelspace().add_linear_dim(base=(0, 1), p1=(0, 0), p2=(2000, 0))
    dim.dimension.dxf.actual_measurement = 2000
    entity = DXFParser()._parse_entity(dim.dimension)
    element = ElementDetector().detect_all([entity], 'mm')[0]
    assert element.measurements['value'] == 2
    calculation = QuantityCalculator().calculate('dimension', element.measurements)
    assert calculation.quantity == 2 and calculation.unit == 'm'


def test_demo_doors_lie_on_walls(tmp_path, monkeypatch):
    from scripts import generate_sample_dxf
    from shapely.geometry import LineString
    monkeypatch.setattr(generate_sample_dxf.settings, 'SAMPLE_DXF_DIR', str(tmp_path))
    generate_sample_dxf.generate()
    result = DXFParser().parse(str(tmp_path / 'sample_floor_plan.dxf'))
    walls = [LineString(e['geometry']['points']) for e in result.entities if e['layer'] == 'WALL']
    doors = [LineString(e['geometry']['points']) for e in result.entities if e['layer'] == 'DOOR']
    assert len(doors) == 2
    assert all(any(wall.covers(door) for wall in walls) for door in doors)


@pytest.mark.parametrize('layer,kind,width', [('DOOR', 'door', 1.1), ('WINDOW', 'window', 1.5)])
def test_opening_polyline_keeps_extracted_width(tmp_path, layer, kind, width):
    """Step 4 grouping must preserve the preexisting polyline width behavior."""
    doc = ezdxf.new()
    doc.header['$INSUNITS'] = 6
    doc.modelspace().add_lwpolyline([(0, 0), (width / 2, 0), (width, 0)], dxfattribs={'layer': layer})
    path = tmp_path / 'polyline.dxf'
    doc.saveas(path)
    elements = ElementDetector().detect_all(DXFParser().parse(str(path)).entities, 'm')
    opening = next(element for element in elements if element.type == kind)
    assert opening.measurements['width'] == width
    assert opening.properties['measurement_sources']['width'] == 'extracted'
