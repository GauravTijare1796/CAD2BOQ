"""Persist review transitions and their calculation/audit consequences atomically."""
import json
from datetime import datetime, timezone
import math

from app.models.models import AuditLog, Element, QuantityCalculation
from app.services.quantity_engine.calculator import QuantityCalculator

ACCEPTED = ("verified", "modified")


def snapshot(element):
    calc = element.quantity_calc
    return {
        "type": element.type, "layer": element.layer,
        "measurements": element.measurements,
        "verification_status": element.verification_status,
        "quantity": {"formula": calc.formula, "inputs": json.loads(calc.inputs_json),
                     "quantity": calc.quantity, "unit": calc.unit} if calc else None,
    }


def finish_review(db, element, action, actor, before, extra=None):
    element.drawing.boq_stale = True
    element.drawing.validation_stale = True
    db.flush()
    element.drawing.verified_elements = db.query(Element).filter(
        Element.drawing_id == element.drawing_id,
        Element.verification_status.in_(ACCEPTED),
    ).count()
    detail = {"before": before, "after": snapshot(element), "performed_by": actor}
    detail.update(extra or {})
    db.add(AuditLog(drawing_id=element.drawing_id, element_id=element.id,
                    action=action, user=actor, details_json=json.dumps(detail)))
    db.commit()
    db.refresh(element)
    return element


def edit_element(db, element, update):
    before = snapshot(element)
    measurements = dict(element.measurements)
    measurements.update(update.measurements or {})
    for key, value in measurements.items():
        if not isinstance(value, (int, float)) or isinstance(value, bool):
            raise ValueError(f"{key} must be a finite number")
        if not math.isfinite(value) or value < 0:
            raise ValueError(f"{key} must be finite and non-negative")
    new_type = update.type if update.type is not None else element.type
    if new_type not in ("wall", "door", "window", "room", "dimension"):
        raise ValueError("Unsupported element type")
    calc = QuantityCalculator().calculate(new_type, measurements)
    element.type = new_type
    if update.layer is not None:
        element.layer = update.layer
    properties = dict(element.properties)
    sources = dict(properties.get('measurement_sources', {}))
    for key, value in (update.measurements or {}).items():
        if value != element.measurements.get(key):
            sources[key] = 'user-entered'
    properties['measurement_sources'] = sources
    element.properties_json = json.dumps(properties)
    element.measurements_json = json.dumps(measurements)
    if calc:
        if element.quantity_calc is None:
            element.quantity_calc = QuantityCalculation()
        target = element.quantity_calc
        target.formula = calc.formula
        target.formula_expression = calc.formula_expression
        target.inputs_json = json.dumps(calc.inputs)
        target.quantity = calc.quantity
        target.unit = calc.unit
    elif element.quantity_calc is not None:
        element.quantity_calc = None
    element.verification_status = "modified"
    element.verified_by = update.performed_by
    element.verified_at = datetime.now(timezone.utc)
    element.rejection_reason = None
    return finish_review(db, element, "edit", update.performed_by, before)


def review_element(db, element, status, actor, reason=None):
    if element.verification_status == status:
        return element
    before = snapshot(element)
    element.verification_status = status
    element.rejection_reason = reason if status == "rejected" else None
    element.verified_by = actor if status == "verified" else None
    element.verified_at = datetime.now(timezone.utc) if status == "verified" else None
    return finish_review(db, element, "verify" if status == "verified" else "reject",
                         actor, before, {"reason": reason} if reason else None)
