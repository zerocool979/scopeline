from conftest import PW, login, mk_engagement


def test_ticket_workflow_crud(client, tokens, eng):
    lead = tokens["lead"]
    tester = tokens["tester"]

    # list workflows (default created)
    r = client.get(f"/api/engagements/{eng}/ticket-workflow", headers=lead)
    assert r.status_code == 200, r.text
    assert len(r.json()) > 0

    # create custom workflow
    r = client.post(f"/api/engagements/{eng}/ticket-workflow", headers=lead, json={
        "from_status": "review",
        "to_status": "blocked",
        "allowed_roles": '["lead", "reviewer"]',
        "required_fields": '["reason"]',
        "condition_reason_required": True,
    })
    assert r.status_code == 201, r.text
    wid = r.json()["id"]
    assert r.json()["from_status"] == "review"
    assert r.json()["to_status"] == "blocked"

    # tester cannot create workflow (not STAFF)
    r = client.post(f"/api/engagements/{eng}/ticket-workflow", headers=tester, json={
        "from_status": "todo",
        "to_status": "done",
    })
    assert r.status_code == 403

    # update workflow
    r = client.patch(f"/api/engagements/{eng}/ticket-workflow/{wid}", headers=lead,
                     json={"condition_reason_required": False})
    assert r.status_code == 200
    assert r.json()["condition_reason_required"] is False

    # delete workflow
    r = client.delete(f"/api/engagements/{eng}/ticket-workflow/{wid}", headers=lead)
    assert r.status_code == 204


def test_ticket_workflow_transition(client, tokens, eng):
    lead = tokens["lead"]
    tester = tokens["tester"]
    ids = tokens["ids"]

    # create ticket
    r = client.post(f"/api/engagements/{eng}/tickets", headers=lead, json={
        "title": "Tiket uji workflow",
        "description": "Deskripsi tiket",
        "type": "task",
        "priority": "high",
        "assignee_id": ids["tester"],
    })
    assert r.status_code == 201, r.text
    tid = r.json()["id"]
    assert r.json()["status"] == "todo"

    # transition todo -> in_progress by tester
    r = client.post(f"/api/engagements/{eng}/ticket-workflow/tickets/{tid}/transition", headers=tester,
                    json={"to_status": "in_progress", "reason": "Mulai penanganan"})
    assert r.status_code == 200, r.text

    # transition in_progress -> review by tester
    r = client.post(f"/api/engagements/{eng}/ticket-workflow/tickets/{tid}/transition", headers=tester,
                    json={"to_status": "review", "reason": "Siap direview"})
    assert r.status_code == 200, r.text

    # transition review -> blocked by tester (reason required)
    r = client.post(f"/api/engagements/{eng}/ticket-workflow/tickets/{tid}/transition", headers=tester,
                    json={"to_status": "blocked", "reason": "Butuh klarifikasi"})
    assert r.status_code == 200, r.text

    # transition blocked -> in_progress by tester (to reset state)
    r = client.post(f"/api/engagements/{eng}/ticket-workflow/tickets/{tid}/transition", headers=tester,
                    json={"to_status": "in_progress", "reason": "Dapat klarifikasi"})
    assert r.status_code == 200, r.text

    # transition in_progress -> review by tester
    r = client.post(f"/api/engagements/{eng}/ticket-workflow/tickets/{tid}/transition", headers=tester,
                    json={"to_status": "review", "reason": "Siap direview lagi"})
    assert r.status_code == 200, r.text

    # transition review -> blocked without reason should fail
    r = client.post(f"/api/engagements/{eng}/ticket-workflow/tickets/{tid}/transition", headers=lead,
                    json={"to_status": "blocked", "reason": ""})
    assert r.status_code == 422


def test_sla_policy_crud(client, tokens, eng):
    lead = tokens["lead"]

    # list SLA policies (default created)
    r = client.get(f"/api/engagements/{eng}/sla-policies", headers=lead)
    assert r.status_code == 200, r.text
    assert len(r.json()) > 0

    # create SLA policy
    r = client.post(f"/api/engagements/{eng}/sla-policies", headers=lead, json={
        "ticket_type": "task",
        "priority": "urgent",
        "response_hours": 2,
        "resolve_hours": 4,
        "breach_action": "escalate",
        "escalate_to_role": "lead",
    })
    assert r.status_code == 201, r.text
    pid = r.json()["id"]
    assert r.json()["response_hours"] == 2
    assert r.json()["resolve_hours"] == 4

    # filter by priority
    r = client.get(f"/api/engagements/{eng}/sla-policies?priority=urgent", headers=lead)
    assert r.status_code == 200
    assert all(p["priority"] == "urgent" for p in r.json())

    # update SLA policy
    r = client.patch(f"/api/engagements/{eng}/sla-policies/{pid}", headers=lead,
                     json={"resolve_hours": 6})
    assert r.status_code == 200
    assert r.json()["resolve_hours"] == 6

    # delete SLA policy
    r = client.delete(f"/api/engagements/{eng}/sla-policies/{pid}", headers=lead)
    assert r.status_code == 204


def test_ticket_sla(client, tokens, eng):
    lead = tokens["lead"]

    # create ticket first
    r = client.post(f"/api/engagements/{eng}/tickets", headers=lead, json={
        "title": "Tiket SLA uji",
        "type": "task",
        "priority": "high",
    })
    assert r.status_code == 201
    tid = r.json()["id"]

    # init SLA
    r = client.post(f"/api/engagements/{eng}/sla-policies/tickets/{tid}/sla", headers=lead)
    assert r.status_code == 201, r.text
    assert r.json()["ticket_id"] == tid
    assert r.json()["response_due_at"] is not None
    assert r.json()["resolve_due_at"] is not None

    # get SLA
    r = client.get(f"/api/engagements/{eng}/sla-policies/tickets/{tid}", headers=lead)
    assert r.status_code == 200
    assert r.json()["ticket_id"] == tid


def test_ticket_template_crud(client, tokens, eng):
    lead = tokens["lead"]

    # create template
    r = client.post(f"/api/engagements/{eng}/ticket-templates", headers=lead, json={
        "name": "Template Penetrasi Web",
        "description": "Templat untuk tes penetrasi web aplikasi",
        "type": "task",
        "priority": "high",
        "labels": "web,penetration",
        "is_recurring": False,
    })
    assert r.status_code == 201, r.text
    tid = r.json()["id"]
    assert r.json()["name"] == "Template Penetrasi Web"

    # list templates
    r = client.get(f"/api/engagements/{eng}/ticket-templates", headers=lead)
    assert r.status_code == 200
    assert any(t["id"] == tid for t in r.json())

    # get template
    r = client.get(f"/api/engagements/{eng}/ticket-templates/{tid}", headers=lead)
    assert r.status_code == 200
    assert r.json()["name"] == "Template Penetrasi Web"

    # update template
    r = client.patch(f"/api/engagements/{eng}/ticket-templates/{tid}", headers=lead,
                     json={"priority": "urgent"})
    assert r.status_code == 200
    assert r.json()["priority"] == "urgent"

    # instantiate template to create template (re-activate first)
    r = client.patch(f"/api/engagements/{eng}/ticket-templates/{tid}", headers=lead,
                     json={"status": "active"})
    assert r.status_code == 200
    r = client.post(f"/api/engagements/{eng}/ticket-templates/{tid}/instantiate", headers=lead, json={
        "title": "Tiket dari template",
        "description": "Deskripsi dari template",
    })
    assert r.status_code == 201, r.text
    assert r.json()["title"] == "Tiket dari template"

    # delete template
    r = client.delete(f"/api/engagements/{eng}/ticket-templates/{tid}", headers=lead)
    assert r.status_code == 204


def test_worklog_crud(client, tokens, eng):
    lead = tokens["lead"]
    tester = tokens["tester"]

    # create ticket first
    r = client.post(f"/api/engagements/{eng}/tickets", headers=tester, json={
        "title": "Tiket untuk worklog",
        "type": "task",
        "priority": "medium",
        "assignee_id": tokens["ids"]["tester"],
    })
    assert r.status_code == 201
    tid = r.json()["id"]

    # create worklog
    r = client.post(f"/api/engagements/{eng}/worklogs", headers=tester, json={
        "entity_type": "ticket",
        "entity_id": tid,
        "activity": "investigation",
        "description": "Menyelidiki kerentanan XSS",
        "started_at": "2026-01-01T09:00:00",
        "stopped_at": "2026-01-01T10:30:00",
        "duration_minutes": 90,
        "is_billable": True,
    })
    assert r.status_code == 201, r.text
    wid = r.json()["id"]
    assert r.json()["activity"] == "investigation"
    assert r.json()["duration_minutes"] == 90

    # list worklogs
    r = client.get(f"/api/engagements/{eng}/worklogs", headers=lead)
    assert r.status_code == 200
    assert any(w["id"] == wid for w in r.json())

    # filter by entity
    r = client.get(f"/api/engagements/{eng}/worklogs?entity_type=ticket&entity_id={tid}", headers=lead)
    assert r.status_code == 200
    assert all(w["entity_type"] == "ticket" and w["entity_id"] == tid for w in r.json())

    # stop worklog (already stopped, should fail)
    r = client.post(f"/api/engagements/{eng}/worklogs/{wid}/stop", headers=tester)
    assert r.status_code == 409

    # update worklog
    r = client.patch(f"/api/engagements/{eng}/worklogs/{wid}", headers=tester,
                     json={"activity": "testing", "description": "Updated desc"})
    assert r.status_code == 200
    assert r.json()["activity"] == "testing"

    # delete worklog
    r = client.delete(f"/api/engagements/{eng}/worklogs/{wid}", headers=tester)
    assert r.status_code == 204


def test_worklog_summary(client, tokens, eng):
    lead = tokens["lead"]
    tester = tokens["tester"]

    # create ticket and worklogs
    r = client.post(f"/api/engagements/{eng}/tickets", headers=tester, json={
        "title": "Tiket summary uji",
        "type": "task",
        "priority": "low",
        "assignee_id": tokens["ids"]["tester"],
    })
    assert r.status_code == 201
    tid = r.json()["id"]

    for i in range(3):
        client.post(f"/api/engagements/{eng}/worklogs", headers=tester, json={
            "entity_type": "ticket",
            "entity_id": tid,
            "activity": "investigation",
            "description": f"Worklog {i}",
            "started_at": "2026-01-01T09:00:00",
            "stopped_at": "2026-01-01T10:00:00",
            "duration_minutes": 60,
            "is_billable": True,
        })

    # get summary
    r = client.get(f"/api/engagements/{eng}/worklogs/summary", headers=lead)
    assert r.status_code == 200
    assert r.json()["count"] == 3
    assert r.json()["total_minutes"] == 180
    assert r.json()["total_hours"] == 3.0


def test_bulk_actions(client, tokens, eng):
    lead = tokens["lead"]
    tester = tokens["tester"]
    ids = tokens["ids"]

    # create multiple tickets
    tids = []
    for i in range(3):
        r = client.post(f"/api/engagements/{eng}/tickets", headers=lead, json={
            "title": f"Bulk ticket {i}",
            "type": "task",
            "priority": "low",
            "assignee_id": ids["tester"],
        })
        assert r.status_code == 201
        tids.append(r.json()["id"])

    # bulk status change
    r = client.post(f"/api/engagements/{eng}/tickets/bulk", headers=lead, json={
        "ticket_ids": tids,
        "action": "status_change",
        "status": "in_progress",
        "reason": "Bulk update",
    })
    assert r.status_code == 200, r.text
    assert r.json()["processed"] == 3
    assert r.json()["failed"] == 0

    # verify
    r = client.get(f"/api/engagements/{eng}/tickets?status=in_progress", headers=lead)
    assert r.status_code == 200
    in_progress_ids = [t["id"] for t in r.json() if t["id"] in tids]
    assert len(in_progress_ids) == 3

    # bulk assign
    r = client.post(f"/api/engagements/{eng}/tickets/bulk", headers=lead, json={
        "ticket_ids": tids[:2],
        "action": "assign",
        "assignee_id": ids["lead"],
    })
    assert r.status_code == 200
    assert r.json()["processed"] == 2

    # bulk delete
    r = client.post(f"/api/engagements/{eng}/tickets/bulk", headers=lead, json={
        "ticket_ids": tids[:1],
        "action": "delete",
    })
    assert r.status_code == 200
    assert r.json()["processed"] == 1


def test_auto_close_ticket_on_retest(client, tokens, eng):
    lead = tokens["lead"]
    tester = tokens["tester"]
    VEC = "CVSS:4.0/AV:N/AC:L/AT:N/PR:N/UI:N/VC:H/VI:H/VA:H/SC:H/SI:H/SA:N"

    # create finding
    r = client.post(f"/api/engagements/{eng}/findings", headers=tester, json={
        "title": "XSS untuk auto-close",
        "description": "Input tidak tersaring",
        "impact": "Akun bisa diambil alih",
        "recommendation": "Encoding output",
        "cvss_vector": VEC,
    })
    assert r.status_code == 201
    fid = r.json()["id"]

    # create ticket linked to finding
    r = client.post(f"/api/engagements/{eng}/tickets", headers=lead, json={
        "title": "Tiket untuk XSS",
        "type": "task",
        "priority": "high",
        "finding_id": fid,
    })
    assert r.status_code == 201
    tid = r.json()["id"]

    # verify ticket is open
    r = client.get(f"/api/tickets/{tid}", headers=lead)
    assert r.status_code == 200
    assert r.json()["status"] == "todo"

    # record retest passed
    r = client.post(f"/api/findings/{fid}/retests", headers=tester, json={
        "result": "passed",
        "tested_at": "2026-01-15",
        "notes": "Telah diperbaiki",
    })
    assert r.status_code == 201, r.text

    # verify ticket auto-closed
    r = client.get(f"/api/tickets/{tid}", headers=lead)
    assert r.status_code == 200
    assert r.json()["status"] == "done"
