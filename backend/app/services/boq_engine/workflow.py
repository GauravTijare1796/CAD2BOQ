"""Review gates shared by reads, explicit generation and exports."""
from app.services.element_review import ACCEPTED


def review_conflict(drawing, *, export=False):
    if not drawing.unit_confident:
        return {"detail": "Confirm drawing units before final BOQ generation or export"}
    pending = [e.element_id for e in drawing.elements if e.verification_status == "pending"]
    if pending:
        return {"detail": f"{len(pending)} elements still need review",
                "pending_element_ids": pending}
    if drawing.status != "processed":
        return {"detail": "Process the drawing before generating or exporting BOQ"}
    if export and drawing.boq_stale:
        return {"detail": "BOQ out of date - regenerate BOQ before export"}
    return None


def accepted_elements(drawing):
    return [e for e in drawing.elements if e.verification_status in ACCEPTED]
