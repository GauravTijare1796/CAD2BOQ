"""Synthetic reference geometry comes from parameters, never production detection."""
import argparse
import csv
import hashlib
import io
import json
import math
from pathlib import Path
import random
import ezdxf

VERSION = 1
SEED = 1729
UNITS = {'mm': (4, 1000.), 'cm': (5, 100.), 'm': (6, 1.), 'ft': (2, 1 / .3048), 'unitless': (0, 1.)}
FIELDS = ['drawing_id', 'source', 'source_reference', 'licence', 'permission', 'source_group', 'units', 'split', 'quality', 'scenario',
          'dxf_path', 'ground_truth_path', 'checksum', 'annotation_checksum',
          'expected_wall_volume_m3', 'expected_room_area_m2', 'expected_door_count', 'expected_window_count']
VARIANTS = [
    ('clean_mm', 'mm', 'line', 0., 'standard', 'clean'),
    ('clean_cm', 'cm', 'insert', 0., 'prefixed', 'clean'),
    ('clean_m', 'm', 'line_arc', 0., 'extended', 'clean'),
    ('clean_ft_rotated', 'ft', 'insert', 90., 'prefixed', 'clean'),
    ('unitless_rotated', 'unitless', 'line', 30., 'standard', 'provisional'),
    ('unmapped_layers', 'mm', 'line', 0., 'unmapped', 'messy'),
    ('duplicate_walls', 'mm', 'line', 0., 'standard', 'messy'),
    ('double_line_walls', 'mm', 'line', 0., 'standard', 'messy'),
]


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def write_json(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, sort_keys=True, indent=2, ensure_ascii=True, allow_nan=False) + '\n', encoding='utf-8', newline='\n')


def rotate(point, angle):
    c, s = math.cos(math.radians(angle)), math.sin(math.radians(angle))
    return [round(point[0] * c - point[1] * s, 12), round(point[0] * s + point[1] * c, 12)]


def wall_segments(w, h, p):
    return [((0, 0), (w, 0)), ((w, 0), (w, h)), ((w, h), (0, h)), ((0, h), (0, 0)), ((p, 0), (p, h))]


def opening_definitions(w, h, p):
    return [('door', (1., 0.), 0., .9), ('door', (p, h / 2 - .45), 90., .9),
            ('window', (w * .25, h), 0., 1.2), ('window', (w * .7, h), 0., 1.2)]


def opening_box(hinge, angle, width, swing, rotation):
    # Analytic quarter-circle extrema plus endpoints, in physical metres.
    start = angle + rotation
    centre = rotate(hinge, rotation)
    angles = [start, start + (90 if swing else 0)]
    if swing:
        angles.extend(a for a in range(math.floor(start / 90) * 90, math.ceil((start + 90) / 90) * 90 + 1, 90) if start <= a <= start + 90)
    points = [centre] + [[centre[0] + width * math.cos(math.radians(a)), centre[1] + width * math.sin(math.radians(a))] for a in angles]
    return [min(p[0] for p in points), min(p[1] for p in points), max(p[0] for p in points), max(p[1] for p in points)]


def reference_truth(width=9., height=4., partition=5., *, rotation=0., door_style='line'):
    if not 0 < partition < width or height <= 0:
        raise ValueError('Invalid reference dimensions')
    elements = []
    for index, (a, b) in enumerate(wall_segments(width, height, partition)):
        elements.append({'id': f'wall-{index+1}', 'type': 'wall', 'geometry': {'points': [rotate(a, rotation), rotate(b, rotation)]},
                         'length_m': [width, height, width, height, height][index]})
    rooms = [([(0, 0), (partition, 0), (partition, height), (0, height)], partition * height),
             ([(partition, 0), (width, 0), (width, height), (partition, height)], (width - partition) * height)]
    for index, (points, area) in enumerate(rooms):
        elements.append({'id': f'room-{index+1}', 'type': 'room', 'area_m2': area,
                         'geometry': {'points': [rotate(p, rotation) for p in points]}})
    for index, (kind, hinge, angle, width_m) in enumerate(opening_definitions(width, height, partition)):
        elements.append({'id': f'{kind}-{index+1}', 'type': kind,
                         'geometry': {'bbox': opening_box(hinge, angle, width_m, kind == 'door' and door_style == 'line_arc', rotation)}})
    return {'schema_version': 1, 'coordinate_unit': 'm', 'annotation_method': 'Independent generator-parameter geometry and explicit formulas; no app output',
            'parameters': {'width_m': width, 'height_m': height, 'partition_x_m': partition, 'rotation_degrees': rotation,
                           'door_style': door_style, 'assumed_wall_height_m': 3., 'assumed_wall_thickness_m': .23},
            'formulas': {'wall_length_m': '2 * width_m + 3 * height_m', 'wall_volume_m3': '(2 * width_m + 3 * height_m) * 3.0 * 0.23',
                         'room_area_m2': 'partition_x_m * height_m + (width_m - partition_x_m) * height_m', 'door_count': '2', 'window_count': '2'},
            'quantities': {'wall_volume_m3': (2 * width + 3 * height) * 3 * .23,
                           'room_area_m2': width * height, 'door_count': 2, 'window_count': 2}, 'elements': elements}


def create_dxf(w, h, p, unit, style, rotation, layers_kind, scenario):
    previous = ezdxf.options.write_fixed_meta_data_for_testing
    ezdxf.options.write_fixed_meta_data_for_testing = True
    try:
        doc = ezdxf.new('R2010')
        insunits, scale = UNITS[unit]
        doc.header['$INSUNITS'] = insunits
        layers = {'standard': ['WALL', 'DOOR', 'WINDOW', 'ROOM'], 'prefixed': ['A-WALL', 'A-DOOR', 'A-WIN', 'A-ROOM'],
                  'extended': ['WALL_EXT', 'DOOR', 'WINDOW', 'ROOM'], 'unmapped': ['LAYER_1', 'LAYER_2', 'LAYER_3', 'LAYER_4']}[layers_kind]
        for name in layers:
            doc.layers.add(name)
        msp = doc.modelspace()
        def placed(point):
            return tuple(value * scale for value in rotate(point, rotation))
        for a, b in wall_segments(w, h, p):
            if scenario == 'double_line_walls':
                dx, dy = b[0] - a[0], b[1] - a[1]
                length = math.hypot(dx, dy)
                normal = (-dy / length * .115, dx / length * .115)
                paths = [((a[0] + sign * normal[0], a[1] + sign * normal[1]),
                          (b[0] + sign * normal[0], b[1] + sign * normal[1])) for sign in [-1, 1]]
            else:
                paths = [(a, b)] * (2 if scenario == 'duplicate_walls' else 1)
            for start, end in paths:
                msp.add_line(placed(start), placed(end), dxfattribs={'layer': layers[0]})
        if style == 'insert':
            block = doc.blocks.new('DOOR_SYMBOL')
            block.add_line((0, 0), (.9 * scale, 0))
        for kind, hinge, angle, width in opening_definitions(w, h, p):
            layer = layers[1 if kind == 'door' else 2]
            if kind == 'door' and style == 'insert':
                msp.add_blockref('DOOR_SYMBOL', placed(hinge), dxfattribs={'layer': layer, 'rotation': angle + rotation})
            else:
                end = (hinge[0] + width * math.cos(math.radians(angle)), hinge[1] + width * math.sin(math.radians(angle)))
                msp.add_line(placed(hinge), placed(end), dxfattribs={'layer': layer})
                if kind == 'door' and style == 'line_arc':
                    msp.add_arc(placed(hinge), width * scale, angle + rotation, angle + rotation + 90, dxfattribs={'layer': layer})
        for points in [[(0, 0), (p, 0), (p, h), (0, h)], [(p, 0), (w, 0), (w, h), (p, h)]]:
            msp.add_lwpolyline([placed(point) for point in points], close=True, dxfattribs={'layer': layers[3]})
        buffer = io.StringIO()
        doc.write(buffer)
        return buffer.getvalue().encode('utf-8')
    finally:
        ezdxf.options.write_fixed_meta_data_for_testing = previous


def generate(output=None, seed=SEED):
    output = Path(output) if output is not None else Path(__file__).resolve().parent
    output.mkdir(parents=True, exist_ok=True)
    manifest_path = output / 'manifest.csv'
    real = []
    if manifest_path.exists():
        with manifest_path.open(encoding='utf-8', newline='') as file:
            real = [row for row in csv.DictReader(file) if row['source'] == 'real']
    rng = random.Random(seed)
    groups = [f'plan-{i+1:02d}' for i in range(5)]
    shuffled = groups.copy(); rng.shuffle(shuffled)
    splits = {group: ('train' if i < 3 else 'val' if i == 3 else 'test') for i, group in enumerate(shuffled)}
    rows = []
    for index, group in enumerate(groups):
        w, h = float(9 + index), float(rng.choice([4, 5, 6]))
        p = float(rng.randint(3, int(w) - 3))
        for scenario, unit, style, rotation, layers, quality in VARIANTS:
            did = f'syn-{group}-{scenario}'
            folder = output / 'generated' / did
            folder.mkdir(parents=True, exist_ok=True)
            path = folder / 'plan.dxf'
            path.write_bytes(create_dxf(w, h, p, unit, style, rotation, layers, scenario))
            truth = reference_truth(w, h, p, rotation=rotation, door_style=style)
            truth.update({'drawing_id': did, 'source_group': group, 'scenario': scenario, 'quality': quality, 'declared_unit': unit})
            truth_path = folder / 'ground_truth.json'
            write_json(truth_path, truth)
            row = dict(drawing_id=did, source='synthetic', source_reference=f'generator-v{VERSION} seed={seed} group={group}', licence='Project-generated synthetic; no third-party CAD',
                       permission='Created locally for project evaluation; redistribution follows project policy',
                       source_group=group, units=unit, split=splits[group], quality=quality, scenario=scenario,
                       dxf_path=path.relative_to(output).as_posix(), ground_truth_path=truth_path.relative_to(output).as_posix(),
                       checksum=digest(path), annotation_checksum=digest(truth_path))
            row.update({f'expected_{key}': value for key, value in truth['quantities'].items()})
            rows.append(row)
    with manifest_path.open('w', encoding='utf-8', newline='') as file:
        writer = csv.DictWriter(file, fieldnames=FIELDS, lineterminator='\n')
        writer.writeheader(); writer.writerows(rows + real)
    write_json(output / 'corpus.json', {'generator_version': VERSION, 'seed': seed, 'synthetic_count': len(rows),
               'source_group_splits': splits, 'ezdxf_version': ezdxf.__version__, 'real_rows_preserved': len(real)})
    return rows


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path)
    parser.add_argument('--seed', type=int, default=SEED)
    args = parser.parse_args()
    rows = generate(args.output, args.seed)
    print(f'Generated {len(rows)} synthetic DXFs with seed {args.seed}; 5 source groups, 8 variants each.')
