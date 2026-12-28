from conftest import PW, login, mk_engagement


def test_review_queue_crud(client, tokens, eng):
    lead = tokens["lead"]
    tester = tokens["tester"]

    # create review queue
    r = client.post(f"/api/engagements/{eng}/review-queues", headers=lead, json={
        "entity_type": "finding",
        "entity_id": 1,
        "reviewer_id": tokens["ids"]["reviewer"],
        "status": "pending",
        "priority": "high",
        "age_days": 2,
        "review_round": 1,
    })
    assert r.status_code == 201, r.text
    rq_id = r.json()["id"]
    assert r.json()["status"] == "pending"
    assert r.json()["priority"] == "high"

    # tester cannot create review queue
    r = client.post(f"/api/engagements/{eng}/review-queues", headers=tester, json={
        "entity_type": "finding",
        "entity_id": 2,
    })
    assert r.status_code == 403

    # list review queues
    r = client.get(f"/api/engagements/{eng}/review-queues", headers=lead)
    assert r.status_code == 200
    assert any(rq["id"] == rq_id for rq in r.json())

    # filter by status
    r = client.get(f"/api/engagements/{eng}/review-queues?status=pending", headers=lead)
    assert r.status_code == 200
    assert all(rq["status"] == "pending" for rq in r.json())

    # update review queue
    r = client.patch(f"/api/engagements/{eng}/review-queues/{rq_id}", headers=lead,
                     json={"status": "in_review", "priority": "urgent"})
    assert r.status_code == 200
    assert r.json()["status"] == "in_review"
    assert r.json()["priority"] == "urgent"

    # four-eyes dashboard
    r = client.get(f"/api/engagements/{eng}/review-queues/dashboard", headers=lead)
    assert r.status_code == 200
    assert r.json()["engagement_id"] == eng
    assert "total_queues" in r.json()
    assert "by_reviewer" in r.json()
    assert "by_status" in r.json()

    # delete review queue
    r = client.delete(f"/api/engagements/{eng}/review-queues/{rq_id}", headers=lead)
    assert r.status_code == 204


def test_review_suggestion_crud(client, tokens, eng):
    lead = tokens["lead"]
    tester = tokens["tester"]

    # create review suggestion
    r = client.post(f"/api/engagements/{eng}/review-suggestions", headers=lead, json={
        "entity_type": "finding",
        "entity_id": 1,
        "field_name": "description",
        "original_text": "Original description text",
        "suggested_text": "Improved description text",
        "diff_hunks": "[{\"old\": \"Original\", \"new\": \"Improved\"}]",
    })
    assert r.status_code == 201, r.text
    rs_id = r.json()["id"]
    assert r.json()["status"] == "pending"
    assert r.json()["field_name"] == "description"

    # tester cannot create review suggestion
    r = client.post(f"/api/engagements/{eng}/review-suggestions", headers=tester, json={
        "entity_type": "finding",
        "entity_id": 2,
        "field_name": "description",
    })
    assert r.status_code == 403

    # list review suggestions
    r = client.get(f"/api/engagements/{eng}/review-suggestions", headers=lead)
    assert r.status_code == 200
    assert any(rs["id"] == rs_id for rs in r.json())

    # update review suggestion
    r = client.patch(f"/api/engagements/{eng}/review-suggestions/{rs_id}", headers=lead,
                     json={"review_note": "Looks good"})
    assert r.status_code == 200
    assert r.json()["review_note"] == "Looks good"

    # accept suggestion
    r = client.post(f"/api/engagements/{eng}/review-suggestions/{rs_id}/action", headers=tokens["reviewer"],
                    json={"action": "accept", "review_note": "Accepted with minor edits"})
    assert r.status_code == 200
    assert r.json()["status"] == "accepted"
    assert r.json()["reviewed_by_id"] == tokens["ids"]["reviewer"]

    # delete review suggestion
    r = client.delete(f"/api/engagements/{eng}/review-suggestions/{rs_id}", headers=lead)
    assert r.status_code == 204


def test_review_checklist_crud(client, tokens, eng):
    lead = tokens["lead"]
    tester = tokens["tester"]

    # create review checklist
    r = client.post(f"/api/engagements/{eng}/review-checklists", headers=lead, json={
        "entity_type": "finding",
        "entity_id": 1,
        "checklist_type": "cvss",
        "item_name": "CVSS v4.0 vector validation",
        "is_required": True,
        "is_passed": True,
        "notes": "CVSS vector verified",
    })
    assert r.status_code == 201, r.text
    rc_id = r.json()["id"]
    assert r.json()["item_name"] == "CVSS v4.0 vector validation"
    assert r.json()["is_passed"] is True

    # tester cannot create review checklist
    r = client.post(f"/api/engagements/{eng}/review-checklists", headers=tester, json={
        "entity_type": "finding",
        "entity_id": 2,
        "checklist_type": "evidence",
        "item_name": "Evidence completeness",
    })
    assert r.status_code == 403

    # list review checklists
    r = client.get(f"/api/engagements/{eng}/review-checklists", headers=lead)
    assert r.status_code == 200
    assert any(rc["id"] == rc_id for rc in r.json())

    # filter by checklist_type
    r = client.get(f"/api/engagements/{eng}/review-checklists?checklist_type=cvss", headers=lead)
    assert r.status_code == 200
    assert all(rc["checklist_type"] == "cvss" for rc in r.json())

    # update review checklist
    r = client.patch(f"/api/engagements/{eng}/review-checklists/{rc_id}", headers=lead,
                     json={"is_passed": False, "notes": "Needs re-verification"})
    assert r.status_code == 200
    assert r.json()["is_passed"] is False
    assert r.json()["notes"] == "Needs re-verification"

    # delete review checklist
    r = client.delete(f"/api/engagements/{eng}/review-checklists/{rc_id}", headers=lead)
    assert r.status_code == 204


def test_direct_message_crud(client, tokens, eng):
    lead = tokens["lead"]
    tester = tokens["tester"]
    ids = tokens["ids"]

    # send direct message
    r = client.post("/api/direct-messages", headers=lead, json={
        "recipient_id": ids["tester"],
        "body": "Hello tester, let's discuss the finding",
    })
    assert r.status_code == 201, r.text
    mid = r.json()["id"]
    cid = r.json()["conversation_id"]
    assert r.json()["body"] == "Hello tester, let's discuss the finding"
    assert cid == f"{min(ids['lead'], ids['tester'])}_{max(ids['lead'], ids['tester'])}"

    # list direct messages
    r = client.get("/api/direct-messages", headers=lead)
    assert r.status_code == 200
    assert any(m["id"] == mid for m in r.json())

    # filter by conversation
    r = client.get(f"/api/direct-messages?conversation_id={cid}", headers=lead)
    assert r.status_code == 200
    assert all(m["conversation_id"] == cid for m in r.json())

    # filter by with_user
    r = client.get(f"/api/direct-messages?with_user={ids['tester']}", headers=lead)
    assert r.status_code == 200
    assert all(m["conversation_id"] == f"{min(ids['lead'], ids['tester'])}_{max(ids['lead'], ids['tester'])}" for m in r.json())

    # get direct message
    r = client.get(f"/api/direct-messages/{mid}", headers=lead)
    assert r.status_code == 200
    assert r.json()["id"] == mid

    # tester cannot read lead's message they are not part of
    # Create a message between lead and reviewer, then tester tries to read
    r2 = client.post("/api/direct-messages", headers=lead, json={
        "recipient_id": ids["reviewer"],
        "body": "Secret message to reviewer",
    })
    assert r2.status_code == 201
    mid2 = r2.json()["id"]
    r = client.get(f"/api/direct-messages/{mid2}", headers=tester)
    assert r.status_code == 403

    # mark as read
    r = client.patch(f"/api/direct-messages/{mid}/read", headers=tokens["tester"])
    assert r.status_code == 200
    assert r.json()["read_at"] is not None

    # sender cannot mark as read
    r = client.patch(f"/api/direct-messages/{mid}/read", headers=lead)
    assert r.status_code == 403

    # delete direct message
    r = client.delete(f"/api/direct-messages/{mid}", headers=lead)
    assert r.status_code == 204


def test_auto_bot_notification_crud(client, tokens, eng):
    lead = tokens["lead"]

    # create auto bot notification
    r = client.post(f"/api/engagements/{eng}/auto-bot-notifications", headers=lead, json={
        "channel": f"#eng-{eng}-critical",
        "event_type": "finding_critical",
        "title": "Critical finding discovered",
        "body": "A critical severity finding has been discovered",
        "entity_type": "finding",
        "entity_id": 1,
    })
    assert r.status_code == 201, r.text
    n_id = r.json()["id"]
    assert r.json()["event_type"] == "finding_critical"
    assert r.json()["delivered"] is False

    # tester cannot create auto bot notification
    r = client.post(f"/api/engagements/{eng}/auto-bot-notifications", headers=tokens["tester"], json={
        "channel": f"#eng-{eng}-general",
        "event_type": "sla_breach",
        "title": "SLA breach",
    })
    assert r.status_code == 403

    # list auto bot notifications
    r = client.get(f"/api/engagements/{eng}/auto-bot-notifications", headers=lead)
    assert r.status_code == 200
    assert any(n["id"] == n_id for n in r.json())

    # filter by channel
    r = client.get(f"/api/engagements/{eng}/auto-bot-notifications?channel=#eng-{eng}-critical", headers=lead)
    assert r.status_code == 200
    assert all(n["channel"] == f"#eng-{eng}-critical" for n in r.json())

    # filter by event_type
    r = client.get(f"/api/engagements/{eng}/auto-bot-notifications?event_type=finding_critical", headers=lead)
    assert r.status_code == 200
    assert all(n["event_type"] == "finding_critical" for n in r.json())

    # mark as delivered
    r = client.patch(f"/api/engagements/{eng}/auto-bot-notifications/{n_id}/deliver", headers=lead)
    assert r.status_code == 200
    assert r.json()["delivered"] is True
    assert r.json()["delivered_at"] is not None

    # delete auto bot notification
    r = client.delete(f"/api/engagements/{eng}/auto-bot-notifications/{n_id}", headers=lead)
    assert r.status_code == 204
