"""Persisted owner-scoped mappings and advisory diagnostics. No geometry maths."""
import json
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.database import get_db
from app.models.models import AuditLog, User, ValidationFlag
from app.schemas.validation import LayerMappingIn
from app.services.access import owned_drawing
from app.services.auth import get_current_user
from app.services.cad_engine.parser import DXFParser
from app.services.drawing_processing import process_drawing_data
from app.services.validation import refresh_validation

router=APIRouter(prefix='/drawings',tags=['validation'])


@router.get('/{drawing_id}/layer-mapping')
def read_layer_mapping(drawing_id:int,db:Session=Depends(get_db),user:User=Depends(get_current_user)):
    drawing=owned_drawing(db,drawing_id,user)
    report=json.loads(drawing.cleanup_report_json) if drawing.cleanup_report_json else {}
    layers=report.get('layers')
    if layers is None:
        parsed=DXFParser().parse(drawing.filepath)
        if parsed.errors: raise HTTPException(status_code=422,detail='; '.join(parsed.errors))
        from app.services.cad_engine.detector import ElementDetector
        detector=ElementDetector()
        counts={}
        for entity in parsed.entities:
            name=entity.get('layer','')
            counts.setdefault(name,{'name':name,'entity_count':0,'detected_type':detector.classify_entity(entity)})['entity_count']+=1
        layers=list(counts.values())
    return {'layers':json.loads(drawing.layer_mapping_json) if drawing.layer_mapping_json else {},
            'inventory':layers,'cleanup':report}


@router.put('/{drawing_id}/layer-mapping')
def save_layer_mapping(drawing_id:int,body:LayerMappingIn,db:Session=Depends(get_db),user:User=Depends(get_current_user)):
    drawing=owned_drawing(db,drawing_id,user)
    parsed=DXFParser().parse(drawing.filepath)
    if parsed.errors: raise HTTPException(status_code=422,detail='; '.join(parsed.errors))
    available={entity.get('layer','') for entity in parsed.entities}
    if set(body.layers)-available:
        raise HTTPException(status_code=422,detail='Mappings refer to layers absent from this drawing')
    before=json.loads(drawing.layer_mapping_json) if drawing.layer_mapping_json else {}
    after={key:rule.model_dump() for key,rule in body.layers.items()}
    drawing.layer_mapping_json=json.dumps(after)
    try:
        process_drawing_data(db,drawing)
        db.add(AuditLog(drawing_id=drawing.id,action='layer_mapping',user=user.username,
            details_json=json.dumps({'before':before,'after':after,'reviews_reset':True})))
        db.commit()
    except Exception as error:
        db.rollback()
        raise HTTPException(status_code=422,detail=f'Mapping was not saved: {error}') from error
    return {'layers':after,'warning':'Mapping saved and detection rerun. Reviews, element measurement edits and opening associations reset; BOQ is stale.',
            'total_elements':drawing.total_elements}


@router.get('/{drawing_id}/validation')
def read_validation(drawing_id:int,db:Session=Depends(get_db),user:User=Depends(get_current_user)):
    drawing=owned_drawing(db,drawing_id,user)
    rows=db.query(ValidationFlag).filter_by(drawing_id=drawing.id).order_by(ValidationFlag.id).all()
    return {'advisory_only':True,'stale':drawing.validation_stale,
        'flags':[{'id':row.id,'code':row.code,'severity':row.severity,'message':row.message,
                  'element_id':row.element_id,'details':json.loads(row.details_json)} for row in rows]}


@router.post('/{drawing_id}/validation/recheck')
def recheck_validation(drawing_id:int,db:Session=Depends(get_db),user:User=Depends(get_current_user)):
    drawing=owned_drawing(db,drawing_id,user)
    refresh_validation(db,drawing); db.commit()
    return read_validation(drawing_id,db,user)
