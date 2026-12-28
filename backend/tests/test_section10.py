from conftest import PW, login, mk_engagement


def test_retest_round_crud(client, tokens, eng):
    """Test Remediation Ticket and Retest Round CRUD"""
    lead = tokens["lead"]
    tester = tokens["tester"]

    # Create a finding first
    r = client.post(f"/api/engagements/{eng}/findings", headers=tester, json={
        "title": "SQL Injection on login page",
        "description": "Login form is vulnerable to SQL injection",
        "impact": "Attacker can bypass authentication and access all user data",
        "recommendation": "Use parameterized queries",
        "cvss_vector": "CVSS:4.0/AV:N/AC:L/AT:N/PR:N/UI:N/VC:H/VI:H/VA:H/SC:H/SI:H/SA:N"
    })
    assert r.status_code == 201, r.text
    fid = r.json()["id"]

    # Create retest round for this finding
    r = client.post(f"/api/findings/{fid}/retests", headers=tester, json={
        "result": "passed",
        "tested_at": "2026-01-15",
        "notes": "Fix verified"
    })
    assert r.status_code == 201, r.text
    retest_id = r.json()["retests"][0]["id"]

    # Get retest round via findings endpoint
    r = client.get(f"/api/engagements/{eng}/retests/{retest_id}", headers=tester)
    assert r.status_code == 200
    assert r.json()["result"] == "passed"

    # List retest rounds for finding
    r = client.get(f"/api/engagements/{eng}/findings/{fid}/retests", headers=lead)
    assert r.status_code == 200
    assert len(r.json()) >= 1

    # Delete retest
    r = client.delete(f"/api/engagements/{eng}/retests/{retest_id}", headers=tester)
    assert r.status_code == 204


def test_fix_verification_matrix(client, tokens, eng):
    """Test Fix Verification Matrix"""
    lead = tokens["lead"]
    tester = tokens["tester"]

    # Create a finding first
    r = client.post(f"/api/engagements/{eng}/findings", headers=tester, json={
        "title": "XSS on search page",
        "description": "Search input is not sanitized",
        "impact": "Attacker can execute JavaScript in victim's browser",
        "recommendation": "Encode user input before rendering",
        "cvss_vector": "CVSS:4.0/AV:N/AC:L/AT:N/PR:N/UI:N/VC:L/VI:L/VA:N/SC:N/SI:N/SA:N"
    })
    assert r.status_code == 201
    fid = r.json()["id"]

    # Create retest
    r = client.post(f"/api/engagements/{eng}/findings/{fid}/retests", headers=tester, json={
        "result": "failed",
        "tested_at": "2026-01-15",
        "notes": "Fix not working"
    })
    assert r.status_code == 201
    retest_id = r.json()["id"]

    # Create fix verification
    r = client.post(f"/api/engagements/{eng}/fix-verification", headers=lead, json={
        "finding_id": fid,
        "round_no": 1,
        "status": "fixed",
        "verified_by_id": tokens["ids"]["tester"],
        "notes": "Developer claims fix is complete"
    })
    assert r.status_code == 201, r.text
    fv_id = r.json()["id"]
    assert r.json()["status"] == "fixed"

    # List fix verification matrix
    r = client.get(f"/api/engagements/{eng}/fix-verification", headers=lead)
    assert r.status_code == 200
    assert any(fv["id"] == fv_id for fv in r.json())

    # Update fix verification
    r = client.patch(f"/api/engagements/{eng}/fix-verification/{fv_id}", headers=lead, json={
        "status": "verified"
    })
    assert r.status_code == 200
    assert r.json()["status"] == "verified"

    # Delete fix verification
    r = client.delete(f"/api/engagements/{eng}/fix-verification/{fv_id}", headers=lead)
    assert r.status_code == 204


def test_regression_checks(client, tokens, eng):
    """Test Regression Check"""
    lead = tokens["lead"]
    tester = tokens["tester"]

    # Create a finding first
    r = client.post(f"/api/engagements/{eng}/findings", headers=tester, json={
        "title": "CSRF on settings page",
        "description": "Settings page is not sanitized",
        "impact": "Attacker can change user settings",
        "recommendation": "Add CSRF tokens to all forms",
        "cvss_vector": "CVSS:4.0/AV:N/AC:L/AT:N/PR:N/UI:N/VC:L/VI:L/VA:N/SC:N/SI:N/SA:N"
    })
    assert r.status_code == 201
    fid = r.json()["id"]

    # Create retest
    r = client.post(f"/api/engagements/{eng}/findings/{fid}/retests", headers=tester, json={
        "result": "passed",
        "tested_at": "2026-01-15",
        "notes": "Fix verified"
    })
    assert r.status_code == 201
    retest_id = r.json()["retests"][0]["id"]

    # Create regression check
    r = client.post(f"/api/engagements/{eng}/regression-checks", headers=tester, json={
        "finding_id": fid,
        "retest_round_id": retest_id,
        "round_no": 2,
        "status": "passed",
        "notes": "No regression detected"
    })
    assert r.status_code == 201, r.text
    rc_id = r.json()["id"]
    assert r.json()["status"] == "passed"

    # List regression checks
    r = client.get(f"/api/engagements/{eng}/regression-checks", headers=lead)
    assert r.status_code == 200
    assert any(rc["id"] == rc_id for rc in r.json())

    # Update regression check
    r = client.patch(f"/api/engagements/{eng}/regression-checks/{rc_id}", headers=lead, json={
        "status": "failed"
    })
    assert r.status_code == 200
    assert r.json()["status"] == "failed"

    # Delete regression check
    r = client.delete(f"/api/engagements/{eng}/regression-checks/{rc_id}", headers=lead)
    assert r.status_code == 204
