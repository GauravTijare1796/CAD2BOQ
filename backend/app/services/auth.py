"""Password hashing, signed tokens and authenticated request identity."""
from datetime import datetime, timedelta, timezone
import secrets
import jwt
from argon2 import PasswordHasher
from argon2.exceptions import VerificationError, InvalidHashError
from fastapi import Depends, HTTPException
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from app.config import settings
from app.database import get_db
from app.models.models import User

_hasher = PasswordHasher()
_bearer = HTTPBearer(auto_error=False)


def unauthorized():
    return HTTPException(status_code=401, detail='Invalid or expired credentials', headers={'WWW-Authenticate': 'Bearer'})


def hash_password(password):
    return _hasher.hash(password)


def verify_password(password, hashed):
    try:
        return _hasher.verify(hashed, password)
    except (VerificationError, InvalidHashError):
        return False


def create_token(user_id, *, expires=None):
    now = datetime.now(timezone.utc)
    return jwt.encode({'sub': str(user_id), 'iat': now,
                       'exp': now + (expires if expires is not None else timedelta(minutes=settings.TOKEN_EXPIRE_MINUTES)),
                       'iss': 'cad2boq', 'aud': 'cad2boq-web'}, settings.SECRET_KEY, algorithm='HS256')


def decode_token(token):
    try:
        payload = jwt.decode(token, settings.SECRET_KEY, algorithms=['HS256'],
                             issuer='cad2boq', audience='cad2boq-web',
                             options={'require': ['sub', 'iat', 'exp', 'iss', 'aud']})
        uid = int(payload['sub'])
        if uid < 1:
            raise ValueError('Invalid subject')
        return uid
    except (jwt.InvalidTokenError, ValueError, TypeError):
        raise unauthorized()


def get_current_user(credentials: HTTPAuthorizationCredentials = Depends(_bearer), db: Session = Depends(get_db)):
    if credentials is None or credentials.scheme.lower() != 'bearer':
        raise unauthorized()
    user = db.get(User, decode_token(credentials.credentials))
    if user is None:
        raise unauthorized()
    return user


def get_demo_user(db):
    user = db.query(User).filter_by(username='demo').first()
    if user is None:
        user = User(username='demo', password_hash=hash_password(secrets.token_urlsafe(48)), is_demo=True)
        db.add(user)
        try:
            db.commit()
        except IntegrityError:
            db.rollback()
            user = db.query(User).filter_by(username='demo').one()
    if not user.is_demo:
        raise HTTPException(status_code=409, detail='Reserved demo identity unavailable')
    return user
