"""Tahap 12 (Fase 8) — Platform & Skala.

Mencakup: health/readiness/metrics nyata, feature flags, tenants + penugasan,
backup SQLite ber-checksum + restore drill, dan status platform.
"""
import hashlib

from conftest import mk_engagement


def test_health_ready_and_metrics(client, tokens):
    r = client.get("/api/platform/health")
    assert r.status_code == 200 and r.json()["status"] == "ok"

    r = client.get("/api/platform/ready")
    assert r.status_code == 200
    data = r.json()
    assert data["checks"]["database"] == "ok"

    r = client.get("/api/platform/metrics", headers=tokens["lead"])
    assert r.status_code == 200
    body = r.text
    assert "scopeline_engagements_total" in body
    assert "scopeline_findings_total" in body
    assert "scopeline_evidence_bytes" in body
    # metrik butuh login
    assert client.get("/api/platform/metrics").status_code == 401


def test_platform_status_real(client, tokens):
    r = client.get("/api/platform", headers=tokens["lead"])
    assert r.status_code == 200, r.text
    data = r.json()
    assert data["db_backend"] in ("sqlite", "postgresql")
    assert data["multi_tenancy"]["mode"] == "shared-schema-tenant-id"
    assert isinstance(data["feature_flags"], dict)
    assert data["backup"]["records"] == 0
    assert "live_collab" in data["feature_flags"]


def test_feature_flags_crud(client, tokens):
    lead = tokens["lead"]
    r = client.put("/api/platform/feature-flags/live_collab", headers=lead,
                   json={"enabled": True, "description": "uji flag"})
    assert r.status_code == 200 and r.json()["enabled"] is True

    flags = client.get("/api/platform/feature-flags", headers=lead).json()
    assert any(f["key"] == "live_collab" and f["enabled"] for f in flags)

    status = client.get("/api/platform", headers=lead).json()
    assert status["feature_flags"]["live_collab"] is True

    # tester tidak boleh mengubah flag
    assert client.put("/api/platform/feature-flags/live_collab", headers=tokens["tester"],
                      json={"enabled": False}).status_code == 403

    client.put("/api/platform/feature-flags/live_collab", headers=lead,
               json={"enabled": False})
    assert client.get("/api/platform", headers=lead).json()["feature_flags"]["live_collab"] is False


def test_tenants_and_assignment(client, tokens):
    admin = tokens["admin"]
    eid = mk_engagement(client, tokens, name="Tenant Eng")

    r = client.post("/api/platform/tenants", headers=admin,
                    json={"name": "PT Satu", "slug": "pt-satu"})
    assert r.status_code == 201, r.text
    r = client.post("/api/platform/tenants", headers=admin,
                    json={"name": "PT Satu lagi", "slug": "pt-satu"})
    assert r.status_code == 409, "slug unik"

    # slug tidak valid ditolak
    assert client.post("/api/platform/tenants", headers=admin,
                       json={"name": "x", "slug": "sl!!ug"}).status_code == 422

    rows = client.get("/api/platform/tenants", headers=admin).json()
    assert rows[0]["slug"] == "pt-satu"

    # tugaskan tenant ke engagement
    r = client.put(f"/api/platform/engagements/{eid}/tenant", headers=tokens["lead"],
                   json={"slug": "pt-satu"})
    assert r.status_code == 200 and r.json()["tenant_id"] == rows[0]["id"]

    # eng_out menampilkan tenant? (assignment tersimpan di DB)
    from app.database import SessionLocal
    from app.models import Engagement

    db = SessionLocal()
    assert db.get(Engagement, eid).tenant_id == rows[0]["id"]
    db.close()

    # hapus penugasan
    r = client.put(f"/api/platform/engagements/{eid}/tenant", headers=tokens["lead"],
                   json={"slug": "none"})
    assert r.status_code == 200 and r.json()["tenant_id"] is None

    # tester tidak boleh melihat daftar tenant
    assert client.get("/api/platform/tenants", headers=tokens["tester"]).status_code == 403


def test_backup_create_verify_and_list(client, tokens):
    admin = tokens["admin"]
    r = client.post("/api/platform/backups", headers=admin)
    assert r.status_code == 201, r.text
    backup = r.json()
    assert len(backup["checksum_sha256"]) == 64 and backup["size_bytes"] > 0

    rows = client.get("/api/platform/backups", headers=admin).json()
    assert any(x["id"] == backup["id"] for x in rows)

    # restore drill: checksum cocok + SQLite terbaca
    r = client.post(f"/api/platform/backups/{backup['id']}/verify", headers=admin)
    assert r.status_code == 200
    data = r.json()
    assert data["status"] == "restorable" and data["tables"] >= 10

    # tamper: ubah berkas -> checksum mismatch
    from pathlib import Path

    p = Path(backup["path"])
    original = p.read_bytes()
    p.write_bytes(original + b"tampered")
    r = client.post(f"/api/platform/backups/{backup['id']}/verify", headers=admin)
    assert r.json()["status"] == "checksum_mismatch"
    p.write_bytes(original)

    # hanya admin
    assert client.post("/api/platform/backups", headers=tokens["lead"]).status_code == 403
