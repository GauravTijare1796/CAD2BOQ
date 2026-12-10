from app.services.auth import get_current_user
from app.services.access import owned_drawing
from app.models.models import User
import os
import json
import uuid
import ezdxf
from fastapi import APIRouter, Depends, UploadFile, File, Form, HTTPException, BackgroundTasks
from sqlalchemy.orm import Session
from typing import List, Optional
from datetime import datetime, timezone

from app.database import get_db
from app.config import settings
from app.models.models import Drawing, Element, QuantityCalculation, DrawingStatus
from app.schemas.schemas import DrawingOut, DrawingListOut, ElementOut, ElementListOut, MessageOut, DrawingUpdate, UnitSelection, ViewerPreferences

from app.services.cad_engine.parser import DXFParser
from app.services.cad_engine.detector import ElementDetector
from app.services.quantity_engine.calculator import QuantityCalculator
from app.services.boq_engine.rules import BOQGenerator

router = APIRouter(prefix="/drawings", tags=["drawings"])

def _clean_display_name(raw: str, fallback: str) -> str:
    """Names are display text only (never used in a path). Strip control chars, trim, cap length."""
    cleaned = "".join(ch for ch in (raw or "") if ch.isprintable()).strip()
    return cleaned[:200] or fallback


@router.post("/upload", response_model=DrawingOut)
async def upload_drawing(
    file: UploadFile = File(...),
    name: Optional[str] = Form(None),
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    # Client-supplied text is used ONLY for display. Strip any directory part ("../x.dxf", "C:\\x.dxf").
    original_name = (file.filename or "").replace("\\", "/").split("/")[-1].strip()
    if not original_name.lower().endswith(".dxf"):
        raise HTTPException(status_code=400, detail="Only DXF files are supported")

    max_bytes = settings.MAX_UPLOAD_MB * 1024 * 1024
    os.makedirs(settings.UPLOAD_DIR, exist_ok=True)
    # Server-generated storage name: no client text ever reaches the filesystem path.
    filepath = os.path.join(settings.UPLOAD_DIR, f"{uuid.uuid4().hex}.dxf")

    def discard():
        try:
            os.remove(filepath)
        except OSError:
            pass

    # Stream to disk in chunks so an oversized upload is rejected without loading it all into memory.
    file_size = 0
    try:
        with open(filepath, "wb") as buffer:
            while True:
                chunk = await file.read(1024 * 1024)
                if not chunk:
                    break
                file_size += len(chunk)
                if file_size > max_bytes:
                    raise HTTPException(
                        status_code=413,
                        detail=f"File too large. Maximum size is {settings.MAX_UPLOAD_MB} MB",
                    )
                buffer.write(chunk)
    except HTTPException:
        discard()
        raise
    except Exception:
        discard()
        raise HTTPException(status_code=500, detail="Could not store the uploaded file")

    if file_size == 0:
        discard()
        raise HTTPException(status_code=400, detail="File is empty")

    # Reject structurally invalid DXF now, using the same reader the parser uses later.
    try:
        ezdxf.readfile(filepath)
    except Exception as e:
        discard()
        raise HTTPException(status_code=422, detail=f"Invalid or corrupt DXF file: {e}")

    drawing = Drawing(
        owner_id=user.id,
        name=_clean_display_name(name, original_name[:-4]),
        filename=original_name,
        filepath=filepath,
        file_size=file_size,
        status=DrawingStatus.UPLOADED.value,
    )
    db.add(drawing)
    db.commit()
    db.refresh(drawing)
    return drawing

@router.get("", response_model=DrawingListOut)
def list_drawings(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    drawings = db.query(Drawing).filter(Drawing.owner_id == user.id).all()
    return {"drawings": drawings, "total": len(drawings)}

@router.get("/{id}", response_model=DrawingOut)
def get_drawing(id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    drawing = owned_drawing(db, id, user)
    if not drawing:
        raise HTTPException(status_code=404, detail="Drawing not found")
    return drawing

@router.post("/{id}/process", response_model=DrawingOut)
def process_drawing(id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    drawing = owned_drawing(db, id, user)
    if not drawing:
        raise HTTPException(status_code=404, detail="Drawing not found")
        
    drawing.status = DrawingStatus.PROCESSING.value
    drawing.boq_stale = True
    drawing.viewer_preferences_json = json.dumps({**drawing.viewer_preferences, 'zoom': 1, 'panX': 0, 'panY': 0})
    db.commit()
    
    try:
        # 1. Parse DXF
        parser = DXFParser()
        parse_result = parser.parse(drawing.filepath)
        if parse_result.errors:
            drawing.status = DrawingStatus.ERROR.value
            drawing.error_message = "; ".join(parse_result.errors)
            db.commit()
            return drawing
            
        drawing.unit = drawing.unit_override or parse_result.unit
        drawing.unit_confident = bool(drawing.unit_override) or parse_result.unit_confident
        
        # 2. Detect elements
        detector = ElementDetector()
        detected_elements = detector.detect_all(parse_result.entities, unit=drawing.unit)
        
        # Old BOQ references are invalid after redetection.
        for previous in list(drawing.boq_items):
            db.delete(previous)
        # Clear old elements
        for previous in list(drawing.elements):
            db.delete(previous)
        db.flush()
        
        # 3. Save elements and quantities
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
            )
            db.add(elem)
            db.flush() # to get ID
            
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
        drawing.verified_elements = 0
        db.commit()
        
        # BOQ generation is an explicit command after human review.
        
        drawing.status = DrawingStatus.PROCESSED.value
        db.commit()
        db.refresh(drawing)
        return drawing
        
    except Exception as e:
        drawing.status = DrawingStatus.ERROR.value
        drawing.error_message = str(e)
        db.commit()
        db.refresh(drawing)
        return drawing

@router.patch("/{id}", response_model=DrawingOut)
def rename_drawing(id: int, data: DrawingUpdate, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    drawing = owned_drawing(db, id, user)
    if not drawing:
        raise HTTPException(status_code=404, detail="Drawing not found")
    if data.name.strip():
        drawing.name = data.name.strip()
        db.commit()
        db.refresh(drawing)
    return drawing

@router.delete("/{id}", response_model=MessageOut)
def delete_drawing(id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    drawing = owned_drawing(db, id, user)
    if not drawing:
        raise HTTPException(status_code=404, detail="Drawing not found")
    # Remove uploaded file if it exists
    try:
        if os.path.exists(drawing.filepath):
            os.remove(drawing.filepath)
    except Exception:
        pass
    db.delete(drawing)
    db.commit()
    return {"message": f"Drawing '{drawing.name}' deleted successfully"}

@router.get("/{id}/elements", response_model=ElementListOut)
def get_drawing_elements(id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    drawing = owned_drawing(db, id, user)
    if not drawing:
        raise HTTPException(status_code=404, detail="Drawing not found")
    
    elements = drawing.elements
    return {
        "elements": elements,
        "total": len(elements),
        "verified": sum(1 for e in elements if e.verification_status == "verified"),
        "pending": sum(1 for e in elements if e.verification_status == "pending"),
        "rejected": sum(1 for e in elements if e.verification_status == "rejected"),
    }

@router.post("/{id}/unit")
def select_unit(id: int, data: UnitSelection, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    drawing = owned_drawing(db, id, user)
    if drawing is None:
        raise HTTPException(status_code=404, detail="Drawing not found")
    drawing.unit_override = data.unit
    result = process_drawing(id, db, user)
    if result.status != DrawingStatus.PROCESSED.value:
        raise HTTPException(status_code=422, detail=result.error_message or "Unit reprocessing failed")
    return {"drawing": DrawingOut.model_validate(result),
            "warning": "Units confirmed. Detection rerun; previous reviews and measurement edits reset to pending. Review all elements again."}


@router.patch('/{id}/viewer-preferences', response_model=ViewerPreferences)
def save_viewer_preferences(id: int, data: ViewerPreferences, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    drawing = owned_drawing(db, id, user)
    preferences = data.model_dump()
    drawing.viewer_preferences_json = json.dumps(preferences)
    db.commit()
    return preferences
