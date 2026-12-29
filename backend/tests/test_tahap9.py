"""Tahap 9 (Fase 5) — Reporting & Client Portal.

Mencakup: token portal klien (viewer/guest reviewer), overview publik tanpa
akun, acknowledgement & risk acceptance, submission klien -> tiket inbox,
publish pipeline dengan checksum immutable, dan branding white-label.
"""
from conftest import mk_engagement

VEC = "CVSS:4.0/AV:N/AC:L/AT:N/PR:N/UI:N/VC:H/VI:H/VA:H/SC:H/SI:H/SA:N"


def _mk_finding(client, tokens, eid, title, **extra):
    payload = {"title": title, "description": "desc", "impact": "impact",
               "recommendation": "rekomendasi", "cvss_vector": VEC}
    payload.update(extra)
    r = client.post(f"/api/engagements/{eid}/findings", headers=tokens["tester"], json=payload)
    assert r.status_code == 201, r.text
    f = r.json()
    client.post(f"/api/findings/{f['id']}/review", headers=tokens["tester"], json={"action": "submit"})
    client.post(f"/api/findings/{f['id']}/review", headers=tokens["reviewer"], json={"action": "approve"})
    return client.get(f"/api/findings/{f['id']}", headers=tokens["tester"]).json()


def _approve_report(client, tokens, eid, kind="pretest"):
    assert client.post(f"/api/engagements/{eid}/reports/{kind}/approve",
                       headers=tokens["lead"]).status_code == 200
    assert client.post(f"/api/engagements/{eid}/reports/{kind}/approve",
                       headers=tokens["reviewer"]).status_code == 200


# ---------- Token portal ----------

def test_portal_token_lifecycle(client, tokens):
    eid = mk_engagement(client, tokens, name="Portal Token Eng")
    lead = tokens["lead"]

    r = client.post(f"/api/engagements/{eid}/portal-tokens", headers=lead, json={
        "label": "Klien ACME", "kind": "viewer", "expires_in_days": 30})
    assert r.status_code == 201, r.text
    tok = r.json()
    assert tok["token"] and len(tok["token"]) > 20
    assert tok["kind"] == "viewer"

    rows = client.get(f"/api/engagements/{eid}/portal-tokens", headers=lead).json()
    assert any(x["id"] == tok["id"] for x in rows)
    assert all(x["token"] is None for x in rows), "plaintext token tidak boleh terlihat di list"

    # tester tidak boleh mengelola token
    assert client.post(f"/api/engagements/{eid}/portal-tokens", headers=tokens["tester"],
                       json={"label": "x"}).status_code == 403

    # revoke lalu akses publik ditolak
    assert client.delete(f"/api/engagements/{eid}/portal-tokens/{tok['id']}",
                         headers=lead).status_code == 204
    assert client.get(f"/api/client-portal/{tok['token']}/overview").status_code == 404

    # token kedua dengan kedaluwarsa 0 hari tidak dibuat (validasi ge=1)
    assert client.post(f"/api/engagements/{eid}/portal-tokens", headers=lead,
                       json={"label": "x", "expires_in_days": 0}).status_code == 422


def test_portal_guest_reviewer_scope(client, tokens):
    eid = mk_engagement(client, tokens, name="Portal Guest Eng")
    f1 = _mk_finding(client, tokens, eid, "Guest Temuan 1")
    _mk_finding(client, tokens, eid, "Guest Temuan 2")

    r = client.post(f"/api/engagements/{eid}/portal-tokens", headers=tokens["lead"], json={
        "label": "Dev klien", "kind": "guest_reviewer", "finding_ids": [f1["id"]]})
    assert r.status_code == 201, r.text
    tok = r.json()

    out = client.get(f"/api/client-portal/{tok['token']}/overview").json()
    assert out["token_kind"] == "guest_reviewer"
    assert [f["id"] for f in out["findings"]] == [f1["id"]]

    # temuan di luar scope tidak terlihat
    other = client.get(f"/api/engagements/{eid}/findings", headers=tokens["tester"]).json()
    f2 = next(x for x in other if x["id"] != f1["id"])
    assert client.get(f"/api/client-portal/{tok['token']}/findings/{f2['id']}").status_code == 404
    assert client.get(f"/api/client-portal/{tok['token']}/findings/{f1['id']}").status_code == 200

    # finding_id di luar engagement ditolak saat pembuatan
    other_eid = mk_engagement(client, tokens, name="Portal Guest Eng Lain")
    of = _mk_finding(client, tokens, other_eid, "Temuan Eng Lain")
    r = client.post(f"/api/engagements/{eid}/portal-tokens", headers=tokens["lead"], json={
        "label": "x", "kind": "guest_reviewer", "finding_ids": [of["id"]]})
    assert r.status_code == 404


# ---------- Overview publik ----------

def test_portal_overview_public_data(client, tokens):
    eid = mk_engagement(client, tokens, name="Portal Publik Eng")
    f = _mk_finding(client, tokens, eid, "Publik Temuan")

    # PM mengisi branding white-label
    r = client.patch(f"/api/engagements/{eid}", headers=tokens["lead"], json={
        "brand_name": "ACME Security", "brand_color": "#0ea5e9"})
    assert r.status_code == 200

    r = client.post(f"/api/engagements/{eid}/portal-tokens", headers=tokens["lead"],
                    json={"label": "Portal klien"})
    tok = r.json()["token"]

    out = client.get(f"/api/client-portal/{tok}/overview").json()
    assert out["engagement"]["name"] == "Portal Publik Eng"
    assert out["engagement"]["brand_name"] == "ACME Security"
    assert out["summary"]["findings_total"] == 1
    pub = out["findings"][0]
    assert pub["code"].startswith("F-") and pub["title"] == "Publik Temuan"
    assert "evidence" not in pub, "bukti mentah tidak boleh lewat portal"

    # token salah -> 404
    assert client.get("/api/client-portal/token-salah/overview").status_code == 404


# ---------- Acknowledgement & risk acceptance ----------

def test_portal_acknowledge_and_risk_acceptance(client, tokens):
    eid = mk_engagement(client, tokens, name="Portal Ack Eng")
    f1 = _mk_finding(client, tokens, eid, "Ack Fix Temuan")
    f2 = _mk_finding(client, tokens, eid, "Ack Risk Temuan")
    tok = client.post(f"/api/engagements/{eid}/portal-tokens", headers=tokens["lead"],
                      json={"label": "Klien"}).json()["token"]

    # accept_risk tanpa valid_until ditolak
    r = client.post(f"/api/client-portal/{tok}/findings/{f2['id']}/acknowledge",
                    json={"decision": "accept_risk", "note": "ok"})
    assert r.status_code == 422

    r = client.post(f"/api/client-portal/{tok}/findings/{f2['id']}/acknowledge", json={
        "decision": "accept_risk", "note": "diterima sementara", "client_name": "PIC ACME",
        "valid_until": "2030-12-31"})
    assert r.status_code == 201, r.text

    r = client.post(f"/api/client-portal/{tok}/findings/{f1['id']}/acknowledge", json={
        "decision": "fix_planned", "note": "jadwal sprint depan", "client_name": "PIC ACME"})
    assert r.status_code == 201

    out = client.get(f"/api/client-portal/{tok}/overview").json()
    acks = {f["id"]: f["acknowledgments"] for f in out["findings"]}
    assert acks[f2["id"]][0]["decision"] == "accept_risk"
    assert acks[f2["id"]][0]["valid_until"] == "2030-12-31"
    assert acks[f1["id"]][0]["decision"] == "fix_planned"

    # PM melihat riwayat acknowledgement lewat detail temuan portal
    detail = client.get(f"/api/client-portal/{tok}/findings/{f1['id']}").json()
    assert detail["acknowledgments"][0]["client_name"] == "PIC ACME"

    # temuan yang belum approved tidak tersedia di portal
    draft = client.post(f"/api/engagements/{eid}/findings", headers=tokens["tester"], json={
        "title": "Belum disetujui", "cvss_vector": VEC}).json()
    assert client.get(f"/api/client-portal/{tok}/findings/{draft['id']}").status_code == 404


# ---------- Submission klien -> tiket inbox ----------

def test_portal_submission_creates_ticket(client, tokens):
    eid = mk_engagement(client, tokens, name="Portal Sub Eng")
    tok = client.post(f"/api/engagements/{eid}/portal-tokens", headers=tokens["lead"],
                      json={"label": "Klien"}).json()["token"]

    r = client.post(f"/api/client-portal/{tok}/submissions", json={
        "title": "Kapan hasil retest ronde 2?", "body": "Mohon info jadwal",
        "kind": "question"})
    assert r.status_code == 201, r.text
    sub = r.json()
    assert sub["ticket_id"]

    # tiket masuk ke daftar tiket engagement dengan tipe client_query
    tickets = client.get(f"/api/engagements/{eid}/tickets", headers=tokens["lead"]).json()
    assert any(t["id"] == sub["ticket_id"] and t["type"] == "client_query" for t in tickets)

    # PM memproses kiriman
    subs = client.get(f"/api/engagements/{eid}/submissions", headers=tokens["lead"]).json()
    assert subs[0]["status"] == "open"
    r = client.patch(f"/api/engagements/{eid}/submissions/{sub['submission_id']}",
                     headers=tokens["lead"], json={"status": "resolved"})
    assert r.status_code == 200 and r.json()["status"] == "resolved"

    # kind tidak valid ditolak
    r = client.post(f"/api/client-portal/{tok}/submissions", json={
        "title": "x", "kind": "salah"})
    assert r.status_code == 422

    # tester tidak mengelola status kiriman
    assert client.patch(f"/api/engagements/{eid}/submissions/{sub['submission_id']}",
                        headers=tokens["tester"], json={"status": "open"}).status_code == 403


# ---------- Publish pipeline: checksum immutable ----------

def test_report_publish_pipeline(client, tokens):
    eid = mk_engagement(client, tokens, name="Publish Eng")
    _mk_finding(client, tokens, eid, "Publish Temuan")

    # publish tanpa persetujuan ganda -> 409
    r = client.post(f"/api/engagements/{eid}/reports/pretest/publish", headers=tokens["lead"])
    assert r.status_code == 409

    _approve_report(client, tokens, eid)
    r = client.post(f"/api/engagements/{eid}/reports/pretest/publish", headers=tokens["lead"])
    assert r.status_code == 200, r.text
    pub = r.json()
    assert len(pub["checksum_sha256"]) == 64 and pub["fingerprint"]

    # idempoten: publish ulang data sama tidak menduplikasi arsip
    client.post(f"/api/engagements/{eid}/reports/pretest/publish", headers=tokens["reviewer"])
    rows = client.get(f"/api/engagements/{eid}/reports/published", headers=tokens["lead"]).json()
    assert len(rows) == 1 and rows[0]["checksum_sha256"] == pub["checksum_sha256"]

    # portal menampilkan laporan terpublikasi
    tok = client.post(f"/api/engagements/{eid}/portal-tokens", headers=tokens["lead"],
                      json={"label": "klien"}).json()["token"]
    out = client.get(f"/api/client-portal/{tok}/overview").json()
    assert len(out["published_reports"]) == 1
    assert out["published_reports"][0]["checksum_sha256"] == pub["checksum_sha256"]

    # konten berubah -> fingerprint baru butuh persetujuan ulang
    _mk_finding(client, tokens, eid, "Publish Temuan Baru")
    assert client.post(f"/api/engagements/{eid}/reports/pretest/publish",
                       headers=tokens["lead"]).status_code == 409
