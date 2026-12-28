import json
import time

from conftest import VEC, mk_engagement


def _finding(client, headers, eid, title="Temuan otomasi"):
    r = client.post(f"/api/engagements/{eid}/findings", headers=headers, json={
        "title": title,
        "description": "Deskripsi",
        "impact": "Dampak",
        "recommendation": "Rekomendasi",
        "cvss_vector": VEC,
    })
    assert r.status_code == 201, r.text
    return r.json()


def test_mom_action_items_auto_ticket(client, tokens):
    lead = tokens["lead"]
    eid = mk_engagement(client, tokens, name="MoM Otomatis")
    action_items = json.dumps([
        {
            "title": "Perbaiki header keamanan",
            "description": "Tambahkan CSP dan HSTS",
            "assignee_id": tokens["ids"]["tester"],
            "priority": "high",
            "due": "2030-01-01",
        }
    ])
    r = client.post(f"/api/engagements/{eid}/moms", headers=lead, json={
        "title": "Rapat tindak lanjut",
        "meeting_date": "2026-02-01",
        "attendees": "lead, tester",
        "agenda": "Tindak lanjut temuan",
        "decisions": "Perbaiki segera",
        "action_items": action_items,
        "attachments": "",
    })
    assert r.status_code == 201, r.text
    mid = r.json()["id"]
    actions = client.get(f"/api/engagements/{eid}/action-items?mom_id={mid}", headers=lead).json()
    assert len(actions) == 1
    action = actions[0]
    assert action["ticket_id"] is not None
    ticket = client.get(f"/api/tickets/{action['ticket_id']}", headers=lead).json()
    assert ticket["title"] == "Perbaiki header keamanan"
    assert ticket["linked_mom_id"] == mid
    assert ticket["assignee_id"] == tokens["ids"]["tester"]
    assert ticket["priority"] == "high"


def test_direct_message_conversation_idor(client, tokens):
    lead = tokens["lead"]
    writer = tokens["writer"]
    tester = tokens["tester"]
    r = client.post("/api/direct-messages", headers=lead, json={
        "recipient_id": tokens["ids"]["tester"],
        "body": "Pesan rahasia untuk tester",
    })
    assert r.status_code == 201, r.text
    cid = r.json()["conversation_id"]
    assert client.get("/api/direct-messages", headers=tester, params={"conversation_id": cid}).status_code == 200
    assert client.get("/api/direct-messages", headers=writer, params={"conversation_id": cid}).status_code == 403


def test_retest_round_idor_and_auto_regression(client, tokens):
    tester = tokens["tester"]
    tester2 = tokens["tester2"]
    eid_a = mk_engagement(client, tokens, name="Engagement A")
    eid_b = mk_engagement(client, tokens, members=("tester2", "reviewer", "writer"), name="Engagement B")
    finding = _finding(client, tester2, eid_b, title="Temuan B")
    r = client.post(f"/api/findings/{finding['id']}/retests", headers=tester2, json={
        "result": "passed", "tested_at": "2026-03-01", "notes": "lulus",
    })
    assert r.status_code == 201, r.text
    retest_id = r.json()["retests"][0]["id"]
    # tester anggota A tidak boleh membaca retest finding di engagement B.
    assert client.get(
        f"/api/engagements/{eid_a}/findings/{finding['id']}/retests/{retest_id}", headers=tester
    ).status_code == 404
    checks = client.get(
        f"/api/engagements/{eid_b}/regression-checks", headers=tester2, params={"finding_id": finding["id"]}
    ).json()
    assert any(c["retest_round_id"] == retest_id and c["status"] == "pending" for c in checks)


def test_change_request_requires_two_distinct_roles(client, tokens):
    lead = tokens["lead"]
    reviewer = tokens["reviewer"]
    eid = mk_engagement(client, tokens, name="Change Request")
    r = client.post(f"/api/engagements/{eid}/change-requests", headers=lead, json={
        "title": "Perubahan scope", "scope_after": "uat.example", "reason": "uji UAT",
    })
    assert r.status_code == 201, r.text
    cid = r.json()["id"]
    first = client.post(f"/api/engagements/{eid}/change-requests/{cid}/action", headers=lead,
                        json={"action": "approve"})
    assert first.status_code == 200 and first.json()["status"] == "proposed"
    duplicate = client.post(f"/api/engagements/{eid}/change-requests/{cid}/action", headers=lead,
                            json={"action": "approve"})
    assert duplicate.status_code == 409
    second = client.post(f"/api/engagements/{eid}/change-requests/{cid}/action", headers=reviewer,
                         json={"action": "approve"})
    assert second.status_code == 200 and second.json()["status"] == "approved"


def test_auto_remediation_on_finding_approval(client, tokens):
    tester = tokens["tester"]
    reviewer = tokens["reviewer"]
    eid = mk_engagement(client, tokens, name="Remediasi Otomatis")
    finding = _finding(client, tester, eid, title="XSS Reflektif")
    assert client.post(f"/api/findings/{finding['id']}/review", headers=tester,
                       json={"action": "submit", "note": "siap review"}).status_code == 200
    approved = client.post(f"/api/findings/{finding['id']}/review", headers=reviewer,
                           json={"action": "approve", "note": "disetujui"})
    assert approved.status_code == 200 and approved.json()["review_status"] == "approved"
    remediation = client.get(f"/api/engagements/{eid}/remediation-tickets", headers=reviewer).json()
    matches = [r for r in remediation if r["finding_id"] == finding["id"]]
    assert len(matches) == 1
    assert matches[0]["title"].startswith("Perbaiki:")
    assert matches[0]["status"] == "open"


def test_sla_sweep_breach_and_escalation(client, tokens):
    lead = tokens["lead"]
    eid = mk_engagement(client, tokens, name="SLA Otomatis")
    policy = client.post(f"/api/engagements/{eid}/sla-policies", headers=lead, json={
        "ticket_type": "client_query", "priority": "urgent", "response_hours": 0,
        "resolve_hours": 0, "breach_action": "escalate", "escalate_to_role": "lead",
    })
    assert policy.status_code == 201, policy.text
    ticket = client.post(f"/api/engagements/{eid}/tickets", headers=lead, json={
        "title": "Klien bertanya status", "type": "client_query", "priority": "urgent",
    })
    assert ticket.status_code == 201, ticket.text
    tid = ticket.json()["id"]
    sla = client.post(f"/api/engagements/{eid}/sla-policies/tickets/{tid}/sla", headers=lead)
    assert sla.status_code == 201, sla.text
    time.sleep(0.02)
    swept = client.post(f"/api/engagements/{eid}/sla-policies/sweep", headers=lead)
    assert swept.status_code == 200, swept.text
    result = swept.json()
    assert result["response_breached"] >= 1 and result["resolve_breached"] >= 1
    assert result["escalated"] >= 1 and result["notifications"] >= 1
    current = client.get(f"/api/engagements/{eid}/sla-policies/tickets/{tid}", headers=lead).json()
    assert current["response_breached"] is True and current["resolve_breached"] is True
    assert current["escalation_count"] >= 1
    notifications = client.get("/api/notifications?kind=sla", headers=lead).json()
    assert any(n["entity_type"] == "ticket" and n["entity_id"] == tid for n in notifications)


def test_review_signoff_detects_drift(client, tokens):
    lead = tokens["lead"]
    reviewer = tokens["reviewer"]
    tester = tokens["tester"]
    eid = mk_engagement(client, tokens, name="Review Signoff")
    finding = _finding(client, tester, eid, title="IDOR Profil")
    r = client.post(f"/api/engagements/{eid}/review-rounds", headers=lead, json={
        "entity_type": "finding", "entity_id": finding["id"], "round_no": 1,
        "decision": "changes_requested", "reason_category": "wording", "feedback": "Perjelas",
    })
    assert r.status_code == 201, r.text
    rid = r.json()["id"]
    assert client.post(f"/api/engagements/{eid}/review-rounds/{rid}/sign-off", headers=reviewer).status_code == 200
    assert client.patch(f"/api/findings/{finding['id']}", headers=tester,
                        json={"title": "IDOR Profil (revisi)"}).status_code == 200
    drift = client.post(f"/api/engagements/{eid}/review-rounds/{rid}/sign-off", headers=reviewer)
    assert drift.status_code == 409
    fresh = client.post(f"/api/engagements/{eid}/review-rounds", headers=lead, json={
        "entity_type": "finding", "entity_id": finding["id"], "round_no": 2,
        "decision": "approved", "reason_category": "", "feedback": "Sesuai",
    })
    assert fresh.status_code == 201
    assert client.post(
        f"/api/engagements/{eid}/review-rounds/{fresh.json()['id']}/sign-off", headers=reviewer
    ).status_code == 200
