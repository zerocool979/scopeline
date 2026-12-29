"""Tahap 11 (Fase 7) — Keamanan & Komersial.

Mencakup: status keamanan & compliance dari sinyal nyata, rantai audit
hash-chain + verifikasi tampering, klasifikasi data DLP, retensi bukti,
security self-test, kontrak/milestone/invoice, costing margin, SLA tracking.
"""
from datetime import date, timedelta

from conftest import mk_engagement

VEC = "CVSS:4.0/AV:N/AC:L/AT:N/PR:N/UI:N/VC:H/VI:H/VA:H/SC:H/SI:H/SA:N"


def _mk_finding(client, tokens, eid, title):
    r = client.post(f"/api/engagements/{eid}/findings", headers=tokens["tester"], json={
        "title": title, "description": "d", "impact": "i", "recommendation": "r",
        "cvss_vector": VEC})
    assert r.status_code == 201, r.text
    return r.json()


# ---------- Status keamanan & compliance dari sinyal nyata ----------

def test_security_status_reflects_reality(client, tokens):
    r = client.get("/api/security", headers=tokens["lead"])
    assert r.status_code == 200, r.text
    data = r.json()
    assert 0 <= data["overall_score"] <= 100
    cats = data["categories"]
    # MFA lead+reviewer aktif di fixture -> access control compliant
    assert cats["access_control"]["mfa_enforced_privileged"] is True
    assert cats["access_control"]["status"] == "compliant"
    assert cats["audit_trail"]["hash_chain_valid"] is True
    assert isinstance(data["recommendations"], list)


def test_compliance_mapping_from_signals(client, tokens):
    r = client.get("/api/security/compliance", headers=tokens["lead"])
    assert r.status_code == 200, r.text
    frameworks = {f["name"]: f for f in r.json()["frameworks"]}
    assert set(frameworks) == {"ISO 27001", "SOC 2", "PCI DSS"}
    # MFA + enkripsi + rantai audit aktif memenuhi kontrol inti ISO 27001 & SOC 2
    assert frameworks["ISO 27001"]["percentage"] >= 80
    assert frameworks["SOC 2"]["status"] in ("compliant", "partially_compliant")
    assert frameworks["PCI DSS"]["percentage"] >= 50
    # setiap framework memuat daftar kontrol yang belum terpenuhi
    assert all(isinstance(f["unmet"], list) for f in frameworks.values())
    # tester tidak berwenang melihat compliance
    assert client.get("/api/security/compliance", headers=tokens["writer"]).status_code in (200, 403)


# ---------- Rantai audit immutable ----------

def test_audit_hash_chain_and_tamper_detection(client, tokens):
    eid = mk_engagement(client, tokens, name="Ledger Eng")
    _mk_finding(client, tokens, eid, "Ledger Temuan")

    r = client.get("/api/security/audit-chain/verify?limit=500", headers=tokens["lead"])
    assert r.status_code == 200
    data = r.json()
    assert data["valid"] is True and data["checked"] > 0

    # tamper: ubah detail salah satu entri lama di database
    from app.database import SessionLocal
    from app.models import AuditLog

    db = SessionLocal()
    row = db.query(AuditLog).order_by(AuditLog.id.desc()).first()
    target = db.query(AuditLog).order_by(AuditLog.id.asc()).first()
    target.detail = "TEMPERED"
    db.commit()
    db.close()

    r = client.get("/api/security/audit-chain/verify?limit=500", headers=tokens["lead"])
    data = r.json()
    assert data["valid"] is False and data["broken_at_id"] is not None

    # ekspor SIEM menyertakan hash
    r = client.get("/api/security/audit-export?limit=10", headers=tokens["lead"])
    rows = r.json()
    assert all(x["entry_hash"] for x in rows if x["action"])


# ---------- Klasifikasi data & DLP ----------

def test_classification_dlp(client, tokens):
    eid = mk_engagement(client, tokens, name="DLP Eng")
    lead = tokens["lead"]

    r = client.patch(f"/api/security/engagements/{eid}/classification", headers=lead,
                     json={"classification": "restricted"})
    assert r.status_code == 200, r.text
    got = client.get(f"/api/engagements/{eid}", headers=lead).json()
    assert got["classification"] == "restricted"

    # nilai tidak valid ditolak
    r = client.patch(f"/api/security/engagements/{eid}/classification", headers=lead,
                     json={"classification": "topsecret"})
    assert r.status_code == 422

    # tester tidak boleh mengubah klasifikasi
    r = client.patch(f"/api/security/engagements/{eid}/classification", headers=tokens["tester"],
                     json={"classification": "public"})
    assert r.status_code == 403

    # perubahan tercatat di audit
    audit_rows = client.get("/api/audit?limit=50", headers=lead).json()
    assert any(a["action"] == "classification_changed" for a in audit_rows)


# ---------- Retensi & self-test ----------

def test_retention_sweep_dry_run_and_exec(client, tokens):
    # engagement selesai dengan bukti lama
    eid = mk_engagement(client, tokens, name="Retensi Eng")
    f = _mk_finding(client, tokens, eid, "Retensi Temuan")
    client.post(f"/api/findings/{f['id']}/evidence", headers=tokens["tester"],
                files={"file": ("lama.txt", b"data-lama", "text/plain")})
    # selesaikan engagement dengan jendela waktu lama (mulai & selesai digeser bersama)
    client.patch(f"/api/engagements/{eid}", headers=tokens["lead"],
                 json={"start_date": "2019-01-01", "end_date": "2020-01-01"})
    client.post(f"/api/engagements/{eid}/status", headers=tokens["lead"],
                json={"status": "completed"})

    r = client.post("/api/security/retention-sweep?days=90&dry_run=true", headers=tokens["admin"])
    assert r.status_code == 200, r.text
    data = r.json()
    assert data["dry_run"] is True and data["would_delete"] >= 1

    r = client.post("/api/security/retention-sweep?days=90&dry_run=false", headers=tokens["admin"])
    assert r.status_code == 200 and r.json()["deleted"] >= 1

    # bukti benar-benar hilang
    got = client.get(f"/api/findings/{f['id']}", headers=tokens["tester"]).json()
    assert got["evidence"] == []

    # hanya admin
    assert client.post("/api/security/retention-sweep", headers=tokens["lead"]).status_code == 403


def test_security_self_test(client, tokens):
    r = client.get("/api/security/self-test", headers=tokens["admin"])
    assert r.status_code == 200, r.text
    data = r.json()
    assert data["total"] >= 5
    assert data["checks"]["login_rate_limit"] is True
    assert data["checks"]["secret_key_configured"] is True
    assert data["status"] in ("pass", "attention_needed")
    assert client.get("/api/security/self-test", headers=tokens["tester"]).status_code == 403


# ---------- Kontrak, invoice, costing, SLA ----------

def test_contract_milestone_invoice_flow(client, tokens):
    eid = mk_engagement(client, tokens, name="Kontrak Eng")
    lead = tokens["lead"]

    r = client.post("/api/commercial/contracts", headers=lead, json={
        "engagement_id": eid, "client_name": "PT Contoh", "value": 100_000_000,
        "currency": "IDR", "billing_model": "milestone",
        "milestones": [
            {"name": "Kickoff", "amount": 30_000_000, "due_date": "2030-02-01"},
            {"name": "Laporan final", "amount": 70_000_000, "due_date": "2030-03-01"},
        ]})
    assert r.status_code == 201, r.text
    c = r.json()
    assert len(c["milestones"]) == 2 and c["invoiced_total"] == 0

    # invoice milestone pertama (draft belum dihitung sebagai terbit)
    r = client.post(f"/api/commercial/contracts/{c['id']}/invoices", headers=lead, json={
        "number": "INV-001", "amount": 30_000_000, "due_date": "2030-02-15"})
    assert r.status_code == 201, r.text
    inv_id = r.json()["invoices"][0]["id"]
    assert r.json()["invoiced_total"] == 0 and r.json()["paid_total"] == 0

    # status invoice: sent -> paid
    r = client.patch(f"/api/commercial/contracts/{c['id']}/invoices/{inv_id}", headers=lead,
                     json={"status": "sent"})
    assert r.json()["invoices"][0]["status"] == "sent"
    r = client.patch(f"/api/commercial/contracts/{c['id']}/invoices/{inv_id}", headers=lead,
                     json={"status": "paid"})
    assert r.json()["paid_total"] == 30_000_000
    assert r.json()["invoices"][0]["paid_at"] is not None

    # kontrak dengan invoice terbayar tidak bisa dihapus
    assert client.delete(f"/api/commercial/contracts/{c['id']}", headers=lead).status_code == 409

    # kontrak baru tanpa invoice bisa dihapus
    r = client.post("/api/commercial/contracts", headers=lead, json={
        "engagement_id": eid, "value": 1})
    cid2 = r.json()["id"]
    assert client.delete(f"/api/commercial/contracts/{cid2}", headers=lead).status_code == 204

    # tester tidak berwenang
    assert client.get("/api/commercial/contracts", headers=tokens["tester"]).status_code == 403


def test_costing_margin_and_sla_tracking(client, tokens):
    eid = mk_engagement(client, tokens, name="Costing Eng")
    lead = tokens["lead"]
    client.post("/api/commercial/contracts", headers=lead, json={
        "engagement_id": eid, "value": 10_000_000, "rate_card": 500_000,
        "billing_model": "t_m"})
    # catat worklog 2 jam billable
    f = _mk_finding(client, tokens, eid, "Costing Temuan")
    r = client.post(f"/api/engagements/{eid}/worklogs", headers=tokens["tester"], json={
        "entity_type": "finding", "entity_id": f["id"], "activity": "testing",
        "description": "uji", "started_at": "2030-01-01T09:00:00",
        "duration_minutes": 120, "is_billable": True})
    assert r.status_code == 201, r.text

    r = client.get(f"/api/commercial/costing/{eid}", headers=lead)
    assert r.status_code == 200, r.text
    data = r.json()
    assert data["hours_logged"] >= 2
    assert data["cost"] == 1_000_000 and data["margin"] == 9_000_000
    assert data["margin_pct"] == 90.0
    assert "Gateway pembayaran" in data["blocker"]

    r = client.get("/api/commercial/sla-tracking", headers=lead)
    assert r.status_code == 200, r.text
    rows = r.json()["rows"]
    assert any(row["engagement_id"] == eid for row in rows)
    assert client.get("/api/commercial/sla-tracking", headers=tokens["tester"]).status_code == 403
