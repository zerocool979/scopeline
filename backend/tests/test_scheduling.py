from sqlalchemy import select

from conftest import mk_engagement
from app.database import SessionLocal
from app.models import engagement_members


def _add_availability(client, headers, start="2026-01-01", end="2030-12-31", period_type="leave"):
    return client.post("/api/availability", headers=headers, json={
        "start_date": start, "end_date": end, "period_type": period_type, "reason": "Jadwal pribadi",
    })


def test_availability_crud(client, tokens):
    tester, lead, writer = tokens["tester"], tokens["lead"], tokens["writer"]
    r = _add_availability(client, tester, "2026-03-01", "2026-03-05")
    assert r.status_code == 201, r.text
    aid = r.json()["id"]
    assert r.json()["user_id"] == tokens["ids"]["tester"]
    assert _add_availability(client, tester, "2026-03-10", "2026-03-01").status_code == 422

    own = client.get("/api/availability", headers=tester).json()
    assert any(x["id"] == aid for x in own)
    assert client.get("/api/availability", headers=writer, params={"user_id": tokens["ids"]["tester"]}).status_code == 403
    assert client.get("/api/availability", headers=lead, params={"user_id": tokens["ids"]["tester"]}).status_code == 200
    assert client.delete(f"/api/availability/{aid}", headers=writer).status_code == 403
    assert client.delete(f"/api/availability/{aid}", headers=tester).status_code == 204


def test_member_conflict_detection_force_and_calendar(client, tokens):
    lead, tester = tokens["lead"], tokens["tester"]
    tester_id = tokens["ids"]["tester"]
    eid = mk_engagement(client, tokens, members=("reviewer", "writer"), name="Scheduling")
    avail = _add_availability(client, tester, "2026-01-01", "2030-12-31").json()
    assert avail["user_id"] == tester_id
    member_ids = [tokens["ids"]["reviewer"], tokens["ids"]["writer"], tester_id]

    r = client.put(f"/api/engagements/{eid}/members", headers=lead, json={"user_ids": member_ids})
    assert r.status_code == 409, r.text
    assert "Bentrok jadwal" in r.json()["detail"]
    r = client.put(f"/api/engagements/{eid}/members", headers=lead,
                   json={"user_ids": member_ids, "force": True})
    assert r.status_code == 422
    r = client.put(f"/api/engagements/{eid}/members", headers=lead, json={
        "user_ids": member_ids, "force": True, "override_reason": "Kebutuhan insiden",
    })
    assert r.status_code == 200, r.text
    assert any(m["id"] == tester_id for m in r.json()["members"])
    with SessionLocal() as db:
        row = db.execute(select(engagement_members).where(
            engagement_members.c.engagement_id == eid,
            engagement_members.c.user_id == tester_id,
        )).mappings().first()
        assert row["conflict_warning"] is True
        assert row["conflict_override_reason"] == "Kebutuhan insiden"
        assert "unavailability" in row["conflict_details"]
    audit = client.get("/api/audit?limit=100", headers=lead).json()
    assert any(a["action"] == "member_conflict_override" for a in audit)

    calendar = client.get(f"/api/engagements/{eid}/workload-calendar", headers=lead)
    assert calendar.status_code == 200, calendar.text
    user = next(u for u in calendar.json()["users"] if u["user_id"] == tester_id)
    assert user["is_member"] is True
    assert any(c["type"] == "unavailability" for c in user["conflicts"])
    assert client.get(f"/api/engagements/{eid}/workload-calendar", headers=tester).status_code == 403
    # Bersihkan state agar test lain yang memakai pengguna bersama tidak terpengaruh.
    client.put(f"/api/engagements/{eid}/members", headers=lead, json={
        "user_ids": [tokens["ids"]["reviewer"], tokens["ids"]["writer"]],
    })
    client.delete(f"/api/availability/{avail['id']}", headers=tester)


def test_member_conflict_from_other_engagement(client, tokens):
    lead = tokens["lead"]
    tester2_id = tokens["ids"]["tester2"]
    a = mk_engagement(client, tokens, members=("tester2", "reviewer", "writer"), name="Beban A")
    b = client.post("/api/engagements", headers=lead, json={
        "name": "Beban B", "client": "Klien Fiktif", "scope": "b.example",
        "start_date": "2026-02-01", "end_date": "2026-02-28", "roe_text": "RoE",
    }).json()["id"]
    r = client.put(f"/api/engagements/{b}/members", headers=lead, json={
        "user_ids": [tester2_id, tokens["ids"]["reviewer"]],
    })
    assert r.status_code == 409, r.text
    calendar = client.get(f"/api/engagements/{b}/workload-calendar", headers=lead).json()
    user = next(u for u in calendar["users"] if u["user_id"] == tester2_id)
    assert any(c["type"] == "engagement" and c["engagement_id"] == a for c in user["conflicts"])
    # Bersihkan keanggotaan agar test setelahnya tidak melihat konflik residual.
    client.put(f"/api/engagements/{a}/members", headers=lead, json={
        "user_ids": [tokens["ids"]["reviewer"], tokens["ids"]["writer"]],
    })
