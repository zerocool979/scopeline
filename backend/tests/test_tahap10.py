"""Tahap 10 (Fase 6) — Analitik & Integrasi.

Mencakup: analitik nyata (heatmap, benchmark, predictive, dashboard view,
audit analytics/SIEM, SSVC), webhook outbound dengan HMAC + retry + log +
replay, token API service account (sk_...), dan impor scanner nuclei.
"""
import hashlib
import hmac as hmac_mod
import json
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer

import pytest

from app.config import settings
from conftest import mk_engagement

VEC = "CVSS:4.0/AV:N/AC:L/AT:N/PR:N/UI:N/VC:H/VI:H/VA:H/SC:H/SI:H/SA:N"


@pytest.fixture(autouse=True)
def allow_private_webhooks(monkeypatch):
    """Mock server test berjalan di loopback — izinkan untuk lingkungan uji."""
    monkeypatch.setattr(settings, "webhook_allow_private", True)


def _mk_finding(client, tokens, eid, title, severity_vector=VEC, **extra):
    payload = {"title": title, "description": "desc", "impact": "impact",
               "recommendation": "rekomendasi", "cvss_vector": severity_vector}
    payload.update(extra)
    r = client.post(f"/api/engagements/{eid}/findings", headers=tokens["tester"], json=payload)
    assert r.status_code == 201, r.text
    return r.json()


# ---------- Analitik nyata ----------

def test_risk_heatmap_real_counts(client, tokens):
    eid = mk_engagement(client, tokens, name="Analytics Eng")
    _mk_finding(client, tokens, eid, "Kritis", VEC)
    _mk_finding(client, tokens, eid, "Rendah",
                "CVSS:4.0/AV:N/AC:H/AT:N/PR:L/UI:P/VC:L/VI:L/VA:N/SC:N/SI:N/SA:N")
    r = client.get(f"/api/analytics/risk-heatmap?eid={eid}", headers=tokens["tester"])
    assert r.status_code == 200, r.text
    data = r.json()
    rows = {h["severity"]: h for h in data["heatmap"]}
    assert rows["critical"]["count"] == 1 and rows["critical"]["open"] == 1
    assert rows["low"]["count"] == 1
    assert data["total"] == 2 and data["open_total"] == 2


def test_portfolio_benchmark_and_predictive(client, tokens):
    eid = mk_engagement(client, tokens, name="Benchmark Eng")
    f = _mk_finding(client, tokens, eid, "Bench Temuan")
    client.post(f"/api/engagements/{eid}/findings/{f['id']}/retests", headers=tokens["tester"],
                json={"result": "passed", "notes": "lulus"})
    r = client.get(f"/api/analytics/portfolio-benchmark?eid={eid}", headers=tokens["tester"])
    assert r.status_code == 200, r.text
    data = r.json()
    b = data["benchmarks"]
    assert data["engagements_compared"] >= 1
    assert b["this_engagement_findings"] == 1
    assert b["this_retest_pass_rate"] == 1.0
    assert b["this_close_time_days"] is not None
    assert b["avg_findings_per_engagement"] >= 0

    r = client.get(f"/api/analytics/predictive-risk?eid={eid}", headers=tokens["tester"])
    assert r.status_code == 200
    p = r.json()
    assert p["open_findings"] == 0 and p["sla_breach_risk"] == 0.0
    assert p["projected_completion"] is None  # tidak ada temuan terbuka
    assert p["throughput_per_day"] > 0

    # temuan terbuka menghasilkan proyeksi dan risiko
    _mk_finding(client, tokens, eid, "Belum Diperbaiki", due_date="2000-01-01")
    r = client.get(f"/api/analytics/predictive-risk?eid={eid}", headers=tokens["tester"])
    p = r.json()
    assert p["open_findings"] == 1
    assert p["sla_breach_risk"] == 1.0 and p["overdue_open"] == 1
    assert p["projected_days_remaining"] is not None


def test_custom_dashboard_widget_data_and_saved_views(client, tokens):
    eid = mk_engagement(client, tokens, name="Dashboard Eng")
    _mk_finding(client, tokens, eid, "Dash Temuan")
    r = client.get(f"/api/analytics/custom-dashboard?eid={eid}", headers=tokens["tester"])
    assert r.status_code == 200
    widgets = {w["type"]: w for w in r.json()["widgets"]}
    assert widgets["severity_distribution"]["data"]["critical"] == 1
    assert widgets["status_distribution"]["data"]["open"] == 1
    assert any(v >= 1 for v in widgets["finding_trend"]["data"]["per_month"].values())

    r = client.post("/api/analytics/dashboard-views", headers=tokens["tester"], json={
        "name": "Pandangan saya", "engagement_id": eid,
        "widgets": [{"type": "risk_heatmap"}]})
    assert r.status_code == 201, r.text
    vid = r.json()["id"]
    r = client.get(f"/api/analytics/custom-dashboard?eid={eid}", headers=tokens["tester"])
    assert any(v["id"] == vid for v in r.json()["saved_views"])
    assert client.delete(f"/api/analytics/dashboard-views/{vid}",
                         headers=tokens["tester"]).status_code == 204
    # pengguna lain tidak bisa menghapus view milik orang lain
    r = client.post("/api/analytics/dashboard-views", headers=tokens["tester"], json={
        "name": "milik tester", "engagement_id": eid, "widgets": []})
    vid2 = r.json()["id"]
    assert client.delete(f"/api/analytics/dashboard-views/{vid2}",
                         headers=tokens["writer"]).status_code == 404


def test_audit_analytics_and_siem_export(client, tokens):
    eid = mk_engagement(client, tokens, name="Audit Analytics Eng")
    _mk_finding(client, tokens, eid, "Audit Temuan")
    # pecobaan login gagal menambah anomaly
    client.post("/api/auth/login", json={"username": "tester", "password": "salah-betul-salah"})
    r = client.get(f"/api/analytics/audit-analytics?eid={eid}", headers=tokens["lead"])
    assert r.status_code == 200, r.text
    a = r.json()
    assert a["login_attempts"] >= 1 and a["login_failed"] >= 1
    assert a["export_count"] >= 0

    r = client.get(f"/api/analytics/audit-export?eid={eid}&limit=50", headers=tokens["lead"])
    assert r.status_code == 200
    rows = r.json()
    assert rows and all({"ts", "actor", "action", "entity"} <= set(x) for x in rows)
    # tester tidak berwenang
    assert client.get(f"/api/analytics/audit-analytics?eid={eid}",
                      headers=tokens["tester"]).status_code == 403


def test_ssvc_decision_points_computed(client, tokens):
    eid = mk_engagement(client, tokens, name="SSVC Eng")
    _mk_finding(client, tokens, eid, "SSVC Kritis", VEC + "/E:A")
    r = client.get(f"/api/analytics/ssvc-decision-points?eid={eid}", headers=tokens["tester"])
    assert r.status_code == 200, r.text
    rows = r.json()["decision_points"]
    assert len(rows) == 1
    row = rows[0]
    assert row["exploit"] == "A" and row["automatable"] is True
    assert row["decision"] == "act" and row["utility"] > 0.5


# ---------- Webhook outbound nyata ----------

class _Hook(BaseHTTPRequestHandler):
    behavior = {"fail_first": 0}

    def do_POST(self):
        length = int(self.headers.get("Content-Length", 0))
        body = self.rfile.read(length)
        _Hook.last = {"body": body, "headers": dict(self.headers)}
        if _Hook.behavior["fail_first"] > 0:
            _Hook.behavior["fail_first"] -= 1
            self.send_response(500)
            self.end_headers()
            return
        self.send_response(200)
        self.end_headers()

    def log_message(self, *args):  # senyap
        pass


def _start_hook():
    server = HTTPServer(("127.0.0.1", 0), _Hook)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    return server, f"http://127.0.0.1:{server.server_port}/hook"


def test_webhook_crud_hmac_and_delivery_log(client, tokens):
    eid = mk_engagement(client, tokens, name="Webhook Eng")
    lead = tokens["lead"]
    server, url = _start_hook()
    try:
        r = client.post("/api/automation/webhooks", headers=lead, json={
            "engagement_id": eid, "url": url, "secret": "shared-secret",
            "events": ["finding.created", "event.tidak.ada"]})
        assert r.status_code == 422, "event tak dikenal ditolak"

        r = client.post("/api/automation/webhooks", headers=lead, json={
            "engagement_id": eid, "url": url, "secret": "shared-secret",
            "events": ["finding.created"]})
        assert r.status_code == 201, r.text
        wid = r.json()["id"]

        # daftar otomasi memakai data nyata
        autos = client.get("/api/automation", headers=lead).json()
        assert any(a["id"] == "sla-sweep" for a in autos)

        # event uji terkirim dengan tanda tangan HMAC yang bisa diverifikasi
        r = client.post("/api/automation/emit", headers=lead, json={
            "event": "finding.created",
            "payload": {"engagement_id": eid, "title": "uji webhook"}})
        assert r.status_code == 200 and r.json()["deliveries_sent"] == 1, r.text

        deliveries = client.get(f"/api/automation/webhooks/{wid}/deliveries", headers=lead).json()
        assert deliveries and deliveries[0]["status"] == "delivered"
        body = _Hook.last["body"]
        sig = _Hook.last["headers"].get("X-SCOPELINE-Signature", "")
        expected = "sha256=" + hmac_mod.new(b"shared-secret", body, hashlib.sha256).hexdigest()
        assert sig == expected, "tanda tangan HMAC harus dapat diverifikasi penerima"
        assert json.loads(body)["event"] == "finding.created"

        # event lain tidak dikirim (tidak berlangganan)
        r = client.post("/api/automation/emit", headers=lead, json={
            "event": "report.published", "payload": {"engagement_id": eid}})
        assert r.json()["deliveries_sent"] == 0

        # retry otomatis dalam satu emit: percobaan pertama gagal (500), berikutnya lulus
        _Hook.behavior["fail_first"] = 1
        r = client.post("/api/automation/emit", headers=lead, json={
            "event": "finding.created", "payload": {"engagement_id": eid, "x": 1}})
        assert r.json()["deliveries_sent"] == 1, "retry internal membuat pengiriman lulus"
        deliveries = client.get(f"/api/automation/webhooks/{wid}/deliveries", headers=lead).json()
        retried = next(d for d in deliveries if json.loads(d["payload"]).get("data", {}).get("x") == 1)
        assert retried["attempts"] == 2, "dua percobaan tercatat"

        # semua percobaan gagal -> status failed, lalu replay berhasil
        _Hook.behavior["fail_first"] = 99
        r = client.post("/api/automation/emit", headers=lead, json={
            "event": "finding.created", "payload": {"engagement_id": eid, "x": 2}})
        assert r.json()["deliveries_sent"] == 0
        deliveries = client.get(f"/api/automation/webhooks/{wid}/deliveries", headers=lead).json()
        failed = next(d for d in deliveries if json.loads(d["payload"]).get("data", {}).get("x") == 2)
        assert failed["attempts"] >= 3 and failed["status"] == "failed"
        assert failed["response_code"] == 500
        _Hook.behavior["fail_first"] = 0
        r = client.post(f"/api/automation/webhooks/{wid}/deliveries/{failed['id']}/replay",
                        headers=lead)
        assert r.status_code == 200 and r.json()["status"] == "delivered"

        # tester tidak boleh mengelola webhook
        assert client.post("/api/automation/webhooks", headers=tokens["tester"],
                           json={"url": url, "events": []}).status_code == 403
        assert client.delete(f"/api/automation/webhooks/{wid}", headers=lead).status_code == 204
    finally:
        server.shutdown()


def test_webhook_auto_emit_on_finding_and_publish(client, tokens):
    eid = mk_engagement(client, tokens, name="Webhook Auto Eng")
    lead = tokens["lead"]
    server, url = _start_hook()
    try:
        r = client.post("/api/automation/webhooks", headers=lead, json={
            "engagement_id": eid, "url": url, "secret": "s2",
            "events": ["finding.created", "review.requested", "report.published"]})
        wid = r.json()["id"]
        f = _mk_finding(client, tokens, eid, "Auto Emit Temuan")
        deliveries = client.get(f"/api/automation/webhooks/{wid}/deliveries", headers=lead).json()
        events = {d["event"] for d in deliveries}
        assert "finding.created" in events
        # review.requested terkirim saat pengajuan review
        client.post(f"/api/findings/{f['id']}/review", headers=tokens["tester"],
                    json={"action": "submit"})
        deliveries = client.get(f"/api/automation/webhooks/{wid}/deliveries", headers=lead).json()
        assert any(d["event"] == "review.requested" for d in deliveries)
    finally:
        server.shutdown()


# ---------- Token API (service account) ----------

def test_api_token_auth_flow(client, tokens):
    lead = tokens["lead"]
    r = client.post("/api/auth/api-tokens", headers=lead, json={
        "name": "CI pipeline", "username": "tester", "scopes": "read,write"})
    assert r.status_code == 201, r.text
    raw = r.json()["token"]
    assert raw.startswith("sk_")

    rows = client.get("/api/auth/api-tokens", headers=lead).json()
    assert any(x["name"] == "CI pipeline" for x in rows)
    assert all("token" not in x for x in rows), "plaintext token tidak pernah dilist"

    # panggilan API memakai token sk_ sebagai identitas tester
    r = client.get("/api/auth/me", headers={"Authorization": f"Bearer {raw}"})
    assert r.status_code == 200 and r.json()["username"] == "tester"

    # token salah ditolak
    assert client.get("/api/auth/me",
                      headers={"Authorization": "Bearer sk_bukan-token"}).status_code == 401

    # revoke mematikan akses
    tid = rows[0]["id"]
    assert client.delete(f"/api/auth/api-tokens/{tid}", headers=lead).status_code == 204
    assert client.get("/api/auth/me", headers={"Authorization": f"Bearer {raw}"}).status_code == 401


# ---------- Impor scanner (nuclei) ----------

def test_scanner_import_creates_draft_findings(client, tokens):
    eid = mk_engagement(client, tokens, name="Scanner Eng")
    payload = "\n".join([
        json.dumps({"template-id": "cve-2021-44228", "info": {
            "name": "Log4Shell RCE", "severity": "critical",
            "description": "Deteksi Log4j"}, "host": "http://app.example"}),
        json.dumps({"template-id": "tech-detect", "info": {
            "name": "Tech detector", "severity": "info"}, "host": "http://app.example"}),
        "bukan-json",
        json.dumps({"info": {"severity": "high"}}),
    ])
    r = client.post(f"/api/engagements/{eid}/findings/import-scanner", headers=tokens["tester"],
                    files={"file": ("nuclei.jsonl", payload.encode())})
    assert r.status_code == 200, r.text
    out = r.json()
    assert out["created"] == 2 and len(out["errors"]) == 2, out
    assert "diverifikasi manusia" in out["note"]

    rows = client.get(f"/api/engagements/{eid}/findings", headers=tokens["tester"]).json()
    imported = [f for f in rows if f["title"] in ("Log4Shell RCE", "Tech detector")]
    assert len(imported) == 2
    by_title = {f["title"]: f for f in imported}
    assert by_title["Log4Shell RCE"]["severity"] == "critical"
    assert by_title["Log4Shell RCE"]["review_status"] == "draft", "hasil scanner = draf manusia"
    assert by_title["Tech detector"]["severity"] == "none"
    # audit tercatat
    audit_rows = client.get("/api/audit?limit=50", headers=tokens["lead"]).json()
    assert any(a["action"] == "finding_scanner_imported" for a in audit_rows)

    # writer tidak boleh impor
    r = client.post(f"/api/engagements/{eid}/findings/import-scanner", headers=tokens["writer"],
                    files={"file": ("x.jsonl", b"{}")})
    assert r.status_code == 403


def test_webhook_ssrf_guard_blocks_internal(client, tokens, monkeypatch):
    monkeypatch.setattr(settings, "webhook_allow_private", False)
    for url in ("http://localhost:9000/hook", "http://127.0.0.1:9000/hook",
                "http://169.254.169.254/latest/meta-data", "http://10.0.0.5/hook"):
        r = client.post("/api/automation/webhooks", headers=tokens["lead"],
                        json={"url": url, "events": ["finding.created"]})
        assert r.status_code == 422, f"{url} harus ditolak SSRF guard"
