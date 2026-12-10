"""Viewer display settings persist without changing quantities or review state."""
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from fastapi import HTTPException
from app.database import Base
from app.models.models import Drawing, User
from app.routers import drawings
from app.schemas import schemas


def test_viewer_preferences_survive_refresh_and_are_owner_scoped(tmp_path):
    engine = create_engine('sqlite:///' + (tmp_path / 'viewer.db').as_posix())
    Base.metadata.create_all(engine)
    with Session(engine) as db:
        a, b = User(username='viewer-a', password_hash='unused'), User(username='viewer-b', password_hash='unused')
        db.add_all([a, b]); db.commit()
        drawing = Drawing(name='view', filename='view.dxf', filepath=str(tmp_path / 'view.dxf'), owner_id=a.id,
                          status='processed', boq_stale=False, verified_elements=5)
        db.add(drawing); db.commit()
        did, aid, bid = drawing.id, a.id, b.id
        preferences = schemas.ViewerPreferences(theme='dark', labels='all', showGrid=False, showCadText=True,
                                                zoom=2, panX=10, panY=-5)
        result = drawings.save_viewer_preferences(did, preferences, db, a)
        assert result['theme'] == 'dark'
        with pytest.raises(HTTPException) as exc:
            drawings.save_viewer_preferences(did, preferences, db, b)
        assert exc.value.status_code == 404
    with Session(engine) as db:
        drawing = drawings.get_drawing(did, db, db.get(User, aid))
        assert drawing.viewer_preferences == preferences.model_dump()
        assert drawing.boq_stale is False and drawing.verified_elements == 5
        assert drawing.status == 'processed'
        with pytest.raises(HTTPException):
            drawings.get_drawing(did, db, db.get(User, bid))
    engine.dispose()


@pytest.mark.parametrize('payload', [{'zoom': 0}, {'zoom': 100}, {'panX': float('nan')}, {'labels': 'invalid'}, {'theme': 'invalid'}])
def test_invalid_viewer_preferences_rejected(payload):
    with pytest.raises(ValueError):
        schemas.ViewerPreferences(**payload)
