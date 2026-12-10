"""All resource lookups are scoped to the authenticated owner."""
from fastapi import HTTPException
from app.models.models import Drawing, Element


def owned_drawing(db, drawing_id, user):
    drawing = db.query(Drawing).filter(Drawing.id == drawing_id, Drawing.owner_id == user.id).first()
    if drawing is None:
        raise HTTPException(status_code=404, detail='Drawing not found')
    return drawing


def owned_element(db, element_id, user):
    element = db.query(Element).join(Drawing).filter(Element.id == element_id, Drawing.owner_id == user.id).first()
    if element is None:
        raise HTTPException(status_code=404, detail='Element not found')
    return element
