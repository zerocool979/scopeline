import os
import tempfile

import pyotp

_tmp = tempfile.mkdtemp(prefix="scopeline-test-")
os.environ.update({
    "SECRET_KEY": "x" * 48, "DATA_DIR": _tmp,
    # TEST_DATABASE_URL: jalankan suite pada PostgreSQL (mis. di CI) alih-alih SQLite
    "DATABASE_URL": os.environ.get("TEST_DATABASE_URL") or f"sqlite:///{_tmp}/test.db",
    "ADMIN_PASSWORD": "Admin-Password-123", "LOGIN_RATE_PER_MIN": "100000",
})

import pytest
from fastapi.testclient import TestClient

from app.database import SessionLocal
from app.main import app
from app.models import User
from app.security import encrypt_totp_secret

PW = "Password-Uji-12345"
MFA_SECRET = "JBSWY3DPEHPK3PXP"  # rahasia TOTP tes untuk lead & reviewer


@pytest.fixture(scope="session")
def client():
    with TestClient(app) as c:
        yield c


def login(client, username, password=PW, otp=None):
    r = client.post("/api/auth/login", json={"username": username, "password": password, "otp": otp})
    return r


def login_mfa(client, username, password=PW):
    otp = pyotp.TOTP(MFA_SECRET).now()
    return login(client, username, password, otp=otp)


def _enable_mfa(db, username):
    user = db.query(User).filter_by(username=username).first()
    if user and user.role in ("lead", "reviewer"):
        user.totp_secret = encrypt_totp_secret(MFA_SECRET)
        user.totp_enabled = True
        db.commit()


@pytest.fixture(scope="session")
def tokens(client):
    admin = login(client, "admin", "Admin-Password-123").json()["access_token"]
    h = {"Authorization": f"Bearer {admin}"}
    out = {"admin": h}
    for role in ("lead", "tester", "tester2", "reviewer", "writer"):
        r = client.post("/api/users", headers=h, json={
            "username": role, "full_name": role.title(), "password": PW,
            "role": "tester" if role == "tester2" else role})
        assert r.status_code == 201, r.text
        if role in ("lead", "reviewer"):
            db = SessionLocal()
            _enable_mfa(db, role)
            db.close()
            out[role] = {"Authorization": f"Bearer {login_mfa(client, role).json()['access_token']}"}
        else:
            out[role] = {"Authorization": f"Bearer {login(client, role).json()['access_token']}"}
    out["ids"] = {u["username"]: u["id"] for u in client.get("/api/users", headers=h).json()}
    return out


VEC = "CVSS:4.0/AV:N/AC:L/AT:N/PR:N/UI:N/VC:H/VI:H/VA:H/SC:H/SI:H/SA:N"


@pytest.fixture(scope="session")
def eng(client, tokens):
    """Engagement aktif dengan tester1 sebagai anggota; tester2 tidak ditugaskan."""
    lead = tokens["lead"]
    r = client.post("/api/engagements", headers=lead, json={
        "name": "Uji Fiktif ACME", "client": "PT ACME (fiktif)", "scope": "app.acme.example",
        "start_date": "2026-01-01", "end_date": "2030-12-31", "roe_text": "Hanya jam kerja."})
    assert r.status_code == 201
    eid = r.json()["id"]
    ids = tokens["ids"]
    client.put(f"/api/engagements/{eid}/members", headers=lead,
               json={"user_ids": [ids["tester"], ids["reviewer"], ids["writer"]],
                     "force": True, "override_reason": "test fixture overlap"})
    client.post(f"/api/engagements/{eid}/roe/approve", headers=lead)
    client.post(f"/api/engagements/{eid}/roe/approve", headers=tokens["reviewer"])
    r = client.post(f"/api/engagements/{eid}/status", headers=lead, json={"status": "active"})
    assert r.status_code == 200
    return eid


def mk_engagement(client, tokens, members=("tester", "reviewer", "writer"), name="Engagement Uji"):
    """Engagement aktif (RoE disetujui) dengan anggota yang diminta."""
    lead = tokens["lead"]
    eid = client.post("/api/engagements", headers=lead, json={
        "name": name, "client": "Klien Fiktif", "scope": "host.example", "start_date": "2026-01-01",
        "end_date": "2030-12-31", "roe_text": "RoE uji"}).json()["id"]
    client.put(f"/api/engagements/{eid}/members", headers=lead,
               json={"user_ids": [tokens["ids"][m] for m in members],
                     "force": True, "override_reason": "test fixture overlap"})
    assert client.post(f"/api/engagements/{eid}/roe/approve", headers=lead).status_code == 200
    assert client.post(f"/api/engagements/{eid}/roe/approve", headers=tokens["reviewer"]).status_code == 200
    assert client.post(f"/api/engagements/{eid}/status", headers=lead, json={"status": "active"}).status_code == 200
    return eid
