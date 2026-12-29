import hashlib
import secrets
import time
from collections import defaultdict
from datetime import timedelta

import pyotp
from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from .. import audit
from ..config import settings
from ..database import get_db
from ..deps import current_user, require_roles
from ..models import ApiToken, User, utcnow
from ..schemas import LoginIn, OtpIn, PasswordChange, PasswordIn, UserOut
from ..security import (
    DUMMY_HASH,
    create_token,
    decrypt_totp_secret,
    encrypt_totp_secret,
    hash_password,
    is_totp_secret_encrypted,
    verify_password,
)

router = APIRouter(prefix="/api/auth", tags=["auth"])
_hits: dict[str, list[float]] = defaultdict(list)


def _rate_limit(request: Request) -> None:
    ip = request.client.host if request.client else "?"
    now = time.time()
    recent = [t for t in _hits[ip] if now - t < 60]
    if len(recent) >= settings.login_rate_per_min:
        _hits[ip] = recent
        raise HTTPException(429, "Terlalu banyak percobaan. Coba lagi sebentar lagi.")
    recent.append(now)
    _hits[ip] = recent


@router.post("/login")
def login(data: LoginIn, request: Request, db: Session = Depends(get_db)):
    _rate_limit(request)
    now = utcnow()
    user = db.query(User).filter(User.username == data.username).first()
    if user is None:
        verify_password(DUMMY_HASH, data.password)  # samakan waktu respons
        audit.log(db, None, "login_failed", "user", detail="pengguna tidak dikenal", username=data.username)
        db.commit()
        raise HTTPException(401, "Kredensial tidak valid")
    if user.locked_until and user.locked_until > now:
        raise HTTPException(429, "Akun terkunci sementara karena terlalu banyak percobaan gagal")
    ok = user.is_active and verify_password(user.password_hash, data.password)
    if ok:
        # Enforcing MFA untuk Project Manager dan Engineer-Head Offensive Security
        if user.role in ("lead", "reviewer") and not user.totp_enabled:
            audit.log(db, user, "login_mfa_required", "user", user.id)
            db.commit()
            raise HTTPException(403, "MFA wajib diaktifkan untuk peran ini. Silakan atur kata sandi satu waktu (TOTP).")
        if user.totp_enabled:
            if not data.otp and user.role in ("lead", "reviewer"):
                raise HTTPException(403, "Kode MFA wajib untuk login peran ini")
            try:
                totp_secret = decrypt_totp_secret(user.totp_secret or "")
            except ValueError:
                totp_secret = None
            ok = bool(data.otp and totp_secret) and pyotp.TOTP(totp_secret).verify(data.otp, valid_window=1)
        # Migrate an existing plaintext MFA seed after its owner proves possession.
        if ok and user.totp_secret and not is_totp_secret_encrypted(user.totp_secret):
            user.totp_secret = encrypt_totp_secret(totp_secret)
    if not ok:
        user.failed_attempts += 1
        if user.failed_attempts >= settings.max_failed_logins:
            from datetime import timedelta
            user.locked_until = now + timedelta(minutes=settings.lock_minutes)
            user.failed_attempts = 0
        audit.log(db, user, "login_failed", "user", user.id)
        db.commit()
        raise HTTPException(401, "Kredensial tidak valid")
    user.failed_attempts = 0
    user.locked_until = None
    audit.log(db, user, "login", "user", user.id)
    db.commit()
    return {"access_token": create_token(user), "user": UserOut.model_validate(user).model_dump()}


@router.get("/me", response_model=UserOut)
def me(user: User = Depends(current_user)):
    return user


@router.post("/change-password")
def change_password(data: PasswordChange, user: User = Depends(current_user), db: Session = Depends(get_db)):
    if not verify_password(user.password_hash, data.current_password):
        raise HTTPException(400, "Kata sandi saat ini salah")
    user.password_hash = hash_password(data.new_password)
    user.token_version += 1
    audit.log(db, user, "password_changed", "user", user.id)
    db.commit()
    return {"detail": "Kata sandi diubah. Silakan masuk kembali."}


@router.post("/mfa/setup")
def mfa_setup(user: User = Depends(current_user), db: Session = Depends(get_db)):
    if user.totp_enabled:
        raise HTTPException(409, "MFA sudah aktif")
    secret = pyotp.random_base32()
    user.totp_secret = encrypt_totp_secret(secret)
    db.commit()
    uri = pyotp.TOTP(secret).provisioning_uri(name=user.username, issuer_name="SCOPELINE")
    # The plaintext seed is returned only once so the authenticator can be enrolled.
    return {"secret": secret, "uri": uri}


@router.post("/mfa/enable")
def mfa_enable(data: OtpIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    try:
        secret = decrypt_totp_secret(user.totp_secret or "")
    except ValueError:
        secret = None
    if not secret or not pyotp.TOTP(secret).verify(data.code, valid_window=1):
        raise HTTPException(400, "Kode tidak valid")
    user.totp_enabled = True
    audit.log(db, user, "mfa_enabled", "user", user.id)
    db.commit()
    return {"detail": "MFA diaktifkan"}


@router.post("/mfa/disable")
def mfa_disable(data: PasswordIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    if not verify_password(user.password_hash, data.password):
        raise HTTPException(400, "Kata sandi salah")
    if user.role in ("lead", "reviewer"):
        raise HTTPException(403, "Project Manager dan Engineer-Head tidak dapat menonaktifkan MFA")
    user.totp_enabled = False
    user.totp_secret = None
    audit.log(db, user, "mfa_disabled", "user", user.id)
    db.commit()
    return {"detail": "MFA dinonaktifkan"}


# ---------- Token API (service account, Tahap 10) ----------

class ApiTokenIn(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    username: str = Field(min_length=1, max_length=64)
    scopes: str = Field(default="read", max_length=500)
    expires_in_days: int | None = Field(default=None, ge=1, le=3650)


@router.post("/api-tokens", status_code=201)
def create_api_token(data: ApiTokenIn, db: Session = Depends(get_db),
                     user: User = Depends(require_roles("lead", "admin"))):
    """Buat token API untuk service account (akun pengguna yang sudah ada)."""
    target = db.query(User).filter(User.username == data.username).first()
    if not target:
        raise HTTPException(404, "Pengguna service account tidak ditemukan")
    raw = "sk_" + secrets.token_urlsafe(30)
    expires = utcnow() + timedelta(days=data.expires_in_days) if data.expires_in_days else None
    row = ApiToken(
        user_id=target.id, token_hash=hashlib.sha256(raw.encode()).hexdigest(),
        name=data.name.strip()[:120], scopes=data.scopes,
        created_by_id=user.id, expires_at=expires,
    )
    db.add(row)
    db.flush()
    audit.log(db, user, "api_token_created", "api_token", row.id,
              f"user:{target.username} name:{row.name}")
    db.commit()
    return {"id": row.id, "name": row.name, "user_id": target.id, "scopes": row.scopes,
            "expires_at": expires.isoformat() if expires else None, "token": raw}


@router.get("/api-tokens")
def list_api_tokens(db: Session = Depends(get_db),
                    user: User = Depends(require_roles("lead", "admin"))):
    rows = db.query(ApiToken).order_by(ApiToken.id.desc()).all()
    return [{
        "id": t.id, "name": t.name, "user_id": t.user_id, "scopes": t.scopes,
        "created_at": t.created_at.isoformat(),
        "expires_at": t.expires_at.isoformat() if t.expires_at else None,
        "revoked_at": t.revoked_at.isoformat() if t.revoked_at else None,
        "last_used_at": t.last_used_at.isoformat() if t.last_used_at else None,
    } for t in rows]


@router.delete("/api-tokens/{tid}", status_code=204)
def revoke_api_token(tid: int, db: Session = Depends(get_db),
                     user: User = Depends(require_roles("lead", "admin"))):
    t = db.get(ApiToken, tid)
    if not t:
        raise HTTPException(404, "Token API tidak ditemukan")
    t.revoked_at = utcnow()
    audit.log(db, user, "api_token_revoked", "api_token", t.id, t.name)
    db.commit()
    return None
