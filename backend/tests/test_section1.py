from conftest import PW, login, mk_engagement

VEC = "CVSS:4.0/AV:N/AC:L/AT:N/PR:N/UI:N/VC:H/VI:H/VA:H/SC:H/SI:H/SA:N"


def test_change_request_crud(client, tokens, eng):
    lead = tokens["lead"]
    tester = tokens["tester"]
    eid = mk_engagement(client, tokens, name="Change Request CR")

    # lead creates change request
    r = client.post(f"/api/engagements/{eid}/change-requests", headers=lead, json={
        "title": "Perubahan cakupan ke UAT",
        "description": "Tambahkan UAT sebagai target pengujian",
        "scope_before": "app.acme.example",
        "scope_after": "app.acme.example, uat.acme.example",
        "roe_before": "Hanya jam kerja",
        "roe_after": "Jam kerja + weekend UAT",
        "reason": "Kebutuhan klien untuk UAT",
    })
    assert r.status_code == 201, r.text
    cid = r.json()["id"]
    assert r.json()["status"] == "proposed"
    assert r.json()["requested_by_id"] == tokens["ids"]["lead"]

    # tester cannot create change request (not STAFF)
    r = client.post(f"/api/engagements/{eid}/change-requests", headers=tester, json={
        "title": "Tester coba buat",
    })
    assert r.status_code == 403

    # list change requests
    r = client.get(f"/api/engagements/{eid}/change-requests", headers=lead)
    assert r.status_code == 200
    assert any(c["id"] == cid for c in r.json())

    # update change request (only before approval)
    r = client.patch(f"/api/engagements/{eid}/change-requests/{cid}", headers=lead,
                     json={"title": "Perubahan cakupan ke UAT (revisi)"})
    assert r.status_code == 200
    assert r.json()["title"] == "Perubahan cakupan ke UAT (revisi)"

    # first approval (partial)
    r = client.post(f"/api/engagements/{eid}/change-requests/{cid}/action", headers=lead,
                    json={"action": "approve"})
    assert r.status_code == 200, r.text
    assert r.json()["status"] == "proposed"  # still proposed, awaiting second approver

    # second approval (full) - need reviewer; changes applied and RoE resets
    r = client.post(f"/api/engagements/{eid}/change-requests/{cid}/action", headers=tokens["reviewer"],
                    json={"action": "approve"})
    assert r.status_code == 200
    assert r.json()["status"] == "approved"
    assert r.json()["approved_at"] is not None
    detail = client.get(f"/api/engagements/{eid}", headers=lead).json()
    assert detail["scope"] == "app.acme.example, uat.acme.example"
    assert detail["roe_text"] == "Jam kerja + weekend UAT"
    assert detail["roe_approved"] is False and detail["status"] == "draft"
    diff = client.get(f"/api/engagements/{eid}/change-requests/{cid}/diff", headers=lead).json()
    assert all(ch["changed"] for ch in diff["changes"])

    # cannot approve again
    r = client.post(f"/api/engagements/{eid}/change-requests/{cid}/action", headers=lead,
                    json={"action": "approve"})
    assert r.status_code == 409

    # reject another change request
    r = client.post(f"/api/engagements/{eid}/change-requests", headers=lead, json={
        "title": "Akan ditolak",
        "scope_before": "", "scope_after": "", "roe_before": "", "roe_after": "",
    })
    assert r.status_code == 201
    cid2 = r.json()["id"]
    r = client.post(f"/api/engagements/{eid}/change-requests/{cid2}/action", headers=lead,
                    json={"action": "reject", "rejection_reason": "Tidak relevan"})
    assert r.status_code == 200
    assert r.json()["status"] == "rejected"
    assert r.json()["rejection_reason"] == "Tidak relevan"


def test_assets_crud(client, tokens, eng):
    lead = tokens["lead"]
    tester = tokens["tester"]
    ids = tokens["ids"]

    # lead creates asset
    r = client.post(f"/api/engagements/{eng}/assets", headers=lead, json={
        "name": "web.acme.example",
        "asset_type": "domain",
        "value": "web.acme.example",
        "in_scope": True,
        "owner_id": ids["tester"],
        "environment": "production",
        "criticality": "high",
    })
    assert r.status_code == 201, r.text
    aid = r.json()["id"]
    assert r.json()["asset_type"] == "domain"
    assert r.json()["in_scope"] is True

    # tester cannot create asset
    r = client.post(f"/api/engagements/{eng}/assets", headers=tester, json={
        "name": "tester asset", "asset_type": "domain", "value": "x.example",
    })
    assert r.status_code == 403

    # list assets with filters
    r = client.get(f"/api/engagements/{eng}/assets", headers=lead)
    assert r.status_code == 200
    assert len(r.json()) >= 1

    r = client.get(f"/api/engagements/{eng}/assets?in_scope=true", headers=lead)
    assert r.status_code == 200
    assert all(a["in_scope"] for a in r.json())

    r = client.get(f"/api/engagements/{eng}/assets?asset_type=domain", headers=lead)
    assert r.status_code == 200
    assert all(a["asset_type"] == "domain" for a in r.json())

    # update asset
    r = client.patch(f"/api/engagements/{eng}/assets/{aid}", headers=lead,
                     json={"criticality": "critical", "environment": "staging"})
    assert r.status_code == 200
    assert r.json()["criticality"] == "critical"
    assert r.json()["environment"] == "staging"

    # delete asset
    r = client.delete(f"/api/engagements/{eng}/assets/{aid}", headers=lead)
    assert r.status_code == 204


def test_roe_rules(client, tokens, eng):
    lead = tokens["lead"]

    # create RoE rule
    r = client.post(f"/api/engagements/{eng}/roe-rules", headers=lead, json={
        "active_hours": '{"start": "09:00", "end": "17:00", "days": ["Mon","Tue","Wed","Thu","Fri"]}',
        "ip_allowlist": '["10.0.0.0/8", "172.16.0.0/12"]',
        "prohibited_targets": '["DoS", "production"]',
        "auto_enforcement": True,
    })
    assert r.status_code == 201, r.text
    assert r.json()["auto_enforcement"] is True
    assert r.json()["version"] == 1

    # get RoE rule
    r = client.get(f"/api/engagements/{eng}/roe-rules", headers=lead)
    assert r.status_code == 200
    assert r.json()["auto_enforcement"] is True

    # duplicate creation rejected
    r = client.post(f"/api/engagements/{eng}/roe-rules", headers=lead, json={
        "active_hours": "{}", "ip_allowlist": "[]", "prohibited_targets": "[]",
    })
    assert r.status_code == 409

    # update RoE rule (version bump)
    r = client.patch(f"/api/engagements/{eng}/roe-rules", headers=lead, json={
        "auto_enforcement": False,
    })
    assert r.status_code == 200
    assert r.json()["auto_enforcement"] is False
    assert r.json()["version"] == 2


def test_stakeholders(client, tokens, eng):
    lead = tokens["lead"]
    tester = tokens["tester"]
    ids = tokens["ids"]

    # lead creates stakeholder
    r = client.post(f"/api/engagements/{eng}/stakeholders", headers=lead, json={
        "user_id": ids["tester"],
        "name": "Budi Santoso",
        "role": "Tester",
        "raci": "R",
        "email": "budi@acme.example",
        "phone": "+62812345678",
    })
    assert r.status_code == 201, r.text
    sid = r.json()["id"]
    assert r.json()["role"] == "Tester"
    assert r.json()["raci"] == "R"

    # tester cannot create stakeholder
    r = client.post(f"/api/engagements/{eng}/stakeholders", headers=tester, json={
        "name": "Tester coba", "role": "PM", "raci": "A",
    })
    assert r.status_code == 403

    # list stakeholders with filters
    r = client.get(f"/api/engagements/{eng}/stakeholders", headers=lead)
    assert r.status_code == 200
    assert len(r.json()) >= 1

    r = client.get(f"/api/engagements/{eng}/stakeholders?role=Tester", headers=lead)
    assert r.status_code == 200
    assert all(s["role"] == "Tester" for s in r.json())

    r = client.get(f"/api/engagements/{eng}/stakeholders?raci=R", headers=lead)
    assert r.status_code == 200
    assert all(s["raci"] == "R" for s in r.json())

    # update stakeholder
    r = client.patch(f"/api/engagements/{eng}/stakeholders/{sid}", headers=lead,
                     json={"raci": "A", "email": "budi.baru@acme.example"})
    assert r.status_code == 200
    assert r.json()["raci"] == "A"
    assert r.json()["email"] == "budi.baru@acme.example"

    # delete stakeholder
    r = client.delete(f"/api/engagements/{eng}/stakeholders/{sid}", headers=lead)
    assert r.status_code == 204
