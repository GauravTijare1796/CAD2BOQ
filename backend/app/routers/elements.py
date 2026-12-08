from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.database import get_db
from app.models.models import Element
from app.schemas.schemas import ElementOut, ElementUpdate, VerifyRequest, RejectRequest
from app.services.element_review import edit_element, review_element

router = APIRouter(prefix="/elements", tags=["elements"])


def find_element(db, id):
    element = db.get(Element, id)
    if element is None:
        raise HTTPException(status_code=404, detail="Element not found")
    return element


@router.patch("/{id}", response_model=ElementOut)
def update_element(id: int, update_data: ElementUpdate, db: Session = Depends(get_db)):
    element = find_element(db, id)
    try:
        return edit_element(db, element, update_data)
    except ValueError as exc:
        db.rollback()
        raise HTTPException(status_code=422, detail=str(exc))


@router.post("/{id}/verify", response_model=ElementOut)
def verify_element(id: int, req: VerifyRequest, db: Session = Depends(get_db)):
    return review_element(db, find_element(db, id), "verified", req.verified_by)


@router.post("/{id}/reject", response_model=ElementOut)
def reject_element(id: int, req: RejectRequest, db: Session = Depends(get_db)):
    return review_element(db, find_element(db, id), "rejected", req.rejected_by, req.reason)
