import json
from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session
from app.database import get_db
from app.models.models import Drawing, Element, BOQItem, VerificationStatus
from app.schemas.schemas import BOQOut, BOQItemOut, TraceabilityOut, TraceabilityItem
from app.services.boq_engine.rules import BOQGenerator
from app.services.boq_engine.exporter import ExcelExporter

router = APIRouter(prefix="/drawings", tags=["boq"])

def _serialize_boq_items(items):
    """Ensure source_element_ids is a list, not a JSON string."""
    result = []
    for item in items:
        ids = item.source_element_ids
        if isinstance(ids, str):
            try:
                ids = json.loads(ids)
            except Exception:
                ids = []
        result.append(BOQItemOut(
            id=item.id,
            sr_no=item.sr_no,
            description=item.description,
            unit=item.unit,
            quantity=item.quantity,
            element_type=item.element_type,
            formula=item.formula,
            source_element_ids=ids or [],
            rate=item.rate,
            amount=item.amount,
        ))
    return result

@router.get("/{id}/boq", response_model=BOQOut)
def get_boq(id: int, db: Session = Depends(get_db)):
    drawing = db.query(Drawing).filter(Drawing.id == id).first()
    if not drawing:
        raise HTTPException(status_code=404, detail="Drawing not found")
        
    elements = drawing.elements
    
    # Regenerate BOQ to reflect any element edits
    generator = BOQGenerator()
    boq_items = generator.generate(drawing.id, elements, db)
    
    total_elements = len(elements)
    verified_count = sum(1 for e in elements if e.verification_status == VerificationStatus.VERIFIED.value)
    
    return {
        "drawing_id": drawing.id,
        "drawing_name": drawing.name,
        "items": _serialize_boq_items(boq_items),
        "total_items": len(boq_items),
        "all_verified": verified_count == total_elements and total_elements > 0,
        "verified_count": verified_count,
        "total_elements": total_elements
    }

@router.get("/{id}/traceability", response_model=TraceabilityOut)
def get_traceability(id: int, db: Session = Depends(get_db)):
    drawing = db.query(Drawing).filter(Drawing.id == id).first()
    if not drawing:
        raise HTTPException(status_code=404, detail="Drawing not found")
        
    items = []
    for elem in drawing.elements:
        boq_item = None
        for bi in drawing.boq_items:
            source_ids = json.loads(bi.source_element_ids) if bi.source_element_ids else []
            if elem.element_id in source_ids:
                boq_item = bi
                break
                
        qcalc = elem.quantity_calc
        
        ti = TraceabilityItem(
            element_id=elem.element_id,
            element_type=elem.type,
            source_entity_id=elem.source_entity_id,
            source_entity_type=elem.source_entity_type,
            layer=elem.layer,
            detection_method=elem.detection_method,
            confidence=elem.confidence,
            measurements=elem.measurements,
            verification_status=elem.verification_status,
            formula=qcalc.formula if qcalc else None,
            formula_expression=qcalc.formula_expression if qcalc else None,
            inputs=json.loads(qcalc.inputs_json) if qcalc and qcalc.inputs_json else {},
            quantity=qcalc.quantity if qcalc else None,
            unit=qcalc.unit if qcalc else None,
            boq_item_sr_no=boq_item.sr_no if boq_item else None,
            boq_description=boq_item.description if boq_item else None,
        )
        items.append(ti)
        
    return {
        "drawing_id": drawing.id,
        "drawing_name": drawing.name,
        "items": items,
        "total": len(items)
    }

@router.get("/{id}/export/excel")
def export_excel(id: int, db: Session = Depends(get_db)):
    drawing = db.query(Drawing).filter(Drawing.id == id).first()
    if not drawing:
        raise HTTPException(status_code=404, detail="Drawing not found")
        
    generator = BOQGenerator()
    boq_items = generator.generate(drawing.id, drawing.elements, db)
    
    exporter = ExcelExporter()
    output = exporter.export(drawing, boq_items, drawing.elements)
    
    return StreamingResponse(
        output,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={
            "Content-Disposition": f"attachment; filename=BOQ_{drawing.filename}.xlsx"
        }
    )
