"""Tahap 7 (Fase 3) — Finding & Evidence pendalaman.

Mencakup: templat berversi + mapping standar, breakdown CVSS + skor kustom,
PoC terstruktur, status false positive/accepted risk, override severity
empat-mata + kedaluwarsa, duplicate/merge/split, relation graph, dan
evidence vault (checksum/scan/retensi/log).
"""
import hashlib

from conftest import mk_engagement

VEC = "CVSS:4.0/AV:N/AC:L/AT:N/PR:N/UI:N/VC:H/VI:H/VA:H/SC:H/SI:H/SA:N"
PNG = (b"\x89PNG\r\n\x1a\n" + b"\x00" * 40)


def _mk_finding(client, tokens, eid, title="Temuan Uji Fase 3", **extra):
    payload = {"title": title, "description": "desc", "impact": "impact",
               "recommendation": "rekomendasi", "cvss_vector": VEC}
    payload.update(extra)
    r = client.post(f"/api/engagements/{eid}/findings", headers=tokens["tester"], json=payload)
    assert r.status_code == 201, r.text
    return r.json()


def _upload_evidence(client, tokens, fid):
    r = client.post(f"/api/findings/{fid}/evidence", headers=tokens["tester"],
                    files={"file": ("bukti.png", PNG, "image/png")})
    assert r.status_code == 201, r.text
    return r.json()["evidence"][-1]


# ---------- Template library berversi + mapping standar ----------

def test_template_versioning_and_standard_mapping(client, tokens):
    h = tokens["lead"]
    r = client.post("/api/finding-templates", headers=h, json={
        "title": "SQL Injection", "description": "d", "impact": "i",
        "recommendation": "r", "cvss_vector": VEC,
        "standard": "OWASP", "standard_ref": "A03:2021", "category": "injection"})
    assert r.status_code == 201, r.text
    tid = r.json()["id"]

    latest = client.get("/api/finding-templates", headers=h).json()
    assert any(t["id"] == tid and t["version"] == 1 and t["is_latest"] for t in latest)

    r = client.post(f"/api/finding-templates/{tid}/new-version", headers=h)
    assert r.status_code == 201, r.text
    v2 = r.json()
    assert v2["version"] == 2 and v2["is_latest"] and v2["family_id"] == tid

    latest = client.get("/api/finding-templates", headers=h).json()
    assert [t["id"] for t in latest if t["id"] == tid] == []
    assert any(t["id"] == v2["id"] and t["version"] == 2 for t in latest)

    versions = client.get(f"/api/finding-templates/{tid}/versions", headers=h).json()
    assert [v["version"] for v in versions] == [1, 2]
    all_rows = client.get("/api/finding-templates?include_versions=true", headers=h).json()
    assert {t["version"] for t in all_rows if t["family_id"] == tid or t["id"] == tid} == {1, 2}

    # hapus versi terbaru -> v1 kembali menjadi latest
    assert client.delete(f"/api/finding-templates/{v2['id']}", headers=h).status_code == 204
    latest = client.get("/api/finding-templates", headers=h).json()
    assert any(t["id"] == tid and t["is_latest"] for t in latest)


def test_template_cvss_validation(client, tokens):
    r = client.post("/api/finding-templates", headers=tokens["lead"], json={
        "title": "Rusak", "cvss_vector": "CVSS:4.0/AV:Z"})
    assert r.status_code == 422


# ---------- CVSS breakdown + skor kustom ----------

def test_cvss_calc_breakdown_components(client, tokens):
    r = client.post("/api/cvss/calc", headers=tokens["tester"], json={
        "vector": VEC + "/E:A/CR:H/MAV:L"})
    assert r.status_code == 200, r.text
    out = r.json()
    assert out["vector"] == VEC + "/E:A/CR:H/MAV:L"
    for comp in ("base", "threat", "environmental"):
        assert comp in out and "score" in out[comp] and "vector" in out[comp]
    # metrik tambahan menaikkan komponen threat/environmental
    assert out["threat"]["score"] >= out["base"]["score"] - 0.1
    assert client.post("/api/cvss/calc", headers=tokens["tester"],
                       json={"vector": "CVSS:4.0/AV:Z"}).status_code == 422


def test_finding_custom_score_and_writer_restriction(client, tokens):
    eid = mk_engagement(client, tokens, name="Custom Score Eng")
    f = _mk_finding(client, tokens, eid)
    fid = f["id"]

    r = client.patch(f"/api/findings/{fid}", headers=tokens["tester"],
                     json={"cvss_custom_score": 8.5, "cvss_custom_note": "skor klien"})
    assert r.status_code == 200, r.text
    got = client.get(f"/api/findings/{fid}", headers=tokens["tester"]).json()
    assert got["cvss_custom_score"] == 8.5 and got["cvss_custom_note"] == "skor klien"
    assert got["cvss_breakdown"] is not None and got["cvss_breakdown"]["score"] == got["cvss_score"]

    # skor kustom dapat dikosongkan kembali
    r = client.patch(f"/api/findings/{fid}", headers=tokens["tester"],
                     json={"cvss_custom_score": None, "cvss_custom_note": ""})
    assert r.status_code == 200
    got = client.get(f"/api/findings/{fid}", headers=tokens["tester"]).json()
    assert got["cvss_custom_score"] is None

    # writer hanya boleh mengubah teks
    r = client.patch(f"/api/findings/{fid}", headers=tokens["writer"],
                     json={"cvss_custom_score": 3.0})
    assert r.status_code == 403

    # skor di luar rentang ditolak
    r = client.patch(f"/api/findings/{fid}", headers=tokens["tester"],
                     json={"cvss_custom_score": 11.0})
    assert r.status_code == 422


# ---------- PoC terstruktur ----------

def test_poc_structured_fields_roundtrip_and_review_reset(client, tokens):
    eid = mk_engagement(client, tokens, name="PoC Struct Eng")
    f = _mk_finding(client, tokens, eid, title="PoC Temuan", poc_steps="1. Buka /admin\n2. Eksploitasi",
                    poc_request="GET /admin HTTP/1.1", poc_response="HTTP/1.1 200 OK",
                    poc_screenshot="/api/evidence/1/preview")
    got = f
    assert got["poc_steps"].startswith("1. Buka")
    assert got["poc_request"] == "GET /admin HTTP/1.1"
    assert got["poc_response"] == "HTTP/1.1 200 OK"
    assert got["poc_screenshot"] == "/api/evidence/1/preview"

    # review disetujui lalu PoC berubah -> kembali draft
    client.post(f"/api/findings/{f['id']}/review", headers=tokens["reviewer"], json={"action": "approve"})
    r = client.patch(f"/api/findings/{f['id']}", headers=tokens["tester"],
                     json={"poc_steps": "langkah baru"})
    assert r.status_code == 200
    got = client.get(f"/api/findings/{f['id']}", headers=tokens["tester"]).json()
    assert got["poc_steps"] == "langkah baru"
    assert got["review_status"] == "draft"

    # writer tidak boleh mengubah PoC
    r = client.patch(f"/api/findings/{f['id']}", headers=tokens["writer"],
                     json={"poc_steps": "upaya writer"})
    assert r.status_code == 403


# ---------- Status false positive / accepted risk ----------

def test_finding_status_false_positive_and_accepted_risk(client, tokens):
    eid = mk_engagement(client, tokens, name="Status Alasan Eng")
    f1 = _mk_finding(client, tokens, eid, title="FP Temuan")
    f2 = _mk_finding(client, tokens, eid, title="Risiko Temuan")
    tester = tokens["tester"]

    r = client.post(f"/api/findings/{f1['id']}/status", headers=tester,
                    json={"status": "false_positive"})
    assert r.status_code == 422  # alasan wajib

    r = client.post(f"/api/findings/{f1['id']}/status", headers=tester,
                    json={"status": "false_positive", "reason": "input tidak terjangkau"})
    assert r.status_code == 200
    got = r.json()
    assert got["status"] == "false_positive" and "input tidak terjangkau" in got["status_reason"]

    r = client.post(f"/api/findings/{f2['id']}/status", headers=tester,
                    json={"status": "accepted_risk", "reason": "klien terima"})
    assert r.status_code == 422  # tanggal wajib
    r = client.post(f"/api/findings/{f2['id']}/status", headers=tester,
                    json={"status": "accepted_risk", "reason": "klien terima",
                          "risk_accepted_until": "2000-01-01"})
    assert r.status_code == 422  # tidak boleh di masa lalu
    r = client.post(f"/api/findings/{f2['id']}/status", headers=tester,
                    json={"status": "accepted_risk", "reason": "klien terima",
                          "risk_accepted_until": "2030-06-30"})
    assert r.status_code == 200
    got = r.json()
    assert got["status"] == "accepted_risk" and got["risk_accepted_until"] == "2030-06-30"

    # kembali open membersihkan alasan dan tanggal
    r = client.post(f"/api/findings/{f2['id']}/status", headers=tester,
                    json={"status": "open"})
    got = r.json()
    assert got["status"] == "open" and got["status_reason"] == "" and got["risk_accepted_until"] is None


# ---------- Severity override: empat mata, tolak, kedaluwarsa ----------

def test_severity_override_review_workflow(client, tokens):
    eid = mk_engagement(client, tokens, name="Override Review Eng")
    f = _mk_finding(client, tokens, eid, title="Override Temuan")
    fid = f["id"]
    lead, reviewer = tokens["lead"], tokens["reviewer"]

    r = client.post(f"/api/engagements/{eid}/severity-overrides", headers=lead, json={
        "finding_id": fid, "overridden_severity": "low", "reason": "dampak terbatas"})
    assert r.status_code == 201, r.text
    sid = r.json()["id"]
    assert r.json()["status"] == "pending"

    # pending belum mengubah severity
    assert client.get(f"/api/findings/{fid}", headers=lead).json()["severity"] == f["severity"]

    # empat mata: pembuat tidak boleh menyetujui sendiri
    r = client.post(f"/api/engagements/{eid}/severity-overrides/{sid}/review",
                    headers=lead, json={"action": "approve", "note": "self"})
    assert r.status_code == 403

    # peninjau lain menyetujui
    r = client.post(f"/api/engagements/{eid}/severity-overrides/{sid}/review",
                    headers=reviewer, json={"action": "approve", "note": "setuju"})
    assert r.status_code == 200, r.text
    assert r.json()["status"] == "approved"
    got = client.get(f"/api/findings/{fid}", headers=lead).json()
    assert got["severity"] == "low" and got["review_status"] == "draft"

    # sudah diproses -> 409
    r = client.post(f"/api/engagements/{eid}/severity-overrides/{sid}/review",
                    headers=reviewer, json={"action": "reject"})
    assert r.status_code == 409


def test_severity_override_reject_keeps_original(client, tokens):
    eid = mk_engagement(client, tokens, name="Override Reject Eng")
    f = _mk_finding(client, tokens, eid, title="Reject Temuan")
    sid = client.post(f"/api/engagements/{eid}/severity-overrides", headers=tokens["lead"], json={
        "finding_id": f["id"], "overridden_severity": "critical", "reason": "naikkan"}).json()["id"]
    r = client.post(f"/api/engagements/{eid}/severity-overrides/{sid}/review",
                    headers=tokens["reviewer"], json={"action": "reject", "note": "kurang bukti"})
    assert r.status_code == 200 and r.json()["status"] == "rejected"
    got = client.get(f"/api/findings/{f['id']}", headers=tokens["lead"]).json()
    assert got["severity"] == f["severity"]


def test_severity_override_expiry_restores_severity(client, tokens):
    eid = mk_engagement(client, tokens, name="Override Expiry Eng")
    f = _mk_finding(client, tokens, eid, title="Expiry Temuan")
    fid = f["id"]

    # kedaluwarsa di masa lalu ditolak saat pembuatan
    r = client.post(f"/api/engagements/{eid}/severity-overrides", headers=tokens["lead"], json={
        "finding_id": fid, "overridden_severity": "low", "reason": "uji",
        "expiry_at": "2000-01-01T00:00:00"})
    assert r.status_code == 422

    sid = client.post(f"/api/engagements/{eid}/severity-overrides", headers=tokens["lead"], json={
        "finding_id": fid, "overridden_severity": "low", "reason": "uji kedaluwarsa"}).json()["id"]
    client.post(f"/api/engagements/{eid}/severity-overrides/{sid}/review",
                headers=tokens["reviewer"], json={"action": "approve"})
    assert client.get(f"/api/findings/{fid}", headers=tokens["lead"]).json()["severity"] == "low"

    # baris sudah approved tidak bisa diedit lagi
    r = client.patch(f"/api/engagements/{eid}/severity-overrides/{sid}", headers=tokens["reviewer"],
                     json={"expiry_at": "2000-01-01T00:00:00"})
    assert r.status_code == 409

    # paksa kedaluwarsa di basis data lalu listing memicu expire + pemulihan severity
    from app.database import SessionLocal
    from app.models import SeverityOverride, utcnow
    db = SessionLocal()
    s = db.get(SeverityOverride, sid)
    s.expiry_at = utcnow().replace(year=2000)
    db.commit()
    db.close()

    rows = client.get(f"/api/engagements/{eid}/severity-overrides", headers=tokens["lead"]).json()
    row = next(x for x in rows if x["id"] == sid)
    assert row["status"] == "expired"
    got = client.get(f"/api/findings/{fid}", headers=tokens["lead"]).json()
    assert got["severity"] == f["severity"]  # kembali ke severity CVSS dasar


def test_severity_override_delete_restores(client, tokens):
    eid = mk_engagement(client, tokens, name="Override Delete Eng")
    f = _mk_finding(client, tokens, eid, title="Delete Override Temuan")
    sid = client.post(f"/api/engagements/{eid}/severity-overrides", headers=tokens["lead"], json={
        "finding_id": f["id"], "overridden_severity": "low", "reason": "uji hapus"}).json()["id"]
    client.post(f"/api/engagements/{eid}/severity-overrides/{sid}/review",
                headers=tokens["reviewer"], json={"action": "approve"})
    assert client.get(f"/api/findings/{f['id']}", headers=tokens["lead"]).json()["severity"] == "low"
    r = client.delete(f"/api/engagements/{eid}/severity-overrides/{sid}", headers=tokens["reviewer"])
    assert r.status_code == 204
    got = client.get(f"/api/findings/{f['id']}", headers=tokens["lead"]).json()
    assert got["severity"] == f["severity"]


# ---------- Duplicate / Merge / Split ----------

def test_duplicate_merge_split_flow(client, tokens):
    eid = mk_engagement(client, tokens, name="Dup Merge Split Eng")
    a = _mk_finding(client, tokens, eid, title="Temuan Utama")
    b = _mk_finding(client, tokens, eid, title="Temuan Kembar")
    ev = _upload_evidence(client, tokens, b["id"])
    lead = tokens["lead"]

    # aksi tidak valid
    r = client.post(f"/api/engagements/{eid}/finding-duplicates", headers=lead,
                    json={"finding_id": b["id"], "action": "salah"})
    assert r.status_code == 422
    # duplikasi dengan diri sendiri
    r = client.post(f"/api/engagements/{eid}/finding-duplicates", headers=lead,
                    json={"finding_id": b["id"], "duplicate_of_id": b["id"], "action": "duplicate"})
    assert r.status_code == 422

    # merge b ke a: evidence pindah, b jadi duplicate
    r = client.post(f"/api/engagements/{eid}/finding-duplicates/merge", headers=lead, json={
        "primary_finding_id": a["id"], "duplicate_finding_id": b["id"], "reason": "temuan sama"})
    assert r.status_code == 201, r.text
    got_a = client.get(f"/api/findings/{a['id']}", headers=lead).json()
    assert any(e["id"] == ev["id"] for e in got_a["evidence"])
    got_b = client.get(f"/api/findings/{b['id']}", headers=lead).json()
    assert got_b["status"] == "duplicate" and "Digabung ke" in got_b["status_reason"]

    # split a menjadi temuan baru dengan satu bukti pindah
    r = client.post(f"/api/engagements/{eid}/finding-duplicates/split", headers=lead, json={
        "finding_id": a["id"], "title": "Temuan Pecahan", "description": "d",
        "recommendation": "r", "evidence_ids": [ev["id"]], "reason": "dampak berbeda"})
    assert r.status_code == 200, r.text
    split = r.json()
    new_id = split["finding_id"]
    got_new = client.get(f"/api/findings/{new_id}", headers=lead).json()
    assert got_new["title"] == "Temuan Pecahan" and any(e["id"] == ev["id"] for e in got_new["evidence"])
    got_a = client.get(f"/api/findings/{a['id']}", headers=lead).json()
    assert all(e["id"] != ev["id"] for e in got_a["evidence"])

    # riwayat duplicate tercatat untuk aksi merge dan split
    rows = client.get(f"/api/engagements/{eid}/finding-duplicates", headers=lead).json()
    assert {row["action"] for row in rows} >= {"merge", "split"}

    # tester tidak boleh merge
    r = client.post(f"/api/engagements/{eid}/finding-duplicates/merge", headers=tokens["tester"],
                    json={"primary_finding_id": a["id"], "duplicate_finding_id": new_id})
    assert r.status_code == 403


# ---------- Relation graph ----------

def test_finding_relation_graph_and_cycles(client, tokens):
    eid = mk_engagement(client, tokens, name="Relasi Temuan Eng")
    a = _mk_finding(client, tokens, eid, title="Root Cause")
    b = _mk_finding(client, tokens, eid, title="Gejala 1")
    c = _mk_finding(client, tokens, eid, title="Gejala 2")
    lead = tokens["lead"]
    base = f"/api/engagements/{eid}/finding-relations"

    r = client.post(base, headers=lead, json={
        "source_finding_id": b["id"], "target_finding_id": a["id"],
        "relation_type": "caused_by", "description": "gejala dari akar"})
    assert r.status_code == 201, r.text
    r = client.post(base, headers=lead, json={
        "source_finding_id": a["id"], "target_finding_id": b["id"], "relation_type": "depends_on"})
    assert r.status_code == 201, r.text

    # duplikat relasi -> 409; relasi ke diri sendiri -> 422
    r = client.post(base, headers=lead, json={
        "source_finding_id": b["id"], "target_finding_id": a["id"], "relation_type": "caused_by"})
    assert r.status_code == 409
    r = client.post(base, headers=lead, json={
        "source_finding_id": c["id"], "target_finding_id": c["id"], "relation_type": "related"})
    assert r.status_code == 422

    # depends_on membentuk siklus ditolak
    r = client.post(base, headers=lead, json={
        "source_finding_id": b["id"], "target_finding_id": a["id"], "relation_type": "depends_on"})
    assert r.status_code == 422

    graph = client.get(f"{base}/graph", headers=lead).json()
    assert {n["id"] for n in graph["nodes"]} >= {a["id"], b["id"], c["id"]}
    assert len(graph["edges"]) >= 2

    # relasi lintas engagement ditolak
    other = mk_engagement(client, tokens, name="Relasi Eng Lain")
    of = _mk_finding(client, tokens, other, title="Temuan Lain")
    r = client.post(base, headers=lead, json={
        "source_finding_id": a["id"], "target_finding_id": of["id"], "relation_type": "related"})
    assert r.status_code == 404

    # hapus relasi
    rid = client.get(base, headers=lead).json()[0]["id"]
    assert client.delete(f"{base}/{rid}", headers=lead).status_code == 204
    assert all(x["id"] != rid for x in client.get(base, headers=lead).json())


# ---------- Evidence vault: checksum, scan, retensi, log ----------

def test_evidence_vault_checksum_scan_logs_and_roles(client, tokens):
    eid = mk_engagement(client, tokens, name="Vault Eng")
    f = _mk_finding(client, tokens, eid, title="Vault Temuan")
    ev = _upload_evidence(client, tokens, f["id"])
    expected_sha = hashlib.sha256(PNG).hexdigest()
    lead, tester = tokens["lead"], tokens["tester"]
    base = f"/api/engagements/{eid}/evidence-vaults"

    # upload otomatis membuat vault v1 dengan checksum dan preview
    rows = client.get(base, headers=tester).json()
    assert len(rows) == 1
    v = rows[0]
    assert v["evidence_id"] == ev["id"] and v["checksum_sha256"] == expected_sha
    assert v["virus_scan_result"] == "clean" and v["version"] == 1
    assert v["has_preview"] and v["filename"] == "bukti.png"

    # writer tidak boleh membuat/mengubah vault
    r = client.post(base, headers=tokens["writer"], json={"evidence_id": ev["id"]})
    assert r.status_code == 403

    # scan ulang mencatat log
    r = client.post(f"{base}/{v['id']}/scan", headers=tester)
    assert r.status_code == 200
    assert r.json()["virus_scan_result"] == "clean"

    logs = client.get(f"{base}/{v['id']}/logs", headers=tester).json()
    actions = [log["action"] for log in logs]
    assert "uploaded" in actions and "scanned" in actions
    assert all(log["vault_id"] == v["id"] for log in logs)

    # retensi diubah -> expires_at dihitung ulang
    r = client.patch(f"{base}/{v['id']}", headers=lead, json={"retention_days": 1})
    assert r.status_code == 200
    updated = r.json()
    assert updated["retention_days"] == 1 and updated["expires_at"] is not None

    # registrasi vault baru untuk evidence sama mendapat versi berikutnya
    r = client.post(base, headers=lead, json={"evidence_id": ev["id"]})
    assert r.status_code == 201 and r.json()["version"] == 2

    # hapus vault beserta lognya
    assert client.delete(f"{base}/{v['id']}", headers=lead).status_code == 204
    rows = client.get(base, headers=lead).json()
    assert all(x["id"] != v["id"] for x in rows)


def test_evidence_vault_wrong_engagement(client, tokens):
    eid = mk_engagement(client, tokens, name="Vault Eng A")
    other = mk_engagement(client, tokens, name="Vault Eng B")
    f = _mk_finding(client, tokens, eid, title="Vault Lintas Eng")
    ev = _upload_evidence(client, tokens, f["id"])

    r = client.post(f"/api/engagements/{other}/evidence-vaults", headers=tokens["lead"],
                    json={"evidence_id": ev["id"]})
    assert r.status_code == 404
