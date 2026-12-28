from conftest import VEC, mk_engagement


def _asset(client, eid, headers, asset_type="domain", value="app.example.test", in_scope=True):
    return client.post(f"/api/engagements/{eid}/scope-assets", headers=headers, json={
        "asset_type": asset_type, "value": value, "in_scope": in_scope,
    })


def _reactivate(client, tokens, eid):
    client.post(f"/api/engagements/{eid}/roe/approve", headers=tokens["lead"])
    client.post(f"/api/engagements/{eid}/roe/approve", headers=tokens["reviewer"])
    return client.post(f"/api/engagements/{eid}/status", headers=tokens["lead"], json={"status": "active"})


def test_scope_asset_crud_and_roe_reset(client, tokens):
    lead, tester, reviewer = tokens["lead"], tokens["tester"], tokens["reviewer"]
    eid = mk_engagement(client, tokens, name="Scope Asset CRUD")
    assert _asset(client, eid, tester).status_code == 403

    r = _asset(client, eid, lead, value="APP.Example.Test")
    assert r.status_code == 201, r.text
    aid = r.json()["id"]
    assert r.json()["value"] == "app.example.test" and r.json()["in_scope"] is True
    assert _asset(client, eid, lead, value="app.example.test").status_code == 409
    for asset_type, value in [("url", "https://app.example.test/login"), ("ip", "10.0.0.10"), ("cidr", "10.0.0.0/24")]:
        assert _asset(client, eid, lead, asset_type=asset_type, value=value).status_code == 201

    current = client.get(f"/api/engagements/{eid}", headers=lead).json()
    assert current["roe_approved"] is False and current["status"] == "draft"
    assert client.get(f"/api/engagements/{eid}/scope-assets", headers=tester).status_code == 200
    assert client.get(f"/api/engagements/{eid}/scope-assets/{aid}", headers=tester).status_code == 200

    assert _reactivate(client, tokens, eid).status_code == 200
    patched = client.patch(f"/api/engagements/{eid}/scope-assets/{aid}", headers=lead, json={"in_scope": False})
    assert patched.status_code == 200 and patched.json()["in_scope"] is False
    current = client.get(f"/api/engagements/{eid}", headers=lead).json()
    assert current["roe_approved"] is False and current["status"] == "draft"

    assert _reactivate(client, tokens, eid).status_code == 200
    assert client.delete(f"/api/engagements/{eid}/scope-assets/{aid}", headers=lead).status_code == 204
    current = client.get(f"/api/engagements/{eid}", headers=lead).json()
    assert current["roe_approved"] is False and current["status"] == "draft"
    audit = client.get("/api/audit?limit=100", headers=lead).json()
    assert any(a["action"] == "roe_approval_reset" for a in audit)


def test_scope_asset_validation_and_finding_target(client, tokens):
    lead, tester, reviewer = tokens["lead"], tokens["tester"], tokens["reviewer"]
    eid = mk_engagement(client, tokens, name="Scope Finding")
    other_eid = mk_engagement(client, tokens, name="Scope Lain")
    in_scope = _asset(client, eid, lead, value="app.scope.example").json()
    out_scope = _asset(client, eid, lead, value="prod.scope.example", in_scope=False).json()
    other_asset = _asset(client, other_eid, lead, value="other.scope.example").json()
    assert _reactivate(client, tokens, eid).status_code == 200
    assert client.get(f"/api/engagements/{eid}/scope-assets/{other_asset['id']}", headers=tester).status_code == 404

    payload = {
        "title": "Target validation", "description": "desc", "impact": "impact",
        "recommendation": "rec", "cvss_vector": VEC,
    }
    assert client.post(f"/api/engagements/{eid}/findings", headers=tester, json=payload).status_code == 422
    assert client.post(f"/api/engagements/{eid}/findings", headers=tester,
                       json={**payload, "target_asset_id": out_scope["id"]}).status_code == 422
    assert client.post(f"/api/engagements/{eid}/findings", headers=tester,
                       json={**payload, "target_asset_id": other_asset["id"]}).status_code == 422

    r = client.post(f"/api/engagements/{eid}/findings", headers=tester,
                    json={**payload, "target_asset_id": in_scope["id"]})
    assert r.status_code == 201, r.text
    finding = r.json()
    assert finding["target_asset_id"] == in_scope["id"]
    assert finding["target_asset"]["value"] == "app.scope.example"
    assert client.get(f"/api/findings/{finding['id']}", headers=tester).json()["target_asset_id"] == in_scope["id"]
    assert client.delete(f"/api/engagements/{eid}/scope-assets/{in_scope['id']}", headers=lead).status_code == 409

    # Alias asset_id tetap diterima untuk kompatibilitas kontrak.
    r = client.post(f"/api/engagements/{eid}/findings", headers=tester,
                    json={**payload, "title": "Alias target", "asset_id": in_scope["id"]})
    assert r.status_code == 201, r.text
    assert r.json()["target_asset_id"] == in_scope["id"]
