from conftest import PW, login, mk_engagement

from app.database import SessionLocal
from app.models import Assignment


def test_skill_crud(client, tokens):
    lead = tokens["lead"]
    tester = tokens["tester"]

    # lead creates skill
    r = client.post("/api/skills", headers=lead, json={
        "name": "Web Penetration Testing",
        "category": "Web",
        "description": "Keahlian uji keamanan aplikasi web",
    })
    assert r.status_code == 201, r.text
    sid = r.json()["id"]
    assert r.json()["name"] == "Web Penetration Testing"
    assert r.json()["category"] == "Web"

    # tester cannot create skill (not STAFF)
    r = client.post("/api/skills", headers=tester, json={
        "name": "Tester skill",
    })
    assert r.status_code == 403

    # list skills
    r = client.get("/api/skills", headers=lead)
    assert r.status_code == 200
    assert any(s["id"] == sid for s in r.json())

    # filter by category
    r = client.get("/api/skills?category=Web", headers=lead)
    assert r.status_code == 200
    assert all(s["category"] == "Web" for s in r.json())

    # get skill
    r = client.get(f"/api/skills/{sid}", headers=lead)
    assert r.status_code == 200
    assert r.json()["name"] == "Web Penetration Testing"

    # update skill
    r = client.patch(f"/api/skills/{sid}", headers=lead,
                     json={"category": "Web API", "description": "Updated description"})
    assert r.status_code == 200
    assert r.json()["category"] == "Web API"
    assert r.json()["description"] == "Updated description"

    # delete skill
    r = client.delete(f"/api/skills/{sid}", headers=lead)
    assert r.status_code == 204


def test_user_skill_crud(client, tokens, eng):
    lead = tokens["lead"]
    tester = tokens["tester"]
    ids = tokens["ids"]

    # create skill first
    r = client.post("/api/skills", headers=lead, json={
        "name": "API Testing",
        "category": "API",
    })
    assert r.status_code == 201
    skill_id = r.json()["id"]

    # lead creates user skill
    r = client.post("/api/skills/users", headers=lead, json={
        "user_id": ids["tester"],
        "skill_id": skill_id,
        "proficiency": "expert",
    })
    assert r.status_code == 201, r.text
    us_id = r.json()["id"]
    assert r.json()["proficiency"] == "expert"

    # duplicate user skill rejected
    r = client.post("/api/skills/users", headers=lead, json={
        "user_id": ids["tester"],
        "skill_id": skill_id,
        "proficiency": "beginner",
    })
    assert r.status_code == 409

    # list user skills
    r = client.get("/api/skills/users", headers=lead)
    assert r.status_code == 200
    assert any(us["id"] == us_id for us in r.json())

    # filter by user
    r = client.get(f"/api/skills/users?user_id={ids['tester']}", headers=lead)
    assert r.status_code == 200
    assert all(us["user_id"] == ids["tester"] for us in r.json())

    # filter by skill
    r = client.get(f"/api/skills/users?skill_id={skill_id}", headers=lead)
    assert r.status_code == 200
    assert all(us["skill_id"] == skill_id for us in r.json())

    # get user skill with skill detail
    r = client.get(f"/api/skills/users/{us_id}", headers=lead)
    assert r.status_code == 200
    assert r.json()["skill"]["name"] == "API Testing"

    # update user skill
    r = client.patch(f"/api/skills/users/{us_id}", headers=lead,
                     json={"proficiency": "advanced"})
    assert r.status_code == 200
    assert r.json()["proficiency"] == "advanced"

    # delete user skill
    r = client.delete(f"/api/skills/users/{us_id}", headers=lead)
    assert r.status_code == 204


def test_substitution_crud(client, tokens, eng):
    lead = tokens["lead"]
    tester = tokens["tester"]
    ids = tokens["ids"]

    # create ticket first for substitution target
    r = client.post(f"/api/engagements/{eng}/tickets", headers=lead, json={
        "title": "Ticket for substitution",
        "type": "task",
        "priority": "medium",
        "assignee_id": ids["tester"],
    })
    assert r.status_code == 201
    ticket_id = r.json()["id"]

    # lead creates substitution
    r = client.post(f"/api/engagements/{eng}/substitutions", headers=lead, json={
        "original_owner_id": ids["tester"],
        "substitute_owner_id": ids["lead"],
        "assignable_type": "ticket",
        "assignable_id": ticket_id,
        "reason": "Tester cuti sakit",
        "start_at": "2026-01-01T00:00:00",
        "end_at": "2026-01-07T23:59:59",
    })
    assert r.status_code == 201, r.text
    sub_id = r.json()["id"]
    assert r.json()["is_active"] is True

    # tester cannot create substitution
    r = client.post(f"/api/engagements/{eng}/substitutions", headers=tester, json={
        "original_owner_id": ids["lead"],
        "substitute_owner_id": ids["tester"],
        "assignable_type": "ticket",
        "assignable_id": ticket_id,
    })
    assert r.status_code == 403

    # list substitutions
    r = client.get(f"/api/engagements/{eng}/substitutions", headers=lead)
    assert r.status_code == 200
    assert any(s["id"] == sub_id for s in r.json())

    # filter by original_owner
    r = client.get(f"/api/engagements/{eng}/substitutions?original_owner_id={ids['tester']}", headers=lead)
    assert r.status_code == 200
    assert all(s["original_owner_id"] == ids["tester"] for s in r.json())

    # filter active only
    r = client.get(f"/api/engagements/{eng}/substitutions?is_active=true", headers=lead)
    assert r.status_code == 200
    assert all(s["is_active"] for s in r.json())

    # get substitution
    r = client.get(f"/api/engagements/{eng}/substitutions/{sub_id}", headers=lead)
    assert r.status_code == 200
    assert r.json()["id"] == sub_id

    # update substitution
    r = client.patch(f"/api/engagements/{eng}/substitutions/{sub_id}", headers=lead,
                     json={"reason": "Updated reason", "is_active": False})
    assert r.status_code == 200
    assert r.json()["reason"] == "Updated reason"
    assert r.json()["is_active"] is False

    # delete substitution
    r = client.delete(f"/api/engagements/{eng}/substitutions/{sub_id}", headers=lead)
    assert r.status_code == 204


def test_approval_delegation_crud(client, tokens, eng):
    lead = tokens["lead"]
    reviewer = tokens["reviewer"]
    ids = tokens["ids"]

    # lead creates approval delegation
    r = client.post(f"/api/engagements/{eng}/approval-delegations", headers=lead, json={
        "delegator_id": ids["lead"],
        "delegatee_id": ids["reviewer"],
        "delegation_type": "approval",
        "start_at": "2026-01-01T00:00:00",
        "end_at": "2026-01-31T23:59:59",
        "reason": "Lead cuti tahunan",
    })
    assert r.status_code == 201, r.text
    did = r.json()["id"]
    assert r.json()["delegation_type"] == "approval"
    assert r.json()["is_active"] is True

    # tester cannot create delegation (not lead/reviewer)
    r = client.post(f"/api/engagements/{eng}/approval-delegations", headers=tokens["tester"], json={
        "delegator_id": ids["lead"],
        "delegatee_id": ids["tester"],
        "delegation_type": "review",
    })
    assert r.status_code == 403

    # invalid delegation type
    r = client.post(f"/api/engagements/{eng}/approval-delegations", headers=lead, json={
        "delegator_id": ids["lead"],
        "delegatee_id": ids["reviewer"],
        "delegation_type": "invalid",
    })
    assert r.status_code == 422

    # list delegations
    r = client.get(f"/api/engagements/{eng}/approval-delegations", headers=lead)
    assert r.status_code == 200
    assert any(d["id"] == did for d in r.json())

    # filter by delegator
    r = client.get(f"/api/engagements/{eng}/approval-delegations?delegator_id={ids['lead']}", headers=lead)
    assert r.status_code == 200
    assert all(d["delegator_id"] == ids["lead"] for d in r.json())

    # filter active only
    r = client.get(f"/api/engagements/{eng}/approval-delegations?is_active=true", headers=lead)
    assert r.status_code == 200
    assert all(d["is_active"] for d in r.json())

    # get delegation
    r = client.get(f"/api/engagements/{eng}/approval-delegations/{did}", headers=lead)
    assert r.status_code == 200
    assert r.json()["id"] == did

    # update delegation
    r = client.patch(f"/api/engagements/{eng}/approval-delegations/{did}", headers=lead,
                     json={"delegation_type": "review", "is_active": False})
    assert r.status_code == 200
    assert r.json()["delegation_type"] == "review"
    assert r.json()["is_active"] is False

    # delete delegation
    r = client.delete(f"/api/engagements/{eng}/approval-delegations/{did}", headers=lead)
    assert r.status_code == 204


def test_workload_matrix(client, tokens, eng):
    lead = tokens["lead"]
    tester = tokens["tester"]
    ids = tokens["ids"]

    # create assignment records directly for workload
    from app.database import SessionLocal
    from app.models import Assignment
    with SessionLocal() as db:
        for i in range(3):
            a = Assignment(
                engagement_id=eng,
                assignable_type="ticket",
                assignable_id=100 + i,
                assignee_id=ids["tester"],
                status="in_progress",
                capacity_pct=100,
            )
            db.add(a)
        db.commit()

    # get workload matrix
    r = client.get(f"/api/engagements/{eng}/workload", headers=lead)
    assert r.status_code == 200, r.text
    assert r.json()["engagement_id"] == eng
    assert len(r.json()["entries"]) >= 1

    # find tester entry
    tester_entry = next(e for e in r.json()["entries"] if e["user_id"] == ids["tester"])
    assert tester_entry["assignment_count"] >= 3
    assert tester_entry["total_capacity_pct"] >= 300  # 3 tickets * 100% each

    # filter by assignee
    r = client.get(f"/api/engagements/{eng}/workload?assignee_id={ids['tester']}", headers=lead)
    assert r.status_code == 200
    assert all(e["user_id"] == ids["tester"] for e in r.json()["entries"])
