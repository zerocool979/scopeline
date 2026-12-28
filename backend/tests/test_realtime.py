import json

from conftest import mk_engagement


def _parse_sse(text: str) -> list[tuple[str, dict]]:
    out = []
    for block in text.strip().split("\n\n"):
        ev = None
        data = None
        for line in block.splitlines():
            if line.startswith("event: "):
                ev = line[len("event: "):]
            elif line.startswith("data: "):
                data = json.loads(line[len("data: "):])
        if ev:
            out.append((ev, data or {}))
    return out


def _mk_engagement_without(client, tokens, missing="tester2"):
    members = [m for m in ("tester", "reviewer", "writer") if m != missing]
    return mk_engagement(client, tokens, members=members, name="Realtime Uji")


def test_chat_stream_replay_ready_and_timeout(client, tokens):
    lead, tester = tokens["lead"], tokens["tester"]
    eid = mk_engagement(client, tokens, name="Chat Stream")
    cid = client.post(f"/api/engagements/{eid}/chat/channels", headers=lead,
                      json={"name": "umum", "type": "general"}).json()["id"]
    m1 = client.post(f"/api/engagements/{eid}/chat/channels/{cid}/messages", headers=tester,
                     json={"body": "halo stream"}).json()
    m2 = client.post(f"/api/engagements/{eid}/chat/channels/{cid}/messages", headers=lead,
                     json={"body": "pesan kedua"}).json()

    with client.stream("GET", f"/api/engagements/{eid}/chat/channels/{cid}/stream",
                       headers=tester, params={"after_id": 0, "timeout": 0}) as r:
        assert r.status_code == 200
        assert r.headers["content-type"].startswith("text/event-stream")
        events = _parse_sse(r.read().decode())

    names = [e for e, _ in events]
    assert names[0] == "ready"
    assert events[0][1]["channel_id"] == cid
    assert "message" in names and "timeout" in names
    msg_events = [d for e, d in events if e == "message"]
    assert [d["id"] for d in msg_events] == [m1["id"], m2["id"]]
    assert msg_events[0]["body"] == "halo stream"
    timeout = [d for e, d in events if e == "timeout"][-1]
    assert timeout["after_id"] == m2["id"]


def test_chat_stream_query_token_and_access_controls(client, tokens):
    lead, tester = tokens["lead"], tokens["tester"]
    eid = mk_engagement(client, tokens, name="Chat Stream Auth")
    cid = client.post(f"/api/engagements/{eid}/chat/channels", headers=lead,
                      json={"name": "umum"}).json()["id"]
    raw = tester["Authorization"].split(" ", 1)[1]

    with client.stream("GET", f"/api/engagements/{eid}/chat/channels/{cid}/stream",
                       params={"token": raw, "after_id": 0, "timeout": 0}) as r:
        assert r.status_code == 200
        events = _parse_sse(r.read().decode())
    assert events[0][0] == "ready" and any(e == "timeout" for e, _ in events)

    r = client.get(f"/api/engagements/{eid}/chat/channels/{cid}/stream",
                   params={"token": "bukan-token", "timeout": 0})
    assert r.status_code == 401

    eid2 = _mk_engagement_without(client, tokens, missing="tester")
    r = client.get(f"/api/engagements/{eid2}/chat/channels/{cid}/stream",
                   headers=tester, params={"after_id": 0, "timeout": 0})
    assert r.status_code == 404


def test_chat_typing_presence_and_read_receipt(client, tokens):
    lead, tester, writer = tokens["lead"], tokens["tester"], tokens["writer"]
    eid = mk_engagement(client, tokens, name="Chat Presence")
    cid = client.post(f"/api/engagements/{eid}/chat/channels", headers=lead,
                      json={"name": "umum"}).json()["id"]
    mid = client.post(f"/api/engagements/{eid}/chat/channels/{cid}/messages", headers=tester,
                      json={"body": "pesan dibaca"}).json()["id"]

    t = client.post(f"/api/engagements/{eid}/chat/channels/{cid}/typing", headers=tester, json={})
    assert t.status_code == 200
    assert t.json()["typing"] is True
    assert tokens["ids"]["tester"] in t.json()["presence"]["typing"]

    p = client.get(f"/api/engagements/{eid}/chat/channels/{cid}/presence", headers=writer)
    assert p.status_code == 200
    assert tokens["ids"]["tester"] in p.json()["online"]
    assert tokens["ids"]["tester"] in p.json()["typing"]

    stop = client.post(f"/api/engagements/{eid}/chat/channels/{cid}/typing", headers=tester,
                       json={"typing": False})
    assert stop.status_code == 200
    assert tokens["ids"]["tester"] not in stop.json()["presence"]["typing"]
    assert tokens["ids"]["tester"] in stop.json()["presence"]["online"]

    r = client.post(f"/api/engagements/{eid}/chat/messages/{mid}/read", headers=lead)
    assert r.status_code == 200
    receipt = json.loads(r.json()["read_receipt"])
    assert str(tokens["ids"]["lead"]) in receipt


def test_notification_stream_replays_new_and_skips_exists_without_after(client, tokens):
    lead, tester = tokens["lead"], tokens["tester"]
    raw = tester["Authorization"].split(" ", 1)[1]
    created = client.post("/api/notifications", headers=lead, json={
        "user_id": tokens["ids"]["tester"], "kind": "system",
        "title": "Notif Stream", "body": "isi",
    })
    assert created.status_code == 201
    nid = created.json()["id"]

    with client.stream("GET", "/api/notifications/stream",
                       params={"token": raw, "after_id": 0, "timeout": 0}) as r:
        assert r.status_code == 200
        events = _parse_sse(r.read().decode())
    names = [e for e, _ in events]
    assert names[0] == "ready" and "notification" in names and names[-1] == "timeout"
    notifs = [d for e, d in events if e == "notification"]
    assert notifs[-1]["id"] >= nid and notifs[-1]["title"] == "Notif Stream"

    with client.stream("GET", "/api/notifications/stream",
                       params={"token": raw, "timeout": 0}) as r:
        assert r.status_code == 200
        events = _parse_sse(r.read().decode())
    assert [e for e, _ in events] == ["ready", "timeout"]


def test_notification_stream_requires_auth(client):
    r = client.get("/api/notifications/stream", params={"timeout": 0})
    assert r.status_code == 401
    r = client.get("/api/notifications/stream", params={"token": "salah", "timeout": 0})
    assert r.status_code == 401
