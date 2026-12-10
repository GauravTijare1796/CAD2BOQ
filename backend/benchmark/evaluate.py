"""Read-only production pipeline evaluation before human correction; no DB/server."""
import argparse
import csv
import hashlib
import json
import math
import importlib.metadata
import re
from pathlib import Path
import sys

# Support the exact command: python benchmark/evaluate.py, run from backend.
if __package__ in (None, ''):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from shapely.geometry import LineString, Polygon
from app.services.cad_engine.parser import DXFParser
from app.services.cad_engine.detector import ElementDetector
from app.services.quantity_engine.calculator import QuantityCalculator

CLASSES = ('wall', 'door', 'window', 'room')
TOLERANCES = {'wall_volume_m3': 1e-4, 'room_area_m2': 1e-4, 'door_count': 0., 'window_count': 0.}
SCALES = {'mm': .001, 'cm': .01, 'm': 1., 'ft': .3048, 'in': .0254, 'mi': 1609.344, 'unitless': 1.}


def safe_path(root, relative):
    root = Path(root).resolve()
    path = (root / relative).resolve()
    if Path(relative).is_absolute() or not path.is_relative_to(root):
        raise ValueError('Manifest path must stay inside the benchmark root')
    return path


def load_manifest(root):
    with (Path(root) / 'manifest.csv').open(encoding='utf-8', newline='') as file:
        rows = list(csv.DictReader(file))
    groups, ids = {}, set()
    for row in rows:
        if row['source'] not in ('synthetic', 'real') or row['split'] not in ('train', 'val', 'test'):
            raise ValueError('Invalid source or split')
        if not row['licence'].strip() or not row['permission'].strip() or not row.get('source_reference', '').strip():
            raise ValueError('Every drawing needs source, licence and permission evidence')
        if not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_-]{0,95}', row['drawing_id']):
            raise ValueError('drawing_id must be a simple internal identifier')
        if row['drawing_id'] in ids:
            raise ValueError('Duplicate drawing_id')
        ids.add(row['drawing_id'])
        key = (row['source'], row['source_group'])
        if not key[1] or key in groups and groups[key] != row['split']:
            raise ValueError('source-group split leakage or missing source-group')
        groups[key] = row['split']
        if row['quality'] not in ('clean', 'provisional', 'messy'):
            raise ValueError('Unknown quality stratum')
    return rows


def check_case_files(root, row):
    for path_key, checksum_key in [('dxf_path', 'checksum'), ('ground_truth_path', 'annotation_checksum')]:
        path = safe_path(root, row[path_key])
        if hashlib.sha256(path.read_bytes()).hexdigest() != row[checksum_key]:
            raise ValueError(f'{path_key} checksum mismatch')
    return True


def bounds(geometry):
    if 'bbox' in geometry:
        return geometry['bbox']
    points = geometry['points']
    return [min(p[0] for p in points), min(p[1] for p in points), max(p[0] for p in points), max(p[1] for p in points)]


def compatible(prediction, reference):
    if prediction['type'] != reference['type']:
        return False
    a, b = prediction['geometry'], reference['geometry']
    if reference['type'] in ('door', 'window'):
        return max(abs(x - y) for x, y in zip(bounds(a), bounds(b))) <= .05
    if reference['type'] == 'wall':
        a, b = LineString(a['points']), LineString(b['points'])
        return b.length > 0 and a.hausdorff_distance(b) <= .05 and abs(a.length - b.length) / b.length <= .05
    a, b = Polygon(a['points']), Polygon(b['points'])
    return a.is_valid and b.is_valid and a.union(b).area > 0 and a.intersection(b).area / a.union(b).area >= .9 and a.centroid.distance(b.centroid) <= .05


def metrics(tp, fp, fn):
    return {'tp': tp, 'fp': fp, 'fn': fn, 'precision': tp / (tp + fp) if tp + fp else None,
            'recall': tp / (tp + fn) if tp + fn else None, 'f1': 2 * tp / (2 * tp + fp + fn) if 2 * tp + fp + fn else None}


def score_elements(predictions, references):
    result = {}
    for kind in CLASSES:
        actual = [p for p in predictions if p['type'] == kind]
        truth = [p for p in references if p['type'] == kind]
        edges = [[j for j, r in enumerate(truth) if compatible(p, r)] for p in actual]
        owner = {}
        def augment(i, seen):
            for j in edges[i]:
                if j in seen:
                    continue
                seen.add(j)
                if j not in owner or augment(owner[j], seen):
                    owner[j] = i
                    return True
            return False
        for i in range(len(actual)):
            augment(i, set())
        tp = len(owner)
        result[kind] = metrics(tp, len(actual) - tp, len(truth) - tp)
        result[kind]['matches'] = [{'prediction': actual[i].get('id', i), 'reference': truth[j].get('id', j)} for j, i in sorted(owner.items())]
    return result


def quantity_error(actual, expected, tolerance=1e-4):
    delta = actual - expected
    return {'actual': actual, 'expected': expected, 'signed': delta, 'absolute': abs(delta),
            'percent': abs(delta) / abs(expected) * 100 if expected else None,
            'rounded_absolute_4dp': round(abs(delta), 4), 'tolerance': tolerance, 'within_tolerance': abs(delta) <= tolerance}


def validate_truth(truth, row):
    if truth.get('coordinate_unit') != 'm' or truth.get('schema_version') != 1:
        raise ValueError('Ground truth must use schema version 1 and metre coordinates')
    if truth.get('drawing_id') != row['drawing_id']:
        raise ValueError('Ground-truth drawing ID mismatch')
    for key in TOLERANCES:
        value = truth['quantities'][key]
        if not isinstance(value, (int, float)) or not math.isfinite(value) or value < 0:
            raise ValueError('Invalid reference quantity')
        if not math.isclose(value, float(row[f'expected_{key}']), abs_tol=1e-9, rel_tol=1e-12):
            raise ValueError('Manifest and annotation reference quantities disagree')
    for kind in ('door', 'window'):
        if sum(e['type'] == kind for e in truth['elements']) != truth['quantities'][f'{kind}_count']:
            raise ValueError('Reference count and annotations disagree')
    for element in truth['elements']:
        if element['type'] not in CLASSES:
            raise ValueError('Unknown reference class')
        geometry = element['geometry']
        if element['type'] in ('door', 'window'):
            coordinates = geometry['bbox']
            if len(coordinates) != 4 or coordinates[0] > coordinates[2] or coordinates[1] > coordinates[3]:
                raise ValueError('Reference opening needs four ordered bbox edges')
        else:
            points = geometry['points']
            if len(points) < (3 if element['type'] == 'room' else 2) or any(len(point) != 2 for point in points):
                raise ValueError('Reference geometry needs 2D points')
            coordinates = [value for point in points for value in point]
        if any(not isinstance(value, (int, float)) or not math.isfinite(value) for value in coordinates):
            raise ValueError('Non-finite reference coordinate')
        if not compatible(element, element):
            raise ValueError('Invalid reference geometry')


def evaluate_case(root, row, layer_mapping=None):
    check_case_files(root, row)
    truth = json.loads(safe_path(root, row['ground_truth_path']).read_text(encoding='utf-8'))
    validate_truth(truth, row)
    parsed = DXFParser().parse(str(safe_path(root, row['dxf_path'])))
    if parsed.errors:
        raise ValueError('DXF parse failed: ' + '; '.join(parsed.errors))
    if row['units'] == 'unitless':
        if parsed.unit_confident:
            raise ValueError('Manifest says unitless but DXF has explicit units')
    elif parsed.unit != row['units']:
        raise ValueError('Manifest units disagree with parsed DXF header')
    scale = SCALES[parsed.unit]
    detector = ElementDetector()
    elements = detector.detect_all(parsed.entities, parsed.unit, layer_mapping=layer_mapping)
    calculator = QuantityCalculator()
    actual, traces, predictions = dict.fromkeys(TOLERANCES, 0.), [], []
    quantity_keys = {'wall': 'wall_volume_m3', 'room': 'room_area_m2', 'door': 'door_count', 'window': 'window_count'}
    for element in elements:
        if element.type not in CLASSES:
            continue
        points = [[p[0] * scale, p[1] * scale] for p in element.geometry.get('points', [])]
        if not points or any(not math.isfinite(value) for point in points for value in point):
            raise ValueError('Missing or non-finite predicted geometry')
        prediction = {'id': element.element_id, 'type': element.type, 'geometry': {'points': points}}
        predictions.append(prediction)
        calculation = calculator.calculate(element.type, element.measurements)
        if calculation and not math.isfinite(calculation.quantity):
            raise ValueError('Non-finite returned quantity')
        if calculation:
            actual[quantity_keys[element.type]] += calculation.quantity
        traces.append({'id': element.element_id, 'type': element.type, 'source_entity_id': element.source_entity_id,
                       'source_entity_ids': element.properties.get('source_entity_ids', [element.source_entity_id]),
                       'measurements': element.measurements, 'properties': element.properties,
                       'formula': calculation.formula if calculation else None,
                       'inputs': calculation.inputs if calculation else None,
                       'quantity': calculation.quantity if calculation else None, 'unit': calculation.unit if calculation else None})
    scores = score_elements(predictions, truth['elements'])
    errors = {key: quantity_error(actual[key], truth['quantities'][key], tolerance) for key, tolerance in TOLERANCES.items()}
    issues = [f'{kind}: FP={value["fp"]}, FN={value["fn"]}' for kind, value in scores.items() if value['fp'] or value['fn']]
    issues.extend(f'{key}: absolute error {value["absolute"]:.12g}' for key, value in errors.items() if not value['within_tolerance'])
    return {'status': 'mismatch' if issues else 'ok', 'unit': parsed.unit, 'unit_confident': parsed.unit_confident,
            'unit_warning': parsed.metadata.get('unit_warning'), 'metrics': scores, 'quantity_errors': errors,
            'issues': issues, 'predictions': predictions, 'trace': traces,
            'cleanup':detector.cleanup_report, 'explicit_layer_mapping':layer_mapping or {}}


def evaluate_corpus(root):
    rows = load_manifest(root)
    drawings = []
    for row in rows:
        result = {key: row[key] for key in ('drawing_id', 'source', 'source_group', 'split', 'quality', 'scenario')}
        try:
            result.update(evaluate_case(root, row))
        except Exception as error:
            # Keep the case; do not replace an execution failure with zero predictions.
            result.update(status='error', error=f'{type(error).__name__}: {error}')
        drawings.append(result)
    registered = {safe_path(root, row['dxf_path']) for row in rows}
    unregistered = sorted(path.relative_to(Path(root)).as_posix() for path in (Path(root) / 'real').rglob('*')
                          if path.is_file() and path.suffix.lower() == '.dxf' and path.resolve() not in registered)
    source_hashes = {cls.__module__: hashlib.sha256(Path(sys.modules[cls.__module__].__file__).read_bytes()).hexdigest()
                     for cls in (DXFParser, ElementDetector, QuantityCalculator)}
    from app.services.cad_engine import cleanup
    source_hashes[cleanup.__name__]=hashlib.sha256(Path(cleanup.__file__).read_bytes()).hexdigest()
    clean = [drawing for drawing in drawings if drawing['source'] == 'synthetic' and drawing['quality'] == 'clean']
    clean_gate = all(drawing['status'] != 'error' and all(error['within_tolerance'] for error in drawing['quantity_errors'].values()) for drawing in clean) if clean else None
    return {'unregistered_real_files': unregistered,
            'runtime': {'python': sys.version.split()[0], 'ezdxf': importlib.metadata.version('ezdxf'), 'shapely': importlib.metadata.version('shapely')},
            'pipeline_sha256': source_hashes, 'manifest_sha256': hashlib.sha256((Path(root) / 'manifest.csv').read_bytes()).hexdigest(),
            'schema_version': 1, 'stage': 'before human correction', 'real_count': sum(row['source'] == 'real' for row in rows),
            'synthetic_count': sum(row['source'] == 'synthetic' for row in rows), 'clean_gate_passed': clean_gate,
            'execution_failures': sum(drawing['status'] == 'error' for drawing in drawings),
            'mismatch_count': sum(drawing['status'] == 'mismatch' for drawing in drawings), 'drawings': drawings}


def display(value):
    return 'N/A' if value is None else f'{value:.6g}' if isinstance(value, (int, float)) else str(value)


def write_reports(root, report):
    root = Path(root)
    (root / 'results.json').write_text(json.dumps(report, indent=2, sort_keys=True, ensure_ascii=True, allow_nan=False) + '\n', encoding='utf-8')
    metric_fields = ['drawing_id', 'source', 'quality', 'class', 'tp', 'fp', 'fn', 'precision', 'recall', 'f1']
    quantity_fields = ['drawing_id', 'source', 'quality', 'metric', 'actual', 'expected', 'signed', 'absolute', 'percent', 'rounded_absolute_4dp', 'tolerance', 'within_tolerance']
    with (root / 'element_metrics.csv').open('w', encoding='utf-8', newline='') as mf, (root / 'quantity_errors.csv').open('w', encoding='utf-8', newline='') as qf:
        mw, qw = csv.DictWriter(mf, fieldnames=metric_fields, lineterminator='\n'), csv.DictWriter(qf, fieldnames=quantity_fields, lineterminator='\n')
        mw.writeheader(); qw.writeheader()
        for drawing in report['drawings']:
            if drawing['status'] == 'error':
                continue
            base = {key: drawing[key] for key in ('drawing_id', 'source', 'quality')}
            for kind, value in drawing['metrics'].items():
                mw.writerow({**base, 'class': kind, **{key: value[key] for key in ('tp', 'fp', 'fn', 'precision', 'recall', 'f1')}})
            for key, value in drawing['quantity_errors'].items():
                qw.writerow({**base, 'metric': key, **value})
    lines = ['# CAD2BOQ benchmark results', '', 'Evaluation stage: **before human correction**. No trained model; no DB or server used.', '',
             f'Synthetic N={report["synthetic_count"]}. Real N={report["real_count"]}.',
             'Real-world performance **not evaluated** (Real N=0).' if not report['real_count'] else 'Real results are reported separately below; review permissions and annotation provenance.',
             f'Clean synthetic quantity gate: **{report["clean_gate_passed"]}**.',
             f'Execution failures: {report["execution_failures"]}; drawings with metric/quantity mismatches: {report["mismatch_count"]}.', '',
             '## Protocol', '', 'Five parameter groups, eight variants each; all variants of a source group stay in one split. No model is trained on these splits.',
             'Geometry matching uses maximum-cardinality one-to-one bipartite matching, independently of production detection rules. No count-only matching.',
             'Walls: Hausdorff distance <=0.05 m and relative length error <=5%. Openings: each bbox edge differs by <=0.05 m (degenerate line boxes allowed).',
             'Rooms: polygon IoU >=0.90 and centroid separation <=0.05 m. Matches never cross classes. Matching tolerances are not quantity tolerances.',
             'Quantity tolerances: wall m3 and room m2 absolute <=0.0001; door/window counts exact. Errors are differences of returned calculator quantities, before display rounding.',
             'Raw signed/absolute errors, four-decimal display errors, percentage errors and all traces are in results.json / quantity_errors.csv. Zero-reference percentage is N/A.',
             'P/R/F1 use pooled TP/FP/FN per class, never one blended accuracy. Undefined denominators are N/A. Execution failures are counted/listed separately, not silently scored as zero.',
             'Unknown units remain provisional; matching and quantities use the parser assumption, not a human-confirmed unit. Synthetic reference height 3.0 m / thickness 0.23 m are declared assumptions.',
             'Step 8 deterministic same-layer duplicate/overlap cleanup and 10 mm endpoint snapping run before detection. No explicit layer mappings or double-line policy are supplied in this raw evaluation. Parallel lines remain separate unless a user selects the double-line policy. Remaining mismatches are retained; see step8_comparison.md for a separately labelled configured experiment.', '',
             '## Per-class results', '', '| Source/stratum | Submitted | Completed | Class | TP | FP | FN | Precision | Recall | F1 |', '| --- | ---: | ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: |']
    strata = [('synthetic', None), ('synthetic', 'clean'), ('synthetic', 'provisional'), ('synthetic', 'messy'), ('real', None)]
    for source, quality in strata:
        submitted = [d for d in report['drawings'] if d['source'] == source and (quality is None or d['quality'] == quality)]
        complete = [d for d in submitted if d['status'] != 'error']
        for kind in CLASSES:
            value = metrics(*(sum(d['metrics'][kind][key] for d in complete) for key in ('tp', 'fp', 'fn')))
            lines.append('| ' + ' | '.join(map(str, [f'{source}/{quality or "all"}', len(submitted), len(complete), kind,
                         value['tp'], value['fp'], value['fn'], display(value['precision']), display(value['recall']), display(value['f1'])])) + ' |')
    lines += ['', '## Per-drawing quantity errors', '', '| Drawing | Source/quality | Status | Wall abs m3 (%) | Room abs m2 (%) | Door abs (nos) | Window abs (nos) |', '| --- | --- | --- | ---: | ---: | ---: | ---: |']
    for drawing in report['drawings']:
        values = []
        for key in TOLERANCES:
            error = drawing.get('quantity_errors', {}).get(key)
            values.append('N/A' if error is None else display(error['absolute']) + (f' ({display(error["percent"])}%)' if 'count' not in key else ''))
        lines.append('| ' + ' | '.join([drawing['drawing_id'], drawing['source'] + '/' + drawing['quality'], drawing['status'], *values]) + ' |')
    lines += ['', '## Failures and warnings (every affected drawing retained)', '']
    for drawing in report['drawings']:
        if drawing['status'] == 'error':
            lines.append(f'- {drawing["drawing_id"]}: EXECUTION ERROR: {drawing["error"]}')
        elif drawing['issues'] or not drawing['unit_confident']:
            detail = '; '.join(drawing['issues']) or 'quantities match the synthetic reference'
            if not drawing['unit_confident']:
                detail += '; units provisional: final approval still requires confirmation'
            lines.append(f'- {drawing["drawing_id"]}: {detail}')
    if report['unregistered_real_files']:
        lines += ['', '## Unregistered real files (not evaluated; annotations/manifest required)', '']
        lines.extend('- ' + path for path in report['unregistered_real_files'])
    lines += ['', '## Artifact interpretation', '', 'See manifest.csv for source, licence/permission, group/split and SHA-256 checksums; generated/*/ground_truth.json for independently specified physical geometry/formulas.',
              'See element_metrics.csv for per-drawing/class scores, quantity_errors.csv for per-drawing quantity errors and results.json for raw values, matches and source-entity/formula traces.',
              'Synthetic results describe this parameter family only. Real-data intake and independent annotation requirements are in real/README.md. No real-world accuracy claim is supported by synthetic results.', '']
    (root / 'report.md').write_text('\n'.join(lines), encoding='utf-8')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, default=Path(__file__).resolve().parent)
    parser.add_argument('--strict-all', action='store_true', help='Exit nonzero on any mismatch, including known messy cases')
    args = parser.parse_args()
    try:
        report = evaluate_corpus(args.root)
    except (ValueError, OSError, KeyError) as error:
        args.root.mkdir(parents=True, exist_ok=True)
        (args.root / 'report.md').write_text(f'# Evaluation failed\n\nManifest/input validation failed: {error}\nNo evaluation success is claimed.\n', encoding='utf-8')
        (args.root / 'results.json').write_text(json.dumps({'fatal_error': str(error), 'drawings': []}) + '\n', encoding='utf-8')
        print(f'FATAL: {error}')
        return 2
    write_reports(args.root, report)
    print(f'Synthetic N={report["synthetic_count"]}; Real N={report["real_count"]}; clean quantity gate={report["clean_gate_passed"]}')
    print(f'Execution failures={report["execution_failures"]}; metric/quantity mismatch drawings={report["mismatch_count"]}')
    if not report['real_count']:
        print('Real-world performance not evaluated (Real N=0).')
    for source in ('synthetic', 'real'):
        rows = [d for d in report['drawings'] if d['source'] == source and d['status'] != 'error']
        for kind in CLASSES:
            result = metrics(*(sum(d['metrics'][kind][key] for d in rows) for key in ('tp', 'fp', 'fn')))
            print(f'{source} {kind}: TP={result["tp"]} FP={result["fp"]} FN={result["fn"]} P={display(result["precision"])} R={display(result["recall"])} F1={display(result["f1"])}')
        for key in TOLERANCES:
            errors = [d['quantity_errors'][key] for d in rows]
            maximum = max((e['absolute'] for e in errors), default=None)
            percent = max((e['percent'] for e in errors if e['percent'] is not None), default=None)
            print(f'{source} {key}: max absolute error={display(maximum)}; max % error={display(percent)}')
    if report['unregistered_real_files']:
        print(f'Unregistered real DXFs (not evaluated): {report["unregistered_real_files"]}')
    print(f'Reports written to {args.root.resolve()}')
    return int(report['clean_gate_passed'] is False or report['execution_failures'] > 0 or bool(report['unregistered_real_files']) or args.strict_all and report['mismatch_count'] > 0)


if __name__ == '__main__':
    raise SystemExit(main())
