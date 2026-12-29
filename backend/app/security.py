import base64
import hashlib
from datetime import UTC, datetime, timedelta

import jwt
import pyotp
from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError
from cryptography.fernet import Fernet, InvalidToken

from .config import settings

_ph = PasswordHasher()
_TOTP_PREFIX = "fernet:v1:"
# Derive a purpose-specific encryption key from the stable application secret.
_totp_key = base64.urlsafe_b64encode(
    hashlib.sha256(b"SCOPELINE:TOTP:v1:" + settings.secret_key.encode("utf-8")).digest()
)
_totp_cipher = Fernet(_totp_key)


def hash_password(password: str) -> str:
    return _ph.hash(password)


def verify_password(password_hash: str, password: str) -> bool:
    try:
        return _ph.verify(password_hash, password)
    except (VerificationError, InvalidHashError):
        return False


def encrypt_totp_secret(secret: str) -> str:
    """Encrypt an MFA seed before it is persisted in the user record."""
    token = _totp_cipher.encrypt(secret.encode("utf-8")).decode("ascii")
    return _TOTP_PREFIX + token


def decrypt_totp_secret(stored: str) -> str:
    """Read encrypted seeds and transparently support legacy plaintext seeds."""
    if not stored.startswith(_TOTP_PREFIX):
        return stored
    try:
        return _totp_cipher.decrypt(stored[len(_TOTP_PREFIX):].encode("ascii")).decode("utf-8")
    except (InvalidToken, UnicodeDecodeError) as exc:
        raise ValueError("MFA secret cannot be decrypted with the configured SECRET_KEY") from exc


def is_totp_secret_encrypted(stored: str) -> bool:
    return stored.startswith(_TOTP_PREFIX)


def encrypt_secret(secret: str) -> str:
    """Enkripsi rahasia umum (mis. webhook shared secret) dengan cipher aplikasi."""
    return encrypt_totp_secret(secret)


def decrypt_secret(stored: str) -> str:
    """Baca rahasia umum terenkripsi; kompatibel dengan nilai legacy plaintext."""
    return decrypt_totp_secret(stored)


DUMMY_HASH = hash_password("dummy-password-for-timing")


# ---------- Enkripsi evidence at-rest ----------
_ev_key = base64.urlsafe_b64encode(
    hashlib.sha256(b"SCOPELINE:EVIDENCE:v1:" + settings.secret_key.encode("utf-8")).digest()
)
_ev_cipher = Fernet(_ev_key)


def encrypt_evidence(data: bytes) -> bytes:
    """Enkripsi berkas bukti sebelum disimpan (DB blob atau berkas disk)."""
    return _ev_cipher.encrypt(data)


def decrypt_evidence(token: bytes) -> bytes:
    """Dekripsi berkas bukti saat diunduh."""
    return _ev_cipher.decrypt(token)


def generate_totp_secret() -> str:
    """Hasilkan seed TOTP baru (base32) untuk enroll MFA."""
    return pyotp.random_base32()


def create_token(user) -> str:
    exp = datetime.now(UTC) + timedelta(minutes=settings.token_minutes)
    return jwt.encode({"sub": str(user.id), "tv": user.token_version, "exp": exp},
                      settings.secret_key, algorithm="HS256")


def decode_token(token: str) -> dict:
    return jwt.decode(token, settings.secret_key, algorithms=["HS256"])
