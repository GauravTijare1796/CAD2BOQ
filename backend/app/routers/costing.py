"""Costing router: templates, per-drawing config, versioned BOQ generation."""
import json
from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse, JSONResponse
from sqlalchemy.orm import Session
from app.database import get_db
from app.models.models import BOQTemplate, BOQRule, BOQVersion, User
from app.schemas.costing import ConfigIn, TemplateIn, VersionViewIn
from app.services.auth import get_current_user
from app.services.access import owned_drawing
from app.services.boq_engine.workflow import review_conflict
from app.services.boq_engine.configuration import validate_rules, validate_config
from app.services.boq_engine.versions import (
    seed_template, generate_version, version_diff, export_version
)

router = APIRouter(prefix='/drawings', tags=['costing'])


def _validate_rules(rules):
    """Raise HTTPException 422 if any rule has an unsafe formula."""
    try:
        validate_rules([rule.model_dump() for rule in rules])
    except ValueError as error:
        raise HTTPException(status_code=422, detail=str(error)) from error


# ---------------------------------------------------------------------------
# Templates
# ---------------------------------------------------------------------------

def templates(drawing_id: int, db: Session, user: User):
    """List all templates owned by the user; seed the default if none exist."""
    seed_template(db, user.id)
    # The request session closes after this response; flush alone loses the seed.
    db.commit()
    rows = db.query(BOQTemplate).filter_by(owner_id=user.id).all()
    return [
        {
            'id': t.id,
            'name': t.name,
            'source': t.source,
            'source_date': t.source_date,
            'rules': [
                {k: getattr(r, k) for k in ('id', 'key', 'element_type', 'description', 'formula', 'unit', 'category', 'rate')}
                for r in t.rules
            ],
        }
        for t in rows
    ]


@router.get('/{drawing_id}/templates')
def list_templates(
    drawing_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    owned_drawing(db, drawing_id, user)
    return templates(drawing_id, db, user)


def create_template(drawing_id: int, body: TemplateIn, db: Session, user: User):
    """Create a new template owned by the user; validates all rule formulas."""
    _validate_rules(body.rules)
    template = BOQTemplate(
        owner_id=user.id,
        name=body.name,
        source=body.source,
        source_date=body.source_date,
    )
    template.rules = [BOQRule(**r.model_dump()) for r in body.rules]
    db.add(template)
    db.commit()
    db.refresh(template)
    return {
        'id': template.id,
        'name': template.name,
        'source': template.source,
        'source_date': template.source_date,
        'rules': [
            {k: getattr(r, k) for k in ('id', 'key', 'element_type', 'description', 'formula', 'unit', 'category', 'rate')}
            for r in template.rules
        ],
    }


@router.post('/{drawing_id}/templates', status_code=201)
def post_template(
    drawing_id: int,
    body: TemplateIn,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    owned_drawing(db, drawing_id, user)
    return create_template(drawing_id, body, db, user)


# ---------------------------------------------------------------------------
# Per-drawing BOQ config
# ---------------------------------------------------------------------------

def get_config(drawing_id: int, db: Session, user: User):
    """Return the stored BOQ config for a drawing, or an empty default."""
    drawing = owned_drawing(db, drawing_id, user)
    if drawing.boq_config_json:
        return json.loads(drawing.boq_config_json)
    return {'template_id': None, 'opening_map': {}, 'rates': {}, 'manual_items': [], 'contingency_percent': '0'}


@router.get('/{drawing_id}/boq-config')
def read_config(
    drawing_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    return get_config(drawing_id, db, user)


def save_config(drawing_id: int, body: ConfigIn, db: Session, user: User):
    """Persist the BOQ config for a drawing and mark BOQ stale."""
    drawing = owned_drawing(db, drawing_id, user)
    tmpl = None
    if body.template_id is not None:
        tmpl = db.query(BOQTemplate).filter_by(id=body.template_id, owner_id=user.id).first()
        if tmpl is None:
            raise HTTPException(status_code=404, detail='Template not found for this account')
    payload = body.model_dump()
    try:
        validate_config(payload, tmpl)
    except ValueError as error:
        raise HTTPException(status_code=422, detail=str(error)) from error
    # View selection is separate from quantity/rate configuration, and survives save.
    previous = json.loads(drawing.boq_config_json) if drawing.boq_config_json else {}
    for key in ('selected_version_id', 'compare_version_id'):
        if key in previous:
            payload[key] = previous[key]
    drawing.boq_config_json = json.dumps(payload)
    drawing.boq_stale = True
    db.commit()
    return json.loads(drawing.boq_config_json)


@router.put('/{drawing_id}/boq-config')
def write_config(
    drawing_id: int,
    body: ConfigIn,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    return save_config(drawing_id, body, db, user)


# ---------------------------------------------------------------------------
# Versioned BOQ generation
# ---------------------------------------------------------------------------

def versions(drawing_id: int, db: Session, user: User):
    """List all BOQ version headers for the drawing (newest first)."""
    drawing = owned_drawing(db, drawing_id, user)
    rows = (
        db.query(BOQVersion)
        .filter_by(drawing_id=drawing.id)
        .order_by(BOQVersion.id.desc())
        .all()
    )
    return [
        {'id': v.id, 'drawing_id': v.drawing_id, 'created_by': v.created_by, 'created_at': str(v.created_at)}
        for v in rows
    ]


@router.get('/{drawing_id}/boq-versions')
def list_versions(
    drawing_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    return versions(drawing_id, db, user)


@router.post('/{drawing_id}/boq-versions', status_code=201)
def create_version(
    drawing_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    drawing = owned_drawing(db, drawing_id, user)
    config = json.loads(drawing.boq_config_json) if drawing.boq_config_json else {}
    if not config.get('template_id'):
        raise HTTPException(status_code=409, detail='Save a BOQ config with a template before generating a version')
    try:
        version = generate_version(db, drawing, user, config)
    except ValueError as error:
        db.rollback()
        raise HTTPException(status_code=409, detail=str(error))
    return {'id': version.id, 'drawing_id': version.drawing_id, 'created_by': version.created_by}


@router.get('/{drawing_id}/boq-versions/{version_id}')
def get_version(
    drawing_id: int,
    version_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    owned_drawing(db, drawing_id, user)
    version = db.query(BOQVersion).filter_by(id=version_id, drawing_id=drawing_id).first()
    if version is None:
        raise HTTPException(status_code=404, detail='Version not found')
    return json.loads(version.snapshot_json)


@router.get('/{drawing_id}/boq-versions/{version_id}/diff')
def diff_versions(
    drawing_id: int,
    version_id: int,
    compare_to: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    owned_drawing(db, drawing_id, user)
    before = db.query(BOQVersion).filter_by(id=compare_to, drawing_id=drawing_id).first()
    after = db.query(BOQVersion).filter_by(id=version_id, drawing_id=drawing_id).first()
    if before is None or after is None:
        raise HTTPException(status_code=404, detail='Version not found')
    return version_diff(json.loads(before.snapshot_json), json.loads(after.snapshot_json))


@router.get('/{drawing_id}/boq-versions/{version_id}/excel')
def version_excel(drawing_id: int, version_id: int,
                  db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    """Export a selected stored snapshot after the same review gate as current export."""
    drawing = owned_drawing(db, drawing_id, user)
    version = db.query(BOQVersion).filter_by(id=version_id, drawing_id=drawing_id).first()
    if version is None:
        raise HTTPException(status_code=404, detail='Version not found')
    conflict = review_conflict(drawing, export=True)
    if conflict:
        return JSONResponse(status_code=409, content=conflict)
    return StreamingResponse(export_version(version),
        media_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
        headers={'Content-Disposition':f'attachment; filename=BOQ_{drawing_id}_version_{version_id}.xlsx'})


@router.patch('/{drawing_id}/boq-version-view')
def save_version_view(drawing_id: int, body: VersionViewIn,
                      db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    drawing = owned_drawing(db, drawing_id, user)
    for version_id in (body.selected_version_id, body.compare_version_id):
        if version_id is not None and db.query(BOQVersion).filter_by(id=version_id, drawing_id=drawing_id).first() is None:
            raise HTTPException(status_code=404, detail='Version not found')
    payload = json.loads(drawing.boq_config_json) if drawing.boq_config_json else {}
    payload.update(body.model_dump())
    drawing.boq_config_json = json.dumps(payload)
    db.commit()
    return body.model_dump()


@router.get('/{drawing_id}/boq-versions/{version_id}/pdf')
def version_pdf(drawing_id:int,version_id:int,db:Session=Depends(get_db),user:User=Depends(get_current_user)):
    from app.services.boq_engine.pdf_exporter import export_pdf
    drawing = owned_drawing(db,drawing_id,user)
    version=db.query(BOQVersion).filter_by(id=version_id,drawing_id=drawing_id).first()
    if version is None:raise HTTPException(status_code=404,detail='Version not found')
    conflict = review_conflict(drawing, export=True)
    if conflict:
        return JSONResponse(status_code=409, content=conflict)
    return StreamingResponse(export_pdf(version),media_type='application/pdf',
        headers={'Content-Disposition':f'attachment; filename=BOQ_{drawing_id}_version_{version_id}.pdf'})
