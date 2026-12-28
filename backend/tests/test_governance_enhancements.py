from datetime import date, timedelta

from conftest import mk_engagement


def _draft_engagement(client, tokens):
    lead = tokens["lead"]
    eid = client.post("/api/engagements", headers=lead, json={
        "name": "Kickoff Gate", "client": "Klien Fiktif", "scope": "gate.example",
        "start_date": "2026-01-01", "end_date": "2030-12-31", "roe_text": "RoE gate",
    }).json()["id"]
    client.put(f"/api/engagements/{eid}/members", headers=lead, json={
        "user_ids": [tokens["ids"]["tester"], tokens["ids"]["reviewer"]], "force": True, "override_reason": "fixture",
    })
    return eid


def test_decision_immutable_after_final(client, tokens):
    lead = tokens["lead"]
    eid = mk_engagement(client, tokens, name="Decision Immutable")
    r = client.post(f"/api/engagements/{eid}/decisions", headers=lead, json={
        "title": "Keputusan final", "decision": "Pakai staging", "rationale": "Aman", "impact": "Scope",
    })
    assert r.status_code == 201
    did = r.json()["id"]
    assert client.patch(f"/api/engagements/{eid}/decisions/{did}", headers=lead,
                        json={"status": "accepted"}).status_code == 200
    blocked = client.patch(f"/api/engagements/{eid}/decisions/{did}", headers=lead,
                           json={"decision": "Ubah isi"})
    assert blocked.status_code == 409


def test_kickoff_gate_and_signature_roles(client, tokens):
    lead, reviewer, tester = tokens["lead"], tokens["reviewer"], tokens["tester"]
    eid = _draft_engagement(client, tokens)
    kick = client.post(f"/api/engagements/{eid}/kickoff", headers=lead, json={"item": "Tanda tangan RoE"})
    assert kick.status_code == 201
    kid = kick.json()["id"]
    assert client.post(f"/api/engagements/{eid}/roe/approve", headers=lead).status_code == 200
    assert client.post(f"/api/engagements/{eid}/roe/approve", headers=reviewer).status_code == 200
    blocked = client.post(f"/api/engagements/{eid}/status", headers=lead, json={"status": "active"})
    assert blocked.status_code == 409 and "Kickoff" in blocked.json()["detail"]
    assert client.patch(f"/api/engagements/{eid}/kickoff/{kid}", headers=lead,
                        json={"status": "done"}).status_code == 200
    assert client.post(f"/api/engagements/{eid}/status", headers=lead,
                       json={"status": "active"}).status_code == 200

    mom = client.post(f"/api/engagements/{eid}/moms", headers=lead, json={
        "title": "Rapat Tanda Tangan", "meeting_date": "2026-01-15",
    }).json()["id"]
    assert client.post(f"/api/engagements/{eid}/moms/{mom}/sign", headers=tester,
                       json={"approver_role": "pm"}).status_code == 403
    assert client.post(f"/api/engagements/{eid}/moms/{mom}/sign", headers=lead,
                       json={"approver_role": "client"}).status_code == 403
    assert client.post(f"/api/engagements/{eid}/moms/{mom}/sign", headers=lead,
                       json={"approver_role": "pm"}).status_code == 200
    assert client.post(f"/api/engagements/{eid}/moms/{mom}/sign", headers=reviewer,
                       json={"approver_role": "client"}).status_code == 200


def test_mom_template_render(client, tokens):
    lead = tokens["lead"]
    eid = mk_engagement(client, tokens, name="MoM Template Render")
    tpl = client.post(f"/api/engagements/{eid}/mom-templates", headers=lead, json={
        "name": "Template Render", "content": "{{engagement}} | {{attendees}} | {{decisions}}",
        "placeholders": '["engagement","attendees","decisions"]', "version": 1, "status": "active",
    }).json()["id"]
    r = client.post(f"/api/engagements/{eid}/mom-templates/{tpl}/render", headers=lead, json={
        "engagement": "ACME", "attendees": "lead, tester", "decisions": "Lanjut",
    })
    assert r.status_code == 200, r.text
    assert r.json()["content"] == "ACME | lead, tester | Lanjut"


def test_meeting_schedule_sweep_creates_mom_from_open_items(client, tokens):
    lead = tokens["lead"]
    eid = mk_engagement(client, tokens, name="Meeting Sweep")
    today = date.today()
    schedule = client.post(f"/api/engagements/{eid}/meeting-schedules", headers=lead, json={
        "title": "Weekly Auto", "meeting_type": "weekly_sync",
        "schedule_cron": "0 9 * * 1", "next_meeting_date": today.isoformat(), "is_active": True,
    })
    assert schedule.status_code == 201, schedule.text
    sid = schedule.json()["id"]
    assert client.post(f"/api/engagements/{eid}/tickets", headers=lead, json={
        "title": "Tindak lanjut otomatis", "type": "task", "priority": "high",
    }).status_code == 201
    swept = client.post("/api/automation/meeting-sweep", headers=lead)
    assert swept.status_code == 200, swept.text
    assert swept.json()["created"] >= 1
    moms = client.get(f"/api/engagements/{eid}/moms", headers=lead).json()
    assert any(m["title"] == "Weekly Auto" and "Open ticket" in m["agenda"] for m in moms)
    schedules = client.get(f"/api/engagements/{eid}/meeting-schedules", headers=lead).json()
    current = next(s for s in schedules if s["id"] == sid)
    assert current["next_meeting_date"] >= (today + timedelta(days=1)).isoformat()
