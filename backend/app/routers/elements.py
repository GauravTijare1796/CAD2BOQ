import json
from datetime import datetime, timezone
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.database import get_db
from app.models.models import Element, QuantityCalculation, Drawing, VerificationStatus, AuditLog
from app.schemas.schemas import ElementOut, ElementUpdate, VerifyRequest, RejectRequest, MessageOut
from app.services.quantity_engine.calculator import QuantityCalculator
from app.services.boq_engine.rules import BOQGenerator

router = APIRouter(prefix="/elements", tags=["elements"])

@router.patch("/{id}", response_model=ElementOut)
def update_element(id: int, update_data: ElementUpdate, db: Session = Depends(get_db)):
    element = db.query(Element).filter(Element.id == id).first()
    if not element:
        raise HTTPException(status_code=404, detail="Element not found")
    
    if update_data.type:
        element.type = update_data.type
    if update_data.layer:
        element.layer = update_data.layer
    if update_data.measurements:
        current_m = element.measurements
        current_m.update(update_data.measurements)
        element.measurements_json = json.dumps(current_m)
        
        calculator = QuantityCalculator()
        calc_result = calculator.calculate(element.type, current_m)
        
        if calc_result:
            if element.quantity_calc:
                element.quantity_calc.formula = calc_result.formula
                element.quantity_calc.formula_expression = calc_result.formula_expression
                element.quantity_calc.inputs_json = json.dumps(calc_result.inputs)
                element.quantity_calc.quantity = calc_result.quantity
                element.quantity_calc.unit = calc_result.unit
            else:
                qcalc = QuantityCalculation(
                    element_id=element.id,
                    formula=calc_result.formula,
                    formula_expression=calc_result.formula_expression,
                    inputs_json=json.dumps(calc_result.inputs),
                    quantity=calc_result.quantity,
                    unit=calc_result.unit
                )
                db.add(qcalc)
                
    db.commit()
    db.refresh(element)
    
    return element

@router.post("/{id}/verify", response_model=ElementOut)
def verify_element(id: int, req: VerifyRequest, db: Session = Depends(get_db)):
    element = db.query(Element).filter(Element.id == id).first()
    if not element:
        raise HTTPException(status_code=404, detail="Element not found")
        
    if element.verification_status != VerificationStatus.VERIFIED.value:
        element.verification_status = VerificationStatus.VERIFIED.value
        element.verified_by = req.verified_by
        element.verified_at = datetime.now(timezone.utc)
        
        drawing = element.drawing
        drawing.verified_elements = db.query(Element).filter(
            Element.drawing_id == element.drawing_id,
            Element.verification_status == VerificationStatus.VERIFIED.value
        ).count()
        
        audit = AuditLog(
            drawing_id=element.drawing_id,
            element_id=element.id,
            action="verify",
            user=req.verified_by
        )
        db.add(audit)
        db.commit()
        db.refresh(element)
        
    return element

@router.post("/{id}/reject", response_model=ElementOut)
def reject_element(id: int, req: RejectRequest, db: Session = Depends(get_db)):
    element = db.query(Element).filter(Element.id == id).first()
    if not element:
        raise HTTPException(status_code=404, detail="Element not found")
        
    if element.verification_status != VerificationStatus.REJECTED.value:
        element.verification_status = VerificationStatus.REJECTED.value
        element.rejection_reason = req.reason
        
        drawing = element.drawing
        drawing.verified_elements = db.query(Element).filter(
            Element.drawing_id == element.drawing_id,
            Element.verification_status == VerificationStatus.VERIFIED.value
        ).count()
        
        audit = AuditLog(
            drawing_id=element.drawing_id,
            element_id=element.id,
            action="reject",
            details_json=json.dumps({"reason": req.reason}),
            user=req.rejected_by
        )
        db.add(audit)
        db.commit()
        db.refresh(element)
        
    return element
