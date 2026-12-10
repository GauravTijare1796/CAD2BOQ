import os
import shutil
import json
from datetime import datetime, timezone
from sqlalchemy.orm import Session
from app.config import settings
from app.models.models import Drawing, Element, QuantityCalculation, DrawingStatus, VerificationStatus
from scripts.generate_sample_dxf import generate
from app.services.cad_engine.parser import DXFParser
from app.services.cad_engine.detector import ElementDetector
from app.services.quantity_engine.calculator import QuantityCalculator
from app.services.boq_engine.rules import BOQGenerator

def seed_demo_project(db: Session):
    from app.services.auth import get_demo_user
    demo_user = get_demo_user(db)
    existing = db.query(Drawing).filter_by(owner_id=demo_user.id, is_demo_sample=True).first()
    if existing:
        return existing
    os.makedirs(settings.SAMPLE_DXF_DIR, exist_ok=True)
    sample_path = os.path.join(settings.SAMPLE_DXF_DIR, "sample_floor_plan.dxf")
    if not os.path.exists(sample_path):
        generate()
        
    os.makedirs(settings.UPLOAD_DIR, exist_ok=True)
    upload_path = os.path.join(settings.UPLOAD_DIR, "sample_floor_plan.dxf")
    shutil.copy2(sample_path, upload_path)
    
    drawing = Drawing(
        owner_id=demo_user.id,
        is_demo_sample=True,
        name="Sample Floor Plan — 2BHK",
        filename="sample_floor_plan.dxf",
        filepath=upload_path,
        file_size=os.path.getsize(upload_path),
        status=DrawingStatus.PROCESSING.value
    )
    db.add(drawing)
    db.commit()
    db.refresh(drawing)
    
    parser = DXFParser()
    parse_result = parser.parse(drawing.filepath)
    drawing.unit = parse_result.unit
    drawing.unit_confident = parse_result.unit_confident
    
    detector = ElementDetector()
    detected_elements = detector.detect_all(parse_result.entities, unit=drawing.unit)
    
    calculator = QuantityCalculator()
    
    saved_elements = []
    for det_elem in detected_elements:
        elem = Element(
            element_id=det_elem.element_id,
            drawing_id=drawing.id,
            type=det_elem.type,
            source_entity_id=det_elem.source_entity_id,
            source_entity_type=det_elem.source_entity_type,
            layer=det_elem.layer,
            detection_method=det_elem.detection_method,
            confidence=det_elem.confidence,
            geometry_json=json.dumps(det_elem.geometry),
            measurements_json=json.dumps(det_elem.measurements),
            properties_json=json.dumps(det_elem.properties),
            verification_status=VerificationStatus.VERIFIED.value,
            verified_by="demo_user",
            verified_at=datetime.now(timezone.utc)
        )
        db.add(elem)
        db.flush()
        
        calc_result = calculator.calculate(elem.type, det_elem.measurements)
        if calc_result:
            qcalc = QuantityCalculation(
                element_id=elem.id,
                formula=calc_result.formula,
                formula_expression=calc_result.formula_expression,
                inputs_json=json.dumps(calc_result.inputs),
                quantity=calc_result.quantity,
                unit=calc_result.unit
            )
            db.add(qcalc)
        saved_elements.append(elem)
        
    drawing.total_elements = len(saved_elements)
    drawing.verified_elements = len(saved_elements)
    db.commit()
    
    boq_generator = BOQGenerator()
    boq_generator.generate(drawing.id, saved_elements, db)
    
    drawing.status = DrawingStatus.PROCESSED.value
    db.commit()

    return drawing
