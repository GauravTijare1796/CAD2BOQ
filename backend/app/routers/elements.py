from app.services.auth import get_current_user
from app.services.access import owned_element
from app.models.models import User
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.database import get_db
from app.models.models import Element
from app.schemas.schemas import ElementOut, ElementUpdate, VerifyRequest, RejectRequest
from app.services.element_review import edit_element, review_element

router = APIRouter(prefix="/elements", tags=["elements"])


@router.patch("/{id}", response_model=ElementOut)
def update_element(id: int, update_data: ElementUpdate, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    element = owned_element(db, id, user)
    try:
        return edit_element(db, element, update_data.model_copy(update={'performed_by': user.username}))
    except ValueError as exc:
        db.rollback()
        raise HTTPException(status_code=422, detail=str(exc))


@router.post("/{id}/verify", response_model=ElementOut)
def verify_element(id: int, req: VerifyRequest, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    return review_element(db, owned_element(db, id, user), "verified", user.username)


@router.post("/{id}/reject", response_model=ElementOut)
def reject_element(id: int, req: RejectRequest, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    return review_element(db, owned_element(db, id, user), "rejected", user.username, req.reason)
