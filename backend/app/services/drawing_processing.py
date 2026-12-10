"""Transactional parse/detect/calculate/persist orchestration, shared by mapping and process."""
import json
from app.models.models import Element, QuantityCalculation
from app.services.cad_engine.parser import DXFParser
from app.services.cad_engine.detector import ElementDetector
from app.services.quantity_engine.calculator import QuantityCalculator
from app.services.validation import refresh_validation


def process_drawing_data(db,drawing):
    parsed=DXFParser().parse(drawing.filepath)
    if parsed.errors: raise ValueError('; '.join(parsed.errors))
    unit=drawing.unit_override or parsed.unit
    mapping=json.loads(drawing.layer_mapping_json) if drawing.layer_mapping_json else {}
    detector=ElementDetector()
    detected=detector.detect_all(parsed.entities,unit=unit,layer_mapping=mapping)
    # Parse/detection complete before clearing anything. Caller rolls back all
    # changes if persistence fails; immutable prior snapshots are never removed.
    for item in list(drawing.boq_items): db.delete(item)
    for element in list(drawing.elements): db.delete(element)
    db.flush()
    # Clear ORM collections so a same-session read cannot retain deleted elements.
    db.expire(drawing,['elements','boq_items'])
    drawing.unit=unit
    drawing.unit_confident=bool(drawing.unit_override) or parsed.unit_confident
    calculator=QuantityCalculator()
    for detected_element in detected:
        element=Element(drawing_id=drawing.id,element_id=detected_element.element_id,
            type=detected_element.type,source_entity_id=detected_element.source_entity_id,
            source_entity_type=detected_element.source_entity_type,layer=detected_element.layer,
            detection_method=detected_element.detection_method,confidence=detected_element.confidence,
            geometry_json=json.dumps(detected_element.geometry),
            measurements_json=json.dumps(detected_element.measurements),
            properties_json=json.dumps(detected_element.properties))
        db.add(element); db.flush()
        result=calculator.calculate(element.type,detected_element.measurements)
        if result:
            db.add(QuantityCalculation(element_id=element.id,formula=result.formula,
                formula_expression=result.formula_expression,inputs_json=json.dumps(result.inputs),
                quantity=result.quantity,unit=result.unit))
    drawing.total_elements=len(detected)
    drawing.verified_elements=0
    drawing.boq_stale=True
    drawing.status='processed'
    drawing.error_message=None
    drawing.cleanup_report_json=json.dumps(detector.cleanup_report,allow_nan=False)
    drawing.viewer_preferences_json=json.dumps({**drawing.viewer_preferences,'zoom':1,'panX':0,'panY':0})
    if drawing.boq_config_json:
        config=json.loads(drawing.boq_config_json)
        config['opening_map']={}
        drawing.boq_config_json=json.dumps(config)
    db.flush(); db.expire(drawing,['elements'])
    refresh_validation(db,drawing)
    return drawing
