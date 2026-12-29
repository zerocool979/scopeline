import hashlib

import jwt
from fastapi import Depends, HTTPException, Query
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from .database import SessionLocal, get_db
from .models import ApiToken, Engagement, User, utcnow
from .security import decode_token

bearer = HTTPBearer(auto_error=False)

# Role names follow the five actors in the approved system analysis.
ADMIN = ("admin",)
STAFF = ("lead",)                 # Project Manager only
REVIEWERS = ("reviewer",)         # Engineer-Head Offensive Security
WRITERS = ("tester",)             # Engineer-Red Team: findings, evidence, retest
TEXT_EDITORS = ("tester", "writer")
AUTHORS = TEXT_EDITORS
TEMPLATE_ROLES = ("writer",)      # Engineer-Lead Technical Writer
NOTE_ROLES = ("lead", "tester", "reviewer")
AUDIT_ROLES = ("admin", "lead")

API_TOKEN_PREFIX = "sk_"


def _hash_api_token(raw: str) -> str:
    return hashlib.sha256(raw.encode()).hexdigest()


def _user_from_api_token(db: Session, raw: str) -> User:
    row = db.query(ApiToken).filter(ApiToken.token_hash == _hash_api_token(raw)).first()
    if not row or row.revoked_at is not None:
        raise HTTPException(401, "Token API tidak valid")
    if row.expires_at is not None and row.expires_at <= utcnow():
        raise HTTPException(401, "Token API kedaluwarsa")
    user = db.get(User, row.user_id)
    if not user or not user.is_active:
        raise HTTPException(401, "Pemilik token API tidak aktif")
    row.last_used_at = utcnow()
    db.commit()
    return user


def _user_from_token(db: Session, raw: str) -> User:
    if raw.startswith(API_TOKEN_PREFIX):
        return _user_from_api_token(db, raw)
    try:
        payload = decode_token(raw)
        user = db.get(User, int(payload["sub"]))
    except (jwt.PyJWTError, KeyError, ValueError):
        raise HTTPException(401, "Token tidak valid")
    if not user or not user.is_active or payload.get("tv") != user.token_version:
        raise HTTPException(401, "Sesi tidak valid")
    return user


def current_user(creds: HTTPAuthorizationCredentials | None = Depends(bearer),
                 db: Session = Depends(get_db)) -> User:
    if not creds:
        raise HTTPException(401, "Belum masuk")
    return _user_from_token(db, creds.credentials)


def realtime_user(creds: HTTPAuthorizationCredentials | None = Depends(bearer),
                  token: str | None = Query(None)) -> User:
    """Auth untuk SSE: EventSource tidak bisa mengirim header, jadi token boleh lewat query."""
    raw = creds.credentials if creds else (token or "")
    if not raw:
        raise HTTPException(401, "Belum masuk")
    with SessionLocal() as db:
        return _user_from_token(db, raw)


def require_roles(*roles: str):
    def dep(user: User = Depends(current_user)) -> User:
        if user.role not in roles:
            raise HTTPException(403, "Anda tidak memiliki izin untuk tindakan ini")
        return user
    return dep


def load_engagement(db: Session, user: User, eid: int) -> Engagement:
    """PM dapat melihat seluruh engagement; role operasional hanya yang ditugaskan."""
    e = db.get(Engagement, eid)
    if not e or not (user.role == "lead" or any(m.id == user.id for m in e.members)):
        raise HTTPException(404, "Engagement tidak ditemukan")
    return e


def accessible_engagements(db: Session, user: User) -> list[Engagement]:
    rows = db.query(Engagement).order_by(Engagement.id.desc()).all()
    if user.role == "lead":
        return rows
    return [e for e in rows if any(m.id == user.id for m in e.members)]
