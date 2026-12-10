from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session
from app.database import get_db
from app.models.models import User, Drawing, AuditLog
from app.services.auth import get_current_user
from scripts.seed_demo import seed_demo_project

router = APIRouter(prefix='/demo', tags=['demo'])


def require_demo(user):
    if not user.is_demo:
        raise HTTPException(status_code=403, detail='Use Try demo to reset the shared demonstration')


@router.post('/reset')
def reset_demo(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    require_demo(user)
    for drawing in db.query(Drawing).filter_by(owner_id=user.id, is_demo_sample=True).all():
        db.query(AuditLog).filter_by(drawing_id=drawing.id).delete(synchronize_session=False)
        db.delete(drawing)
    db.flush()
    seed_demo_project(db)
    return {'message': 'Shared demo sample reset. Private drawings are unchanged.'}


@router.get('/sample-dxf')
def get_sample_dxf(user: User = Depends(get_current_user)):
    from app.config import settings
    from pathlib import Path
    from scripts.generate_sample_dxf import generate
    path = Path(settings.SAMPLE_DXF_DIR) / 'sample_floor_plan.dxf'
    if not path.exists():
        generate()
    return FileResponse(path, filename='sample_floor_plan.dxf', media_type='application/dxf')


@router.post('/process-sample')
def process_sample(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    require_demo(user)
    from app.schemas.schemas import DrawingOut
    return DrawingOut.model_validate(seed_demo_project(db))
