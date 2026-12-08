from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from app.database import get_db, Base, engine
from scripts.seed_demo import seed_demo_project
from app.schemas.schemas import MessageOut

router = APIRouter(prefix="/demo", tags=["demo"])

@router.post("/reset", response_model=MessageOut)
def reset_demo(db: Session = Depends(get_db)):
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    seed_demo_project(db)
    return {"message": "Demo data reset successfully"}

@router.get("/sample-dxf")
def get_sample_dxf():
    from app.config import settings
    import os
    sample_path = os.path.join(settings.SAMPLE_DXF_DIR, "sample_floor_plan.dxf")
    if not os.path.exists(sample_path):
        from scripts.generate_sample_dxf import generate
        generate()
    return {"path": sample_path}

@router.post("/process-sample")
def process_sample(db: Session = Depends(get_db)):
    from app.routers.drawings import process_drawing
    from app.models.models import Drawing
    # Return the existing demo drawing
    drawing = db.query(Drawing).filter(Drawing.filename == "sample_floor_plan.dxf").first()
    if drawing:
        return drawing
    return {"error": "Sample drawing not found, please reset demo first"}
