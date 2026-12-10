from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from pydantic import BaseModel, ConfigDict, Field
from app.database import get_db
from app.models.models import User
from app.services.auth import hash_password, verify_password, create_token, get_current_user, get_demo_user, unauthorized

router = APIRouter(prefix='/auth', tags=['auth'])


class Credentials(BaseModel):
    model_config = ConfigDict(extra='forbid')
    username: str = Field(min_length=3, max_length=64, pattern=r'^[a-zA-Z0-9_-]+$')
    password: str = Field(min_length=10, max_length=128)


def public_user(user):
    return {'id': user.id, 'username': user.username, 'is_demo': user.is_demo}


def token_response(user):
    return {'access_token': create_token(user.id), 'token_type': 'bearer', 'user': public_user(user)}


@router.post('/register', status_code=201)
def register(data: Credentials, db: Session = Depends(get_db)):
    username = data.username.lower()
    if username == 'demo' or db.query(User).filter_by(username=username).first():
        raise HTTPException(status_code=409, detail='Username unavailable')
    user = User(username=username, password_hash=hash_password(data.password), is_demo=False)
    db.add(user)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=409, detail='Username unavailable')
    return public_user(user)


@router.post('/login')
def login(data: Credentials, db: Session = Depends(get_db)):
    user = db.query(User).filter_by(username=data.username.lower()).first()
    if user is None or user.is_demo or not verify_password(data.password, user.password_hash):
        raise unauthorized()
    return token_response(user)


@router.post('/demo')
def demo_login(db: Session = Depends(get_db)):
    # This is an intentionally public, shared demonstration account.
    return token_response(get_demo_user(db))


@router.get('/me')
def me(user: User = Depends(get_current_user)):
    return public_user(user)
