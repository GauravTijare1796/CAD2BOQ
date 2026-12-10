from app.services.auth import get_current_user
from app.services.access import owned_drawing
from app.models.models import User
import json
from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse, JSONResponse
from sqlalchemy.orm import Session
from app.database import get_db
from app.models.models import Drawing, Element, BOQItem, VerificationStatus
from app.schemas.schemas import BOQOut, BOQItemOut, TraceabilityOut, TraceabilityItem
from app.services.boq_engine.rules import BOQGenerator
from app.services.boq_engine.workflow import review_conflict, accepted_elements
from app.services.boq_engine.versions import generate_version, snapshot_legacy, export_version
from app.models.models import BOQVersion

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
def get_boq(id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    drawing = owned_drawing(db, id, user)
    if not drawing:
        raise HTTPException(status_code=404, detail="Drawing not found")
        
    elements = drawing.elements
    
    conflict = review_conflict(drawing)
    if conflict:
        return JSONResponse(status_code=409, content=conflict)
    boq_items = db.query(BOQItem).filter_by(drawing_id=id).order_by(BOQItem.sr_no).all()
    
    total_elements = len(elements)
    verified_count = len(accepted_elements(drawing))
    
    return {
        "drawing_id": drawing.id,
        "drawing_name": drawing.name,
        "items": _serialize_boq_items(boq_items),
        "total_items": len(boq_items),
        "all_verified": not any(e.verification_status == 'pending' for e in elements),
        "boq_stale": drawing.boq_stale,
        "verified_count": verified_count,
        "total_elements": total_elements
    }

@router.post("/{id}/boq/generate", response_model=BOQOut)
def generate_boq(id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    drawing = owned_drawing(db, id, user)
    if drawing is None:
        raise HTTPException(status_code=404, detail="Drawing not found")
    conflict = review_conflict(drawing)
    if conflict:
        return JSONResponse(status_code=409, content=conflict)
    config = json.loads(drawing.boq_config_json) if drawing.boq_config_json else {}
    if config.get('template_id'):
        try:
            generate_version(db, drawing, user, config)
        except ValueError as error:
            db.rollback()
            raise HTTPException(status_code=409, detail=str(error)) from error
    else:
        items = BOQGenerator().generate(id, drawing.elements, db, commit=False)
        snapshot_legacy(db, drawing, items, accepted_elements(drawing), user.username)
        db.commit()
    return get_boq(id, db, user)


@router.get("/{id}/traceability", response_model=TraceabilityOut)
def get_traceability(id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    drawing = owned_drawing(db, id, user)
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
            properties=elem.properties,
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
def export_excel(id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    drawing = owned_drawing(db, id, user)
    if not drawing:
        raise HTTPException(status_code=404, detail="Drawing not found")
        
    conflict = review_conflict(drawing, export=True)
    if conflict:
        return JSONResponse(status_code=409, content=conflict)
    version = db.query(BOQVersion).filter_by(id=drawing.current_boq_version_id, drawing_id=id).first()
    if version is None:
        return JSONResponse(status_code=409, content={'detail':'Generate a stored BOQ version before export'})
    output = export_version(version)
    
    return StreamingResponse(
        output,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={
            "Content-Disposition": f"attachment; filename=BOQ_{id}_version_{version.id}.xlsx"
        }
    )


@router.get('/{id}/export/pdf')
def export_pdf_current(id:int,db:Session=Depends(get_db),user:User=Depends(get_current_user)):
    from app.services.boq_engine.pdf_exporter import export_pdf
    drawing=owned_drawing(db,id,user)
    conflict=review_conflict(drawing,export=True)
    if conflict:return JSONResponse(status_code=409,content=conflict)
    version=db.query(BOQVersion).filter_by(id=drawing.current_boq_version_id,drawing_id=id).first()
    if version is None:raise HTTPException(status_code=409,detail='Generate a stored BOQ version before export')
    return StreamingResponse(export_pdf(version),media_type='application/pdf',
        headers={'Content-Disposition':f'attachment; filename=BOQ_{id}_version_{version.id}.pdf'})
