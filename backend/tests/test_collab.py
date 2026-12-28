"""Uji fondasi kolaborasi: komentar berulir, tiket, penugasan, notifikasi."""
from conftest import VEC, mk_engagement

FIND = {"title": "IDOR", "description": "Akses objek lain", "impact": "Bocor",
        "recommendation": "Cek kepemilikan", "cvss_vector": VEC}


def test_collaboration_foundation(client, tokens):
    L, T, R, W = tokens["lead"], tokens["tester"], tokens["reviewer"], tokens["writer"]
    eid = mk_engagement(client, tokens)
    f = client.post(f"/api/engagements/{eid}/findings", headers=T, json=FIND).json()

    # Notifikasi otomatis dari alur temuan baru
    notif = client.get("/api/notifications", headers=L).json()
    assert any(n["kind"] == "review" and n["entity_id"] == f["id"] for n in notif)
    assert client.get("/api/notifications/unread-count", headers=L).json()["count"] >= 1

    # --- Komentar berulir + @mention + resolve + pin ---
    c1 = client.post(f"/api/engagements/{eid}/comments", headers=T, json={
        "entity_type": "finding", "entity_id": f["id"], "body": "Mohon ditinjau @reviewer"}).json()
    assert c1["author"] == "Tester" and c1["parent_id"] is None
    c2 = client.post(f"/api/engagements/{eid}/comments", headers=R, json={
        "entity_type": "finding", "entity_id": f["id"], "body": "Sudah dicek", "parent_id": c1["id"]}).json()
    assert c2["parent_id"] == c1["id"]
    assert client.get(f"/api/engagements/{eid}/comments?entity_type=finding&entity_id={f['id']}", headers=T).json()
    assert client.post(f"/api/comments/{c1['id']}/resolve", headers=L).json()["resolved"] is True
    assert client.post(f"/api/comments/{c2['id']}/pin", headers=R).json()["pinned"] is True
    assert client.post(f"/api/comments/{c2['id']}/pin", headers=T).status_code == 403
    assert client.patch(f"/api/comments/{c2['id']}", headers=R, json={"body": "Sudah diverifikasi"}).json()["edited"]
    assert client.patch(f"/api/comments/{c2['id']}", headers=T, json={"body": "x"}).status_code == 403
    assert client.delete(f"/api/comments/{c2['id']}", headers=R).status_code == 204
    # @mention memunculkan notifikasi untuk reviewer
    assert any(n["kind"] == "mention" for n in client.get("/api/notifications", headers=R).json())

    # --- Tiket ---
    t = client.post(f"/api/engagements/{eid}/tickets", headers=T, json={
        "title": "Siapkan bukti", "description": "Screenshot", "priority": "high",
        "type": "evidence_request", "assignee_id": tokens["ids"]["tester"],
        "finding_id": f["id"], "labels": "poc,urgent"}).json()
    assert t["code"] == "T-001" and t["status"] == "todo"
    assert client.get(f"/api/engagements/{eid}/tickets?priority=high", headers=L).json()[0]["id"] == t["id"]
    assert client.get(f"/api/tickets/{t['id']}", headers=L).json()["comment_count"] == 0
    assert client.patch(f"/api/tickets/{t['id']}", headers=T, json={"priority": "urgent",
        "assignee_id": tokens["ids"]["tester"]}).json()["priority"] == "urgent"
    assert client.post(f"/api/tickets/{t['id']}/status", headers=T, json={"status": "done"}).json()["closed_at"]
    assert client.post(f"/api/tickets/{t['id']}/status", headers=T, json={"status": "bogus"}).status_code == 422
    assert client.post(f"/api/engagements/{eid}/tickets", headers=W, json={"title": "x"}).status_code == 403
    assert client.get("/api/tickets", headers=L).json()[0]["id"] == t["id"]

    # --- Penugasan ---
    a = client.post(f"/api/engagements/{eid}/assignments", headers=L, json={
        "assignable_type": "ticket", "assignable_id": t["id"],
        "assignee_id": tokens["ids"]["tester"], "capacity_pct": 80}).json()
    assert a["status"] == "assigned" and a["capacity_pct"] == 80
    assert client.get(f"/api/engagements/{eid}/assignments?assignee_id={tokens['ids']['tester']}", headers=L).json()
    assert client.get("/api/assignments?mine_only=true", headers=T).json()[0]["id"] == a["id"]
    assert client.patch(f"/api/assignments/{a['id']}", headers=T,
                        json={"status": "accepted"}).json()["status"] == "accepted"
    # Reassign wajib catatan serah terima
    r = client.patch(f"/api/assignments/{a['id']}", headers=L,
                     json={"assignee_id": tokens["ids"]["writer"]})
    assert r.status_code == 422
    ok = client.patch(f"/api/assignments/{a['id']}", headers=L,
                      json={"assignee_id": tokens["ids"]["writer"], "handover_note": "Serah ke writer"})
    assert ok.status_code == 200 and ok.json()["assignee_id"] == tokens["ids"]["writer"]
    assert client.delete(f"/api/assignments/{a['id']}", headers=L).status_code == 204

    # --- Notifikasi: baca, baca semua, hapus ---
    n = client.get("/api/notifications", headers=L).json()[0]
    assert client.post(f"/api/notifications/{n['id']}/read", headers=L).json()["read"] is True
    assert client.post("/api/notifications/read-all", headers=L).json()["updated"] >= 0
    assert client.get("/api/notifications/unread-count", headers=L).json()["count"] == 0
    assert client.delete(f"/api/notifications/{n['id']}", headers=L).status_code == 204
    assert client.post(f"/api/notifications/{n['id']}/read", headers=L).status_code == 404
