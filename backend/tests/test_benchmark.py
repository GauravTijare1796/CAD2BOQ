"""Independent Step 6 expectations; no TestClient, servers or production DB."""
import csv
import importlib
import json
from pathlib import Path
import pytest


def modules():
    return importlib.import_module('benchmark.generate_benchmark'), importlib.import_module('benchmark.evaluate')


def opening(x):
    return {'type': 'door', 'geometry': {'bbox': [x, 0, x + .9, 0]}}


def test_reference_plan_has_hand_calculated_truth():
    generator, _ = modules()
    truth = generator.reference_truth(9, 4, 5)
    assert truth['quantities'] == pytest.approx({'wall_volume_m3': 20.7, 'room_area_m2': 36, 'door_count': 2, 'window_count': 2})
    assert [element['geometry']['points'] for element in truth['elements'] if element['type'] == 'wall'][0] == [[0, 0], [9, 0]]
    assert len([element for element in truth['elements'] if element['type'] == 'wall']) == 5
    assert sorted(element['area_m2'] for element in truth['elements'] if element['type'] == 'room') == [16, 20]
    rotated = generator.reference_truth(9, 4, 5, rotation=90)
    assert rotated['elements'][0]['geometry']['points'] == [[0, 0], [0, 9]]


def test_generation_is_byte_reproducible_and_group_split_safe(tmp_path):
    generator, evaluator = modules()
    first, second = tmp_path / 'first', tmp_path / 'second'
    generator.generate(first, seed=1729)
    generator.generate(second, seed=1729)
    files = [path.relative_to(first) for path in first.rglob('*') if path.is_file()]
    assert all((first / path).read_bytes() == (second / path).read_bytes() for path in files)
    rows = evaluator.load_manifest(first)
    assert len(rows) == 40
    assert {'mm', 'cm', 'm', 'ft', 'unitless'} <= {row['units'] for row in rows}
    assert {'clean', 'provisional', 'messy'} == {row['quality'] for row in rows}
    assert {'duplicate_walls', 'double_line_walls', 'unmapped_layers'} <= {row['scenario'] for row in rows}
    for group in {row['source_group'] for row in rows}:
        variants = [row for row in rows if row['source_group'] == group]
        assert len(variants) == 8 and len({row['split'] for row in variants}) == 1
    assert all(evaluator.check_case_files(first, row) for row in rows)


def test_matching_is_one_to_one_and_uses_augmenting_paths():
    _, evaluator = modules()
    scores = evaluator.score_elements([opening(.02), opening(-.02)], [opening(0), opening(.06)])['door']
    assert (scores['tp'], scores['fp'], scores['fn']) == (2, 0, 0)
    scores = evaluator.score_elements([opening(0)] * 3, [opening(0)])['door']
    assert (scores['tp'], scores['fp'], scores['fn']) == (1, 2, 0)
    assert scores['precision'] == pytest.approx(1 / 3)
    assert scores['recall'] == 1 and scores['f1'] == .5
    scores = evaluator.score_elements([opening(10)], [opening(0)])['door']
    assert (scores['tp'], scores['fp'], scores['fn']) == (0, 1, 1)


def test_geometry_thresholds_are_physical_and_type_specific():
    _, evaluator = modules()
    wall = {'type': 'wall', 'geometry': {'points': [[0, 0], [9, 0]]}}
    offset = {'type': 'wall', 'geometry': {'points': [[0, .1], [9, .1]]}}
    scores = evaluator.score_elements([offset], [wall])['wall']
    assert (scores['tp'], scores['fp'], scores['fn']) == (0, 1, 1)
    reverse = {'type': 'wall', 'geometry': {'points': [[9, 0], [0, 0]]}}
    assert evaluator.score_elements([reverse], [wall])['wall']['tp'] == 1
    room = {'type': 'room', 'geometry': {'points': [[0, 0], [5, 0], [5, 4], [0, 4]]}}
    assert evaluator.score_elements([room], [room])['room']['tp'] == 1


def test_zero_reference_metrics_are_explicit_not_divide_by_zero():
    _, evaluator = modules()
    error = evaluator.quantity_error(2, 0)
    assert error['absolute'] == 2 and error['percent'] is None
    assert evaluator.quantity_error(0, 0)['percent'] is None
    scores = evaluator.score_elements([], [])['wall']
    assert scores['precision'] is None and scores['recall'] is None and scores['f1'] is None


def test_clean_gate_and_messy_failures_are_both_reported(tmp_path):
    generator, evaluator = modules()
    generator.generate(tmp_path, seed=1729)
    report = evaluator.evaluate_corpus(tmp_path)
    assert report['clean_gate_passed'] is True
    assert report['real_count'] == 0
    provisional = [drawing for drawing in report['drawings'] if drawing['quality'] == 'provisional']
    assert len(provisional) == 5 and all(not drawing['unit_confident'] for drawing in provisional)
    assert len(report['drawings']) == 40
    assert all(all(error['within_tolerance'] for error in drawing['quantity_errors'].values()) for drawing in report['drawings'] if drawing['quality'] == 'clean')
    duplicates = [drawing for drawing in report['drawings'] if drawing['scenario'] == 'duplicate_walls']
    assert len(duplicates) == 5
    # Step 8 removes exact same-layer duplicates. Five physical walls remain;
    # expected quantities still come from the independent generator annotations.
    assert all(drawing['metrics']['wall']['fp'] == 0 and drawing['metrics']['wall']['fn'] == 0 for drawing in duplicates)
    assert all(drawing['quantity_errors']['wall_volume_m3']['within_tolerance'] for drawing in duplicates)
    assert any(drawing['status']=='mismatch' for drawing in report['drawings'] if drawing['scenario']=='unmapped_layers')
    evaluator.write_reports(tmp_path, report)
    text = (tmp_path / 'report.md').read_text(encoding='utf-8')
    assert 'Real N=0' in text and 'not evaluated' in text
    assert all(drawing['drawing_id'] in text for drawing in report['drawings'])


def test_corruption_is_retained_per_drawing_and_does_not_abort_rest(tmp_path):
    generator, evaluator = modules()
    generator.generate(tmp_path, seed=1729)
    rows = evaluator.load_manifest(tmp_path)
    (tmp_path / rows[0]['dxf_path']).write_bytes(b'not a DXF')
    result = evaluator.evaluate_corpus(tmp_path)
    assert len(result['drawings']) == 40
    failed = next(drawing for drawing in result['drawings'] if drawing['drawing_id'] == rows[0]['drawing_id'])
    assert failed['status'] == 'error' and 'checksum' in failed['error'].lower()
    assert result['clean_gate_passed'] is False


def test_parser_failure_is_kept_even_when_checksum_is_valid(tmp_path):
    generator, evaluator = modules()
    generator.generate(tmp_path, seed=1729)
    rows = evaluator.load_manifest(tmp_path)
    path = tmp_path / rows[0]['dxf_path']
    path.write_bytes(b'not a DXF')
    rows[0]['checksum'] = generator.digest(path)
    with (tmp_path / 'manifest.csv').open('w', newline='', encoding='utf-8') as file:
        writer = csv.DictWriter(file, fieldnames=list(rows[0])); writer.writeheader(); writer.writerows(rows)
    result = evaluator.evaluate_corpus(tmp_path)
    assert len(result['drawings']) == 40
    assert result['drawings'][0]['status'] == 'error'
    assert 'parse failed' in result['drawings'][0]['error'].lower()
    assert result['execution_failures'] == 1


def test_unregistered_real_files_are_not_silently_ignored(tmp_path):
    generator, evaluator = modules()
    generator.generate(tmp_path, seed=1729)
    real = tmp_path / 'real'
    real.mkdir()
    (real / 'unannotated.DXF').write_bytes(b'Unannotated test input, not real-performance evidence')
    result = evaluator.evaluate_corpus(tmp_path)
    assert result['real_count'] == 0
    assert result['unregistered_real_files'] == ['real/unannotated.DXF']
    evaluator.write_reports(tmp_path, result)
    assert 'unannotated.DXF' in (tmp_path / 'report.md').read_text(encoding='utf-8')


def test_manifest_rejects_source_group_leakage_and_path_escape(tmp_path):
    generator, evaluator = modules()
    generator.generate(tmp_path, seed=1729)
    rows = evaluator.load_manifest(tmp_path)
    headers = list(rows[0])
    rows[1]['split'] = 'test' if rows[0]['split'] != 'test' else 'train'
    with (tmp_path / 'manifest.csv').open('w', newline='', encoding='utf-8') as file:
        writer = csv.DictWriter(file, fieldnames=headers); writer.writeheader(); writer.writerows(rows)
    with pytest.raises(ValueError, match='source.group'):
        evaluator.load_manifest(tmp_path)
    rows[1]['split'] = rows[0]['split']
    rows[0]['dxf_path'] = '../outside.dxf'
    with pytest.raises(ValueError, match='path'):
        evaluator.check_case_files(tmp_path, rows[0])
