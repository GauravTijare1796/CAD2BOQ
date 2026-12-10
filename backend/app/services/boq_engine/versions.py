"""Decimal costing and append-only generation snapshots. No geometry in routers."""
import io
import json
from datetime import date
from decimal import Decimal, ROUND_HALF_UP, localcontext
from openpyxl import Workbook
from app.models.models import BOQTemplate, BOQRule, BOQVersion, BOQItem, AuditLog
from app.services.boq_engine.formulas import number, validate_formula, evaluate_formula
from app.services.quantity_engine.openings import wall_inputs

SAMPLE_LABEL = 'SAMPLE RATES - replace with your local DSR/CPWD schedule'
DEFAULTS = [
    ('masonry', 'wall', 'Brick masonry, net openings', '(length * height - opening_area) * thickness', 'm3', 'Masonry', '6000'),
    ('doors', 'door', 'Doors (assumed specification; review)', 'count', 'nos', 'Openings', '5000'),
    ('windows', 'window', 'Windows (assumed specification; review)', 'count', 'nos', 'Openings', '3500'),
    ('flooring', 'room', 'Flooring', 'area', 'm2', 'Finishes', '900'),
    ('plaster', 'wall', 'Plaster, both net wall faces', '2 * (length * height - opening_area)', 'm2', 'Finishes', '200'),
    ('paint', 'wall', 'Paint, both net wall faces', '2 * (length * height - opening_area)', 'm2', 'Finishes', '120'),
]
RULE_NAMES = {'wall': {'length', 'height', 'thickness', 'opening_area'}, 'room': {'area'},
              'door': {'count', 'width', 'height'}, 'window': {'count', 'width', 'height'}}


def validate_rule(rule):
    if rule['element_type'] not in RULE_NAMES:
        raise ValueError('Unknown element type')
    validate_formula(rule['formula'], rule['unit'], RULE_NAMES[rule['element_type']])
    # Constant-zero divisors are checked in the AST. Actual variable divisors are
    # checked at evaluation; dummy measurements would reject some valid formulas.
    number(rule['rate'])


def seed_template(db, owner_id):
    existing = db.query(BOQTemplate).filter_by(owner_id=owner_id, name='Indian sample net quantities').first()
    if existing:
        return existing
    template = BOQTemplate(owner_id=owner_id, name='Indian sample net quantities',
                           source='Project illustrative INR rates; not a CPWD/DSR schedule', source_date='2026-12-10')
    template.rules = [BOQRule(**dict(zip(('key', 'element_type', 'description', 'formula', 'unit', 'category', 'rate'), row))) for row in DEFAULTS]
    db.add(template); db.flush()
    return template


def cost_summary(rows, contingency_percent):
    # Up to 140 configured lines can each contain a 1e12 quantity and rate.
    # Their sum plus two decimal places exceeds the default 28-digit context.
    with localcontext() as context:
        context.prec = 50
        return _cost_summary(rows, contingency_percent)


def _cost_summary(rows, contingency_percent):
    categories = {}
    for row in rows:
        qty, rate = number(row['quantity']), number(row['rate'])
        amount = (qty*rate).quantize(Decimal('.01'), rounding=ROUND_HALF_UP)
        row['amount'] = str(amount)
        categories[row['category']] = categories.get(row['category'], Decimal(0)) + amount
    subtotal = sum(categories.values(), Decimal(0)).quantize(Decimal('.01'))
    percentage = number(contingency_percent, maximum='100')
    contingency = (subtotal*percentage/100).quantize(Decimal('.01'), rounding=ROUND_HALF_UP)
    return {'categories': {k: str(v) for k, v in categories.items()}, 'subtotal': str(subtotal),
            'contingency_percent': str(percentage), 'contingency': str(contingency), 'grand_total': str(subtotal+contingency)}


def trace(element, expression, inputs, quantity):
    return {'element_id': element.element_id, 'source_entity_id': element.source_entity_id,
            'source_entity_type': element.source_entity_type, 'layer': element.layer,
            'verification_status': element.verification_status, 'detection_method':element.detection_method, 'measurements': element.measurements,
            'properties': element.properties, 'geometry': element.geometry,
            'formula': expression, 'inputs': inputs, 'quantity': str(quantity)}


def save_snapshot(db, drawing, actor, rows, summary, template, config, *, legacy=False):
    version = BOQVersion(drawing_id=drawing.id, created_by=actor,
        snapshot_json=json.dumps({'schema_version': 1, 'mode':'legacy_gross' if legacy else 'configured', 'drawing_id': drawing.id, 'drawing_name': drawing.name,
            'filename': drawing.filename, 'unit': drawing.unit, 'unit_source': drawing.unit_source,
            'rate_label': ('UNCOSTED LEGACY - gross quantities; no opening deduction' if legacy else SAMPLE_LABEL), 'template': template, 'config': config, 'items': rows,
            'summary': summary}, allow_nan=False, sort_keys=True))
    db.add(version); db.flush()
    drawing.current_boq_version_id = version.id
    drawing.boq_stale = False
    db.add(AuditLog(drawing_id=drawing.id, action='boq_generate_version', user=actor,
                    details_json=json.dumps({'version_id': version.id, 'template': template['name']})))
    return version


def generate_version(db, drawing, owner, config):
    from app.services.boq_engine.configuration import validate_rules, validate_config
    from app.services.boq_engine.workflow import review_conflict
    conflict = review_conflict(drawing)
    if conflict:
        raise ValueError(conflict['detail'])
    template = db.query(BOQTemplate).filter_by(id=config['template_id'], owner_id=owner.id).first()
    if template is None:
        raise ValueError('Template not found for this account')
    validate_rules([{k: getattr(r,k) for k in ('key','element_type','formula','unit','rate')} for r in template.rules])
    validate_config(config, template)
    rates = config.get('rates', {})
    if set(rates) - {r.key for r in template.rules}:
        raise ValueError('Rate key not found in template')
    accepted = [e for e in drawing.elements if e.verification_status in ('verified', 'modified')]
    net = wall_inputs(accepted, config.get('opening_map', {}), drawing.unit)
    rows = []
    for sr_no, rule in enumerate(template.rules, 1):
        matching = [e for e in accepted if e.type == rule.element_type]
        if not matching:
            continue
        traces, total = [], Decimal(0)
        for element in matching:
            inputs = dict(net[element.element_id]) if element.type == 'wall' else {k: v for k, v in element.measurements.items() if k in RULE_NAMES[element.type]}
            if element.type in ('door', 'window'):
                inputs.setdefault('count', 1)
            quantity = evaluate_formula(rule.formula, inputs, rule.unit)
            total += quantity
            entry = trace(element, rule.formula, inputs, quantity)
            if element.type == 'wall':
                entry['opening_sources'] = [trace(o, 'width * height', o.measurements,
                    number(o.measurements['width'])*number(o.measurements['height'])) for o in accepted
                    if config.get('opening_map', {}).get(o.element_id) == element.element_id]
                entry['sill_height_policy'] = 'User measurement where set; otherwise assumed door 0 m / window 0.9 m'
            traces.append(entry)
        rows.append({'key': rule.key, 'sr_no': sr_no, 'rule_id': rule.id, 'description': rule.description,
                     'category': rule.category, 'unit': rule.unit, 'quantity': str(total), 'element_type': rule.element_type,
                     'formula': rule.formula, 'source_element_ids': [e.element_id for e in matching],
                     'rate': str(number(rates.get(rule.key, rule.rate))), 'calc_status': 'calculated', 'traces': traces})
    for index, manual in enumerate(config.get('manual_items', [])):
        rows.append({'key': f'manual-{index+1}', 'sr_no': len(rows)+1, 'rule_id': None,
                     'description': manual['description'], 'category': manual.get('category', 'Manual'),
                     'unit': manual['unit'], 'quantity': str(number(manual['quantity'])), 'element_type': 'manual',
                     'formula': 'user-entered quantity', 'source_element_ids': [], 'rate': str(number(manual['rate'])),
                     'calc_status': 'manual', 'traces': [{'provenance': 'user-entered', 'actor': owner.username}]})
    summary = cost_summary(rows, config.get('contingency_percent', '0'))
    metadata = {'id': template.id, 'name': template.name, 'source': template.source, 'source_date': template.source_date,
                'rules': [{k: getattr(r, k) for k in ('id','key','element_type','description','formula','unit','category','rate')} for r in template.rules]}
    # Replace only the mutable current projection. Stored version JSON stays unchanged.
    db.query(BOQItem).filter_by(drawing_id=drawing.id).delete(synchronize_session=False)
    for row in rows:
        db.add(BOQItem(drawing_id=drawing.id, **{k: row[k] for k in ('sr_no','description','unit','element_type','formula','rule_id','category','calc_status')},
            quantity=float(row['quantity']), rate=float(row['rate']), amount=float(row['amount']),
            source_element_ids=json.dumps(row['source_element_ids']), trace_json=json.dumps(row['traces'])))
    version = save_snapshot(db, drawing, owner.username, rows, summary, metadata, config)
    config = dict(config, selected_version_id=version.id)
    drawing.boq_config_json = json.dumps(config)
    db.commit()
    return version


def snapshot_legacy(db, drawing, items, elements, actor):
    rows = []
    for item in items:
        sources = json.loads(item.source_element_ids)
        traces = [trace(e, e.quantity_calc.formula_expression, json.loads(e.quantity_calc.inputs_json), e.quantity_calc.quantity)
                  for e in elements if e.element_id in sources and e.quantity_calc]
        rows.append({'key': f'legacy-{item.sr_no}', 'sr_no': item.sr_no, 'description': item.description,
            'unit': item.unit, 'quantity': str(item.quantity), 'element_type': item.element_type,
            'formula': item.formula, 'source_element_ids': sources, 'rate': '0', 'amount': '0.00',
            'category': 'Legacy gross', 'rule_id': None, 'calc_status': 'uncosted', 'traces': traces})
    summary = cost_summary(rows, '0')
    return save_snapshot(db, drawing, actor, rows, summary, {'name':'Legacy gross quantities (uncosted)',
        'source':'Existing deterministic gross rules; no opening deduction', 'source_date':'2026-12-10'}, {}, legacy=True)


def version_diff(before, after):
    left, right = ({row['key']: row for row in snapshot['items']} for snapshot in (before, after))
    result = []
    for key in sorted(left.keys() | right.keys()):
        changes = {name: {'before': left.get(key, {}).get(name), 'after': right.get(key, {}).get(name)}
                   for name in ('description','unit','quantity','rate','amount','category','formula','traces')
                   if left.get(key, {}).get(name) != right.get(key, {}).get(name)}
        if changes:
            result.append({'key': key, 'status': 'added' if key not in left else 'removed' if key not in right else 'changed', 'changes': changes})
    if before['summary'] != after['summary']:
        result.append({'key':'summary', 'status':'changed', 'changes': {'summary': {'before':before['summary'], 'after':after['summary']}}})
    metadata = {key: {'before':before.get('template',{}).get(key), 'after':after.get('template',{}).get(key)}
        for key in ('id','name','source','source_date')
        if before.get('template',{}).get(key) != after.get('template',{}).get(key)}
    if metadata:
        result.append({'key':'template','status':'changed','changes':metadata})
    return result


def literal(cell, value):
    cell.value = value
    if isinstance(value, str):
        cell.data_type = 's'  # Untrusted descriptions/formulas are never Excel formulas.


def export_version(version):
    snapshot = json.loads(version.snapshot_json)
    legacy = snapshot.get('mode') == 'legacy_gross'
    wb = Workbook(); sheet = wb.active; sheet.title = 'Bill of Quantities'
    for cell, value in [('A1', f"Bill of Quantities - {snapshot['drawing_name']}"),
                        ('A2', f"Version {version.id} | {snapshot['rate_label']}"),
                        ('A3', f"Source: {snapshot['template']['source']} | Date: {snapshot['template']['source_date']}")]:
        literal(sheet[cell], value)
    for col, title in enumerate(['Sr. No.', 'Description', 'Unit', 'Quantity', 'Rate', 'Amount', 'Category', 'Rule', 'Status'], 1):
        literal(sheet.cell(4,col), title)
    for index, row in enumerate(snapshot['items'], 5):
        for col, key in enumerate(['sr_no','description','unit','quantity','rate','amount','category','formula','calc_status'], 1):
            value = float(row[key]) if legacy and key == 'quantity' else row[key]
            literal(sheet.cell(index,col), value)
    index = 6+len(snapshot['items'])
    for key, value in snapshot['summary']['categories'].items():
        literal(sheet.cell(index,2), f'Category: {key}'); literal(sheet.cell(index,6), value); index += 1
    for key in ('subtotal','contingency_percent','contingency','grand_total'):
        literal(sheet.cell(index,2), key); literal(sheet.cell(index,6), snapshot['summary'][key]); index += 1
    trace_sheet = wb.create_sheet('Traceability')
    if legacy:
        trace_sheet.cell(1,1,'Stored legacy traceability')
        for col,value in enumerate(['Element ID','Type','DXF Handle','DXF Entity Type','Layer','Detection Method','Verification','Formula','Inputs','Quantity + Unit'],1):
            literal(trace_sheet.cell(4,col),value)
    else:
        trace_sheet.append(['Line key', 'Element ID', 'Source DXF handle', 'Trace (measurements, inputs, formula, provenance)'])
    for row in snapshot['items']:
        for entry in row['traces']:
            if legacy:
                values = [entry.get('element_id'),row['element_type'],entry.get('source_entity_id'),
                    entry.get('source_entity_type'),entry.get('layer'),entry.get('detection_method'),
                    entry.get('verification_status'),entry.get('formula'),json.dumps(entry.get('inputs',{})),
                    f"{entry.get('quantity')} {row['unit']}"]
            else:
                values = [row['key'], entry.get('element_id', 'manual'), entry.get('source_entity_id'), json.dumps(entry, ensure_ascii=False)]
            for col, value in enumerate(values,1):
                literal(trace_sheet.cell(trace_sheet.max_row+1 if col == 1 else trace_sheet.max_row,col), value)
    for ws in wb:
        ws.column_dimensions['B'].width=60
        ws.column_dimensions['D'].width=24
    output = io.BytesIO(); wb.save(output); output.seek(0)
    return output
