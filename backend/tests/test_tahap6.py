from datetime import UTC, date, datetime, timedelta

from conftest import mk_engagement


def _mk_ticket(client, tokens, eid, title="Tiket Tahap 6"):
    r = client.post(f"/api/engagements/{eid}/tickets", headers=tokens["lead"], json={"title": title})
    assert r.status_code == 201, r.text
    return r.json()["id"]


def test_burndown_and_velocity(client, tokens, eng):
    tid = _mk_ticket(client, tokens, eng, "Tiket burndown")
    r = client.post(f"/api/tickets/{tid}/status", headers=tokens["tester"], json={"status": "done"})
    assert r.status_code == 200, r.text

    r = client.get(f"/api/engagements/{eng}/burndown?days=7", headers=tokens["lead"])
    assert r.status_code == 200, r.text
    data = r.json()
    assert data["days"] == 7
    assert len(data["points"]) == 7
    assert data["total_tickets"] >= 1
    assert data["points"][-1]["completed"] >= 1
    assert {"date", "remaining", "completed", "ideal"} <= set(data["points"][0])

    r = client.get(f"/api/engagements/{eng}/velocity?weeks=4", headers=tokens["lead"])
    assert r.status_code == 200, r.text
    v = r.json()
    assert v["weeks"] == 4
    assert len(v["items"]) == 4
    assert v["total_completed"] >= 1
    assert v["average_per_week"] == round(v["total_completed"] / 4, 2)


def test_risk_radar(client, tokens, eng):
    r = client.get(f"/api/engagements/{eng}/rag/risk-radar", headers=tokens["lead"])
    assert r.status_code == 200, r.text
    data = r.json()
    assert data["engagement_id"] == eng
    assert 0 <= data["overall_score"] <= 100
    assert data["level"] in ("green", "amber", "red")
    names = {d["name"] for d in data["dimensions"]}
    assert names == {"schedule", "quality", "readiness", "resource", "governance"}
    for d in data["dimensions"]:
        assert 0 <= d["score"] <= 100
        assert d["level"] in ("green", "amber", "red")


def test_weekly_workload(client, tokens, eng):
    eid = mk_engagement(client, tokens, name="Weekly Workload")
    tid = _mk_ticket(client, tokens, eid, "Tiket beban")
    today = date.today()
    monday = today - timedelta(days=today.weekday())
    due = (monday + timedelta(days=1)).isoformat()
    r = client.post(f"/api/engagements/{eid}/assignments", headers=tokens["lead"], json={
        "assignable_type": "ticket", "assignable_id": tid,
        "assignee_id": tokens["ids"]["tester"], "capacity_pct": 80, "due_date": due})
    assert r.status_code == 201, r.text
    r = client.get(f"/api/engagements/{eid}/workload/weekly?weeks=2&start={monday.isoformat()}",
                   headers=tokens["lead"])
    assert r.status_code == 200, r.text
    data = r.json()
    assert data["weeks"] == 2
    assert len(data["entries"]) == 1
    entry = data["entries"][0]
    assert entry["user_name"] == "tester"
    assert entry["max_allocated_pct"] == 80
    assert len(entry["weeks"]) == 2
    assert entry["weeks"][0]["allocated_pct"] == 80
    assert entry["weeks"][0]["assignments"] == 1
    assert entry["weeks"][0]["over_allocated"] is False
    assert entry["unavailability_days"] >= 0


def test_skill_match(client, tokens, eng):
    lead = tokens["lead"]
    name = f"SkillMatch-{date.today().isoformat()}"
    r = client.post("/api/skills", headers=lead, json={"name": name, "category": "web"})
    assert r.status_code == 201, r.text
    sid = r.json()["id"]
    r = client.post("/api/skills/users", headers=lead, json={
        "user_id": tokens["ids"]["tester"], "skill_id": sid, "proficiency": "expert"})
    assert r.status_code == 201, r.text

    r = client.get(f"/api/skills/match?engagement_id={eng}&skill_ids={sid}", headers=lead)
    assert r.status_code == 200, r.text
    data = r.json()
    assert data["skill_ids"] == [sid]
    assert data["entries"]
    top = data["entries"][0]
    assert top["user_id"] == tokens["ids"]["tester"]
    assert top["score"] == 3
    assert name in top["matched_skills"]
    assert top["available"] in (True, False)

    r = client.get("/api/skills/match?skill_ids=abc", headers=lead)
    assert r.status_code == 422


def test_oncall_crud_and_current(client, tokens, eng):
    lead = tokens["lead"]
    past = (datetime.now(UTC).replace(tzinfo=None) - timedelta(hours=1)).isoformat()
    future = (datetime.now(UTC).replace(tzinfo=None) + timedelta(hours=3)).isoformat()
    r = client.post(f"/api/engagements/{eng}/oncall", headers=lead, json={
        "user_id": tokens["ids"]["tester"], "role_label": "Primary",
        "start_at": past, "end_at": future, "note": "Piket uji"})
    assert r.status_code == 201, r.text
    sh = r.json()
    assert sh["user_name"] == "tester"
    assert sh["role_label"] == "Primary"
    sid = sh["id"]

    r = client.get(f"/api/engagements/{eng}/oncall/current", headers=tokens["tester"])
    assert r.status_code == 200
    assert any(s["id"] == sid for s in r.json())

    r = client.patch(f"/api/engagements/{eng}/oncall/{sid}", headers=lead, json={"note": "Diperbarui"})
    assert r.status_code == 200, r.text
    assert r.json()["note"] == "Diperbarui"

    r = client.get(f"/api/engagements/{eng}/oncall", headers=lead)
    assert r.status_code == 200
    assert any(s["id"] == sid for s in r.json())

    r = client.post(f"/api/engagements/{eng}/oncall", headers=lead, json={
        "user_id": tokens["ids"]["tester"], "start_at": future, "end_at": past})
    assert r.status_code == 422

    r = client.delete(f"/api/engagements/{eng}/oncall/{sid}", headers=lead)
    assert r.status_code == 204
    r = client.get(f"/api/engagements/{eng}/oncall", headers=lead)
    assert all(s["id"] != sid for s in r.json())


def test_assignment_history(client, tokens, eng):
    lead = tokens["lead"]
    ids = tokens["ids"]
    tid = _mk_ticket(client, tokens, eng, "Tiket riwayat")
    r = client.post(f"/api/engagements/{eng}/assignments", headers=lead, json={
        "assignable_type": "ticket", "assignable_id": tid,
        "assignee_id": ids["tester"], "capacity_pct": 50})
    assert r.status_code == 201, r.text
    aid = r.json()["id"]

    r = client.patch(f"/api/assignments/{aid}", headers=lead, json={
        "assignee_id": ids["reviewer"], "handover_note": "Serah terima"})
    assert r.status_code == 200, r.text
    r = client.patch(f"/api/assignments/{aid}", headers=lead, json={"status": "in_progress"})
    assert r.status_code == 200, r.text

    r = client.get(f"/api/engagements/{eng}/assignments/history?assignment_id={aid}", headers=lead)
    assert r.status_code == 200, r.text
    actions = [h["action"] for h in r.json()]
    assert actions == ["updated", "reassigned", "created"]
    reassigned = [h for h in r.json() if h["action"] == "reassigned"][0]
    assert reassigned["from_assignee"] == "tester"
    assert reassigned["to_assignee"] == "reviewer"
    assert reassigned["handover_note"] == "Serah terima"
    assert reassigned["actor"] == "lead"

    r = client.delete(f"/api/assignments/{aid}", headers=lead)
    assert r.status_code == 204
    r = client.get(f"/api/engagements/{eng}/assignments/history?assignment_id={aid}", headers=lead)
    assert r.json()[0]["action"] == "deleted"


def test_operational_delegation(client, tokens, eng):
    lead = tokens["lead"]
    ids = tokens["ids"]
    r = client.post(f"/api/engagements/{eng}/approval-delegations", headers=lead, json={
        "delegator_id": ids["lead"], "delegatee_id": ids["reviewer"],
        "delegation_type": "operational", "start_at": "2026-01-01T00:00:00",
        "reason": "Delegasi operasional"})
    assert r.status_code == 201, r.text
    did = r.json()["id"]
    r = client.patch(f"/api/engagements/{eng}/approval-delegations/{did}", headers=lead,
                     json={"delegation_type": "bogus"})
    assert r.status_code == 422


def test_milestone_completion_gate(client, tokens, eng):
    lead = tokens["lead"]
    r = client.post(f"/api/engagements/{eng}/milestones", headers=lead, json={
        "name": "Gate uji", "phase": "kickoff",
        "start_date": "2026-01-01", "end_date": "2026-01-05", "gate_required": True})
    assert r.status_code == 201, r.text
    mid = r.json()["id"]
    r = client.patch(f"/api/engagements/{eng}/milestones/{mid}", headers=lead,
                     json={"status": "completed"})
    assert r.status_code == 409
    assert "Gate milestone belum disetujui" in r.json()["detail"]
    r = client.post(f"/api/engagements/{eng}/milestones/{mid}/gate", headers=lead,
                    json={"approved": True})
    assert r.status_code == 200, r.text
    r = client.patch(f"/api/engagements/{eng}/milestones/{mid}", headers=lead,
                     json={"status": "completed"})
    assert r.status_code == 200, r.text
    assert r.json()["status"] == "completed"


def test_wip_limit_ticket_status(client, tokens):
    eid = mk_engagement(client, tokens, name="WIP Limit")
    r = client.get(f"/api/engagements/{eid}/board-columns", headers=tokens["lead"])
    assert r.status_code == 200
    tids = [_mk_ticket(client, tokens, eid, f"WIP {i}") for i in range(4)]
    for tid in tids[:3]:
        r = client.post(f"/api/tickets/{tid}/status", headers=tokens["tester"], json={"status": "in_progress"})
        assert r.status_code == 200, r.text
    r = client.post(f"/api/tickets/{tids[3]}/status", headers=tokens["tester"], json={"status": "in_progress"})
    assert r.status_code == 409
    assert "Batas WIP" in r.json()["detail"]
    r = client.post(f"/api/tickets/{tids[0]}/status", headers=tokens["tester"], json={"status": "todo"})
    assert r.status_code == 200
    r = client.post(f"/api/tickets/{tids[3]}/status", headers=tokens["tester"], json={"status": "in_progress"})
    assert r.status_code == 200, r.text
