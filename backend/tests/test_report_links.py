from datetime import timedelta

from app.database import SessionLocal
from app.models import ReportShareLink, utcnow
from conftest import mk_engagement


def _approve_report(client, tokens, eid, kind="pretest"):
    assert client.post(f"/api/engagements/{eid}/reports/{kind}/approve", headers=tokens["lead"]).status_code == 200
    assert client.post(f"/api/engagements/{eid}/reports/{kind}/approve", headers=tokens["reviewer"]).status_code == 200


def test_report_link_create_requires_approval_and_role(client, tokens):
    eid = mk_engagement(client, tokens, name="Report Link Create")
    lead, tester, reviewer = tokens["lead"], tokens["tester"], tokens["reviewer"]
    body = {"report_kind": "pretest", "expires_in_hours": 24, "max_downloads": 2}
    assert client.post(f"/api/engagements/{eid}/report-links", headers=tester, json=body).status_code == 403
    assert client.post(f"/api/engagements/{eid}/report-links", headers=lead, json=body).status_code == 409
    assert client.post(f"/api/engagements/{eid}/reports/pretest/approve", headers=lead).status_code == 200
    assert client.post(f"/api/engagements/{eid}/report-links", headers=lead, json=body).status_code == 409
    assert client.post(f"/api/engagements/{eid}/reports/pretest/approve", headers=reviewer).status_code == 200

    r = client.post(f"/api/engagements/{eid}/report-links", headers=lead, json=body)
    assert r.status_code == 201, r.text
    created = r.json()
    assert created["access_code"] and created["share_url"].startswith("/share.html?token=")
    assert created["token"] in created["share_url"]
    assert created["download_count"] == 0 and created["max_downloads"] == 2
    assert client.post(f"/api/engagements/{eid}/report-links", headers=lead,
                       json={**body, "expires_at": "2020-01-01T00:00:00"}).status_code == 422
    assert client.post(f"/api/engagements/{eid}/report-links", headers=lead,
                       json={**body, "access_code": "123"}).status_code == 422
    listed = client.get(f"/api/engagements/{eid}/report-links", headers=lead)
    assert listed.status_code == 200 and any(x["id"] == created["id"] for x in listed.json())
    assert client.get(f"/api/engagements/{eid}/report-links", headers=tester).status_code == 403


def test_report_link_download_quota_revoke_expiry_and_audit(client, tokens):
    eid = mk_engagement(client, tokens, name="Report Link Download")
    lead, reviewer = tokens["lead"], tokens["reviewer"]
    _approve_report(client, tokens, eid)
    r = client.post(f"/api/engagements/{eid}/report-links", headers=lead, json={
        "report_kind": "pretest", "expires_in_hours": 2, "max_downloads": 1, "access_code": "rahasia123",
    })
    assert r.status_code == 201, r.text
    link = r.json()
    token = link["token"]
    assert client.post(f"/api/public/report-links/{token}/download", json={"access_code": "salah"}).status_code == 403
    dl = client.post(f"/api/public/report-links/{token}/download", json={"access_code": "rahasia123"})
    assert dl.status_code == 200, dl.text
    assert dl.content.startswith(b"PK") and "laporan-final" in dl.headers.get("content-disposition", "")
    assert client.post(f"/api/public/report-links/{token}/download", json={"access_code": "rahasia123"}).status_code == 410

    r2 = client.post(f"/api/engagements/{eid}/report-links", headers=lead, json={
        "report_kind": "pretest", "expires_in_hours": 2, "max_downloads": 5,
    })
    assert r2.status_code == 201
    link2 = r2.json()
    assert client.delete(f"/api/engagements/{eid}/report-links/{link2['id']}", headers=lead).status_code == 204
    assert client.post(f"/api/public/report-links/{link2['token']}/download",
                       json={"access_code": link2["access_code"]}).status_code == 410

    r3 = client.post(f"/api/engagements/{eid}/report-links", headers=lead, json={
        "report_kind": "pretest", "expires_in_hours": 2, "max_downloads": 5,
    })
    assert r3.status_code == 201
    link3 = r3.json()
    with SessionLocal() as db:
        row = db.get(ReportShareLink, link3["id"])
        row.expires_at = utcnow() - timedelta(minutes=1)
        db.commit()
    assert client.post(f"/api/public/report-links/{link3['token']}/download",
                       json={"access_code": link3["access_code"]}).status_code == 410

    audit = client.get("/api/audit?limit=100", headers=lead).json()
    actions = {a["action"] for a in audit}
    assert "report_link_created" in actions
    assert "report_link_downloaded" in actions
    assert "report_link_revoked" in actions
