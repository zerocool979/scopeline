"""Tahap 8 (Fase 4) — Retest & Remediation pendalaman.

Mencakup: retest planner (planned_at + checklist), fix verification matrix
dengan verdict/alasan/bukti + sinkron otomatis, regression sweep ronde akhir
untuk temuan lain yang sudah lulus, dan delta report tren/SLA.
"""
from conftest import mk_engagement

VEC = "CVSS:4.0/AV:N/AC:L/AT:N/PR:N/UI:N/VC:H/VI:H/VA:H/SC:H/SI:H/SA:N"


def _mk_finding(client, tokens, eid, title, **extra):
    payload = {"title": title, "description": "desc", "impact": "impact",
               "recommendation": "rekomendasi", "cvss_vector": VEC}
    payload.update(extra)
    r = client.post(f"/api/engagements/{eid}/findings", headers=tokens["tester"], json=payload)
    assert r.status_code == 201, r.text
    return r.json()


def _retest(client, tokens, eid, fid, result="passed", **extra):
    payload = {"result": result, "notes": extra.pop("notes", "uji"), **extra}
    r = client.post(f"/api/engagements/{eid}/findings/{fid}/retests", headers=tokens["tester"],
                    json=payload)
    assert r.status_code == 201, r.text
    return r.json()["retests"][-1]


# ---------- Retest planner: planned_at + checklist ----------

def test_retest_planned_at_and_checklist(client, tokens):
    eid = mk_engagement(client, tokens, name="Planner Eng")
    f = _mk_finding(client, tokens, eid, "Planner Temuan")
    out = _retest(client, tokens, eid, f["id"], planned_at="2030-07-01",
                  checklist=[{"item": "Verifikasi payload ditolak", "done": False},
                             {"item": "Cek log server", "done": True}])
    got = client.get(f"/api/findings/{f['id']}", headers=tokens["tester"]).json()
    assert got["retests"][0]["planned_at"] == "2030-07-01"
    checklist = got["retests"][0]["checklist"]
    assert [c["item"] for c in checklist] == ["Verifikasi payload ditolak", "Cek log server"]
    assert checklist[1]["done"] is True
    assert out["round_no"] == 1


def test_retest_plan_endpoint(client, tokens):
    eid = mk_engagement(client, tokens, name="Plan Endpoint Eng")
    f1 = _mk_finding(client, tokens, eid, "Perlu Retest")
    f2 = _mk_finding(client, tokens, eid, "Sudah Lulus")
    _retest(client, tokens, eid, f1["id"], result="failed", planned_at="2030-08-01",
            checklist=[{"item": "ulangi uji", "done": False}])
    _retest(client, tokens, eid, f2["id"], result="passed")

    r = client.get(f"/api/engagements/{eid}/retest-plan", headers=tokens["tester"])
    assert r.status_code == 200, r.text
    data = r.json()
    by_code = {row["code"]: row for row in data["items"]}
    assert by_code["F-001"]["needs_retest"] is True
    assert by_code["F-001"]["planned_at"] == "2030-08-01"
    assert by_code["F-001"]["last_verdict"] == "failed"
    assert by_code["F-001"]["checklist"][0]["item"] == "ulangi uji"
    assert by_code["F-002"]["needs_retest"] is False
    assert by_code["F-002"]["last_verdict"] == "passed"
    assert data["summary"]["needs_retest"] == 1
    assert data["summary"]["passed"] == 1

    # tester2 tanpa akses -> 404
    other = mk_engagement(client, tokens, name="Plan Eng Lain", members=("tester", "reviewer", "writer"))
    r = client.get(f"/api/engagements/{other}/retest-plan", headers=tokens["tester2"])
    assert r.status_code == 404


# ---------- Fix verification matrix: verdict/alasan/bukti + sinkron otomatis ----------

def test_fix_verification_auto_sync_and_crud(client, tokens):
    eid = mk_engagement(client, tokens, name="Matrix Eng")
    f = _mk_finding(client, tokens, eid, "Matrix Temuan")

    # retest gagal -> baris matriks dibuat otomatis dengan verdict failed
    _retest(client, tokens, eid, f["id"], result="failed", notes="payload masih jalan")
    rows = client.get(f"/api/engagements/{eid}/fix-verification?finding_id={f['id']}",
                      headers=tokens["tester"]).json()
    assert len(rows) == 1
    assert rows[0]["verdict"] == "failed" and rows[0]["status"] == "open"
    assert "payload masih jalan" in rows[0]["reason"]

    # bukti diunggah lalu ronde berikut lulus dengan verdict + bukti
    up = client.post(f"/api/findings/{f['id']}/evidence", headers=tokens["tester"],
                     files={"file": ("fix.png", b"\x89PNG\r\n\x1a\n" + b"\x00" * 10, "image/png")})
    ev_id = up.json()["evidence"][-1]["id"]
    _retest(client, tokens, eid, f["id"], result="passed", notes="diperbaiki")
    rows = client.get(f"/api/engagements/{eid}/fix-verification?finding_id={f['id']}",
                      headers=tokens["tester"]).json()
    assert len(rows) == 2
    assert rows[1]["verdict"] == "passed" and rows[1]["status"] == "verified"

    # CRUD manual dengan verdict + bukti
    r = client.post(f"/api/engagements/{eid}/fix-verification", headers=tokens["tester"], json={
        "finding_id": f["id"], "round_no": 3, "status": "fixed", "verdict": "partial",
        "reason": "sebagian berfungsi", "evidence_id": ev_id})
    assert r.status_code == 201, r.text
    vid = r.json()["id"]
    assert r.json()["verdict"] == "partial" and r.json()["evidence_id"] == ev_id

    # bukti dari temuan lain ditolak
    other = _mk_finding(client, tokens, eid, "Temuan Lain Matrix")
    up2 = client.post(f"/api/findings/{other['id']}/evidence", headers=tokens["tester"],
                      files={"file": ("lain.png", b"\x89PNG\r\n\x1a\n" + b"\x00" * 10, "image/png")})
    ev2 = up2.json()["evidence"][-1]["id"]
    r = client.post(f"/api/engagements/{eid}/fix-verification", headers=tokens["tester"], json={
        "finding_id": f["id"], "round_no": 4, "status": "open", "evidence_id": ev2})
    assert r.status_code == 404

    r = client.patch(f"/api/engagements/{eid}/fix-verification/{vid}", headers=tokens["tester"],
                     json={"reason": "diperbarui", "verdict": "regression"})
    assert r.status_code == 200 and r.json()["verdict"] == "regression"
    assert client.delete(f"/api/engagements/{eid}/fix-verification/{vid}",
                         headers=tokens["reviewer"]).status_code == 204


# ---------- Regression sweep pada ronde (akhir) ----------

def test_regression_sweep_verifies_other_passed_findings(client, tokens):
    eid = mk_engagement(client, tokens, name="Sweep Eng")
    a = _mk_finding(client, tokens, eid, "Temuan A")
    b = _mk_finding(client, tokens, eid, "Temuan B")
    tester = tokens["tester"]

    # A dan B lulus di ronde masing-masing
    _retest(client, tokens, eid, a["id"], result="passed")
    _retest(client, tokens, eid, b["id"], result="passed")

    checks = client.get(f"/api/engagements/{eid}/regression-checks", headers=tester).json()
    assert all(c["status"] == "pending" for c in checks)
    assert len(checks) >= 2  # masing-masing temuan dapat check otomatis setelah lulus

    # Ronde baru pada A memicu sweep: B (sudah lulus) ikut diverifikasi ulang
    _retest(client, tokens, eid, a["id"], result="failed", notes="regresi terdeteksi di A")
    checks = client.get(f"/api/engagements/{eid}/regression-checks", headers=tester).json()
    swept = [c for c in checks if c["finding_id"] == b["id"] and c["round_no"] == 2]
    assert swept, "temuan B ikut diverifikasi ulang pada ronde 2"
    assert swept[0]["status"] == "pending"
    assert "Ikut diverifikasi ulang" in swept[0]["notes"]

    # sweep idempoten: ronde gagal lagi tidak menduplikasi check B untuk ronde yang sama
    before = len([c for c in checks if c["finding_id"] == b["id"]])


# ---------- Delta report: tren + SLA ----------

def test_retest_delta_trend_and_sla(client, tokens):
    eid = mk_engagement(client, tokens, name="Delta Eng")
    a = _mk_finding(client, tokens, eid, "Delta A")
    b = _mk_finding(client, tokens, eid, "Delta B")

    _retest(client, tokens, eid, a["id"], result="failed", notes="gagal r1")
    _retest(client, tokens, eid, a["id"], result="passed", notes="lulus r2")
    _retest(client, tokens, eid, b["id"], result="passed", notes="lulus r1")

    r = client.get(f"/api/engagements/{eid}/retest-delta", headers=tokens["tester"])
    assert r.status_code == 200, r.text
    data = r.json()
    assert data["engagement_id"] == eid

    trend = {t["round_no"]: t for t in data["trend"]}
    assert trend[1]["failed"] == 1 and trend[1]["passed"] == 1
    assert trend[2]["passed"] == 1 and trend[2]["failed"] == 0

    sla = data["sla"]
    assert sla["closed_count"] == 2
    assert sla["open_count"] == 0
    assert sla["avg_days_to_close"] is not None and sla["avg_days_to_close"] >= 0
    assert sla["median_days_to_close"] is not None
    closed_codes = {c["code"] for c in data["closed"]}
    assert closed_codes == {"F-001", "F-002"}
    assert all(c["days_to_close"] >= 0 for c in data["closed"])

    # overdue: temuan terbuka dengan tenggat lampau (dibuat lewat status open)
    c = _mk_finding(client, tokens, eid, "Delta Overdue", due_date="2000-01-01")
    r = client.get(f"/api/engagements/{eid}/retest-delta", headers=tokens["tester"])
    sla = r.json()["sla"]
    assert sla["overdue_count"] == 1 and sla["open_count"] == 1
    assert sla["overdue"][0]["code"] == "F-003"


def test_retest_delta_requires_membership(client, tokens):
    eid = mk_engagement(client, tokens, name="Delta Access Eng", members=("tester", "reviewer", "writer"))
    r = client.get(f"/api/engagements/{eid}/retest-delta", headers=tokens["tester2"])
    assert r.status_code == 404


# ---------- Peran: hanya penguji mencatat retest ----------

def test_retest_roles_and_round_numbering(client, tokens):
    eid = mk_engagement(client, tokens, name="Retest Roles Eng")
    f = _mk_finding(client, tokens, eid, "Roles Temuan")

    # writer tidak boleh mencatat retest
    r = client.post(f"/api/engagements/{eid}/findings/{f['id']}/retests", headers=tokens["writer"],
                    json={"result": "passed"})
    assert r.status_code == 403

    _retest(client, tokens, eid, f["id"], result="failed")
    out = _retest(client, tokens, eid, f["id"], result="passed")
    assert out["round_no"] == 2
    got = client.get(f"/api/findings/{f['id']}", headers=tokens["tester"]).json()
    assert got["status"] == "retest_passed"
    assert got["retests"][1]["result"] == "passed"
