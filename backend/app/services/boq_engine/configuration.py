"""Validate persisted rule/config inputs without changing measured geometry."""
from app.services.boq_engine.formulas import number
from app.services.boq_engine.versions import validate_rule


def validate_rules(rules):
    keys = [r['key'] for r in rules]
    if len(set(keys)) != len(keys):
        raise ValueError('Rule keys must be unique within a template')
    if any(key in ('summary','template') or key.startswith('manual-') for key in keys):
        raise ValueError('Rule keys summary, template and manual-* are reserved')
    for rule in rules:
        validate_rule(rule)


def validate_config(config, template):
    rates = config.get('rates', {})
    if rates and template is None:
        raise ValueError('Choose a template before setting rates')
    if template is not None and set(rates) - {r.key for r in template.rules}:
        raise ValueError('Rate key not found in template')
    for rate in rates.values():
        number(rate)
    number(config.get('contingency_percent', '0'), maximum='100')
    for item in config.get('manual_items', []):
        number(item['quantity'])
        number(item['rate'])
