from conftest import PW, login, mk_engagement


def test_program_crud(client, tokens):
    lead = tokens["lead"]
    tester = tokens["tester"]

    # lead creates program
    r = client.post("/api/programs", headers=lead, json={
        "name": "Program ACME 2026",
        "client": "PT ACME",
        "okr": "Mencapai 10 temuan kritis diperbaiki",
        "budget": 500000000,
        "start_date": "2026-01-01",
        "end_date": "2026-12-31",
        "status": "planning",
    })
    assert r.status_code == 201, r.text
    pid = r.json()["id"]
    assert r.json()["client"] == "PT ACME"
    assert r.json()["budget"] == 500000000

    # tester cannot create program (not STAFF)
    r = client.post("/api/programs", headers=tester, json={
        "name": "Tester program",
        "client": "Test",
        "start_date": "2026-01-01",
        "end_date": "2026-12-31",
    })
    assert r.status_code == 403

    # list programs
    r = client.get("/api/programs", headers=lead)
    assert r.status_code == 200
    assert any(p["id"] == pid for p in r.json())

    # filter by status
    r = client.get("/api/programs?status=planning", headers=lead)
    assert r.status_code == 200
    assert all(p["status"] == "planning" for p in r.json())

    # get program
    r = client.get(f"/api/programs/{pid}", headers=lead)
    assert r.status_code == 200
    assert r.json()["name"] == "Program ACME 2026"

    # update program
    r = client.patch(f"/api/programs/{pid}", headers=lead,
                     json={"status": "active", "budget": 600000000})
    assert r.status_code == 200
    assert r.json()["status"] == "active"
    assert r.json()["budget"] == 600000000

    # tester cannot access program (not member)
    eid = mk_engagement(client, tokens, name="Test Engagement")
    r = client.get(f"/api/programs/{pid}", headers=tester)
    assert r.status_code == 403

    # delete program
    r = client.delete(f"/api/programs/{pid}", headers=lead)
    assert r.status_code == 204


def test_program_engagement_link(client, tokens, eng):
    lead = tokens["lead"]
    ids = tokens["ids"]

    # create program
    r = client.post("/api/programs", headers=lead, json={
        "name": "Program Link Test",
        "client": "Test Client",
        "start_date": "2026-01-01",
        "end_date": "2026-12-31",
    })
    assert r.status_code == 201
    pid = r.json()["id"]

    # link engagement to program (update engagement)
    # Note: there's no direct endpoint to set program_id on engagement yet,
    # but we can verify the program exists
    r = client.get(f"/api/programs/{pid}", headers=lead)
    assert r.status_code == 200


def test_milestone_crud(client, tokens, eng):
    lead = tokens["lead"]

    # create milestone
    r = client.post(f"/api/engagements/{eng}/milestones", headers=lead, json={
        "name": "Kickoff Selesai",
        "phase": "kickoff",
        "start_date": "2026-01-01",
        "end_date": "2026-01-15",
        "status": "pending",
        "gate_required": True,
        "description": "Kickoff dan RoE disetujui",
    })
    assert r.status_code == 201, r.text
    mid = r.json()["id"]
    assert r.json()["phase"] == "kickoff"
    assert r.json()["gate_required"] is True

    # list milestones
    r = client.get(f"/api/engagements/{eng}/milestones", headers=lead)
    assert r.status_code == 200
    assert any(m["id"] == mid for m in r.json())

    # filter by phase
    r = client.get(f"/api/engagements/{eng}/milestones?phase=kickoff", headers=lead)
    assert r.status_code == 200
    assert all(m["phase"] == "kickoff" for m in r.json())

    # filter by status
    r = client.get(f"/api/engagements/{eng}/milestones?status=pending", headers=lead)
    assert r.status_code == 200
    assert all(m["status"] == "pending" for m in r.json())

    # update milestone
    r = client.patch(f"/api/engagements/{eng}/milestones/{mid}", headers=lead,
                     json={"status": "in_progress"})
    assert r.status_code == 200
    assert r.json()["status"] == "in_progress"

    # approve milestone gate
    r = client.post(f"/api/engagements/{eng}/milestones/{mid}/gate", headers=lead,
                    json={"approved": True})
    assert r.status_code == 200
    assert r.json()["gate_approved"] is True
    assert r.json()["gate_approved_by_id"] == tokens["ids"]["lead"]

    # reviewer also approves (second approval)
    r = client.post(f"/api/engagements/{eng}/milestones/{mid}/gate", headers=tokens["reviewer"],
                    json={"approved": True})
    assert r.status_code == 200

    # now set gate_required to False
    r = client.patch(f"/api/engagements/{eng}/milestones/{mid}", headers=lead,
                     json={"gate_required": False})
    assert r.status_code == 200
    assert r.json()["gate_required"] is False

    # delete milestone
    r = client.delete(f"/api/engagements/{eng}/milestones/{mid}", headers=lead)
    assert r.status_code == 204


def test_board_columns(client, tokens, eng):
    lead = tokens["lead"]

    # list board columns (auto-creates defaults)
    r = client.get(f"/api/engagements/{eng}/board-columns", headers=lead)
    assert r.status_code == 200, r.text
    assert len(r.json()) == 5
    column_names = [c["name"] for c in r.json()]
    assert "Backlog" in column_names
    assert "To Do" in column_names
    assert "In Progress" in column_names
    assert "Review" in column_names
    assert "Done" in column_names

    # check WIP limits
    in_progress_col = next(c for c in r.json() if c["name"] == "In Progress")
    assert in_progress_col["wip_limit"] == 3

    # create custom column
    r = client.post(f"/api/engagements/{eng}/board-columns", headers=lead, json={
        "name": "QA Review",
        "status": "review",
        "wip_limit": 2,
        "position": 5,
        "swimlane_role": "reviewer",
    })
    assert r.status_code == 201, r.text
    cid = r.json()["id"]

    # update column
    r = client.patch(f"/api/engagements/{eng}/board-columns/{cid}", headers=lead,
                     json={"wip_limit": 5})
    assert r.status_code == 200
    assert r.json()["wip_limit"] == 5

    # delete column
    r = client.delete(f"/api/engagements/{eng}/board-columns/{cid}", headers=lead)
    assert r.status_code == 204


def test_rag_health(client, tokens, eng):
    lead = tokens["lead"]

    # get RAG status
    r = client.get(f"/api/engagements/{eng}/rag", headers=lead)
    assert r.status_code == 200, r.text
    assert r.json()["engagement_id"] == eng
    assert r.json()["rag"] in ("red", "amber", "green")
    assert "readiness_score" in r.json()
    assert "reasons" in r.json()

    # get health score
    r = client.get(f"/api/engagements/{eng}/rag/health-score", headers=lead)
    assert r.status_code == 200
    assert "health_score" in r.json()
    assert 0 <= r.json()["health_score"] <= 100


def test_executive_summary(client, tokens, eng):
    lead = tokens["lead"]

    # per-engagement executive summary
    r = client.get(f"/api/engagements/{eng}/rag/executive-summary", headers=lead)
    assert r.status_code == 200, r.text
    assert r.json()["total_engagements"] == 1
    assert "engagements" in r.json()
    assert len(r.json()["engagements"]) == 1

    # global executive summary
    r = client.get("/api/executive-summary", headers=lead)
    assert r.status_code == 200
    assert "total_engagements" in r.json()
    assert "total_findings" in r.json()
    assert "critical_findings" in r.json()
    assert "engagements" in r.json()
