"""Step 5 service tests use real disposable DBs, without TestClient/asyncio."""
import importlib
from datetime import timedelta
import pytest
from fastapi import HTTPException
from sqlalchemy import create_engine, text
from sqlalchemy.orm import Session
from app.database import Base
from app.config import Settings


def test_password_hash_and_token_validation():
    auth = importlib.import_module('app.services.auth')
    hashed = auth.hash_password('a-good-test-password')
    assert hashed.startswith('$argon2id$')
    assert auth.verify_password('a-good-test-password', hashed)
    assert not auth.verify_password('incorrect', hashed)
    assert auth.decode_token(auth.create_token(42)) == 42
    for token in ['invalid', auth.create_token(42, expires=timedelta(seconds=-1))]:
        with pytest.raises(HTTPException) as exc:
            auth.decode_token(token)
        assert exc.value.status_code == 401


@pytest.mark.parametrize('secret', ['change-me-in-production', 'short'])
def test_production_secret_rejected(secret):
    with pytest.raises(ValueError, match='Set a non-default SECRET_KEY'):
        Settings(DEBUG=False, SECRET_KEY=secret)


def test_owned_lookup_and_persistent_demo_reset(tmp_path):
    auth = importlib.import_module('app.services.auth')
    access = importlib.import_module('app.services.access')
    models = importlib.import_module('app.models.models')
    demo = importlib.import_module('app.routers.demo')
    engine = create_engine('sqlite:///' + (tmp_path / 'auth.db').as_posix())
    Base.metadata.create_all(engine)
    with Session(engine) as db:
        a = models.User(username='alice', password_hash=auth.hash_password('alice-password'))
        b = models.User(username='bobby', password_hash=auth.hash_password('bobby-password'))
        db.add_all([a, b]); db.commit()
        drawing = models.Drawing(name='private', filename='private.dxf', filepath=str(tmp_path / 'private.dxf'), owner_id=a.id)
        db.add(drawing); db.commit()
        assert access.owned_drawing(db, drawing.id, a).id == drawing.id
        with pytest.raises(HTTPException) as exc:
            access.owned_drawing(db, drawing.id, b)
        assert exc.value.status_code == 404
        demo_user = auth.get_demo_user(db)
        response = demo.reset_demo(db=db, user=demo_user)
        assert response['message']
        demo.reset_demo(db=db, user=demo_user)
        db.expire_all()
        assert db.get(models.Drawing, drawing.id).owner_id == a.id
        assert db.query(models.User).count() == 3
        assert db.query(models.Drawing).filter_by(owner_id=demo_user.id, is_demo_sample=True).count() == 1
        assert db.query(models.Drawing).filter_by(owner_id=a.id).count() == 1
        aid = a.id
    with Session(engine) as db:
        assert db.get(models.User, aid).username == 'alice'
    engine.dispose()


def test_legacy_ownership_upgrade_keeps_unclaimed_drawings_private(tmp_path):
    from app.schema_upgrade import upgrade_sqlite_boq_stale
    engine = create_engine('sqlite:///' + (tmp_path / 'legacy.db').as_posix())
    with engine.begin() as connection:
        connection.execute(text('CREATE TABLE drawings (id INTEGER PRIMARY KEY, name TEXT)'))
        connection.execute(text("INSERT INTO drawings VALUES (1, 'private legacy')"))
    upgrade_sqlite_boq_stale(engine)
    upgrade_sqlite_boq_stale(engine)
    with engine.connect() as connection:
        assert connection.execute(text('SELECT name, owner_id, is_demo_sample, viewer_preferences_json FROM drawings')).one() == ('private legacy', None, 0, None)
    engine.dispose()
