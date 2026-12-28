import hashlib
import hmac
import json
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import pytest

from conftest import mk_engagement


class _Recorder:
    def __init__(self) -> None:
        self.requests: list[dict] = []


@pytest.fixture
def webhook_server():
    rec = _Recorder()

    class Handler(BaseHTTPRequestHandler):
        def do_POST(self):
            length = int(self.headers.get("Content-Length", "0"))
            body = self.rfile.read(length)
            rec.requests.append({
                "path": self.path,
                "headers": {k.lower(): v for k, v in self.headers.items()},
                "body": body,
            })
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(b'{"ok": true}')

        def log_message(self, *args):
            pass

    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    base = f"http://127.0.0.1:{server.server_address[1]}"
    try:
        yield base, rec
    finally:
        server.shutdown()
        server.server_close()


def _create_notif(client, tokens, kind="system", title="Notif Delivery", user="tester"):
    r = client.post("/api/notifications", headers=tokens["lead"], json={
        "user_id": tokens["ids"][user], "kind": kind, "title": title, "body": "isi notifikasi",
    })
    assert r.status_code == 201, r.text
    return r.json()["id"]


def test_webhook_delivery_with_hmac_and_delivery_log(client, tokens, webhook_server, monkeypatch):
    base, rec = webhook_server
    monkeypatch.setenv("NOTIFY_WEBHOOK_URL", f"{base}/hooks/incoming?secret=abc")
    monkeypatch.setenv("NOTIFY_WEBHOOK_SECRET", "rahasia-uji")
    tester = tokens["tester"]
    nid = _create_notif(client, tokens, title="Webhook HMAC")

    pref = client.post("/api/notifications/preferences", headers=tester, json={
        "kind": "system", "channel": "webhook", "enabled": True,
    })
    assert pref.status_code == 201, pref.text

    r = client.post(f"/api/notifications/{nid}/deliver", headers=tester, json={"channel": "webhook"})
    assert r.status_code == 201, r.text
    d = r.json()
    assert d["status"] == "sent" and d["provider"] == "webhook"
    assert d["target"].startswith(base) and "***" in d["target"] and "secret=abc" not in d["target"]
    assert d["sent_at"] is not None

    assert len(rec.requests) == 1
    req = rec.requests[0]
    assert req["headers"]["user-agent"] == "SCOPELINE-Notifier/1.0"
    expected = "sha256=" + hmac.new(b"rahasia-uji", req["body"], hashlib.sha256).hexdigest()
    assert req["headers"]["x-scopeline-signature"] == expected
    payload = json.loads(req["body"])
    assert payload["event"] == "notification.created"
    assert payload["notification"]["id"] == nid and payload["notification"]["title"] == "Webhook HMAC"

    listed = client.get(f"/api/notifications/{nid}/deliveries", headers=tester)
    assert listed.status_code == 200
    assert any(x["id"] == d["id"] for x in listed.json())
    assert client.get(f"/api/notifications/{nid}/deliveries", headers=tokens["writer"]).status_code == 404


def test_slack_and_in_app_deliveries(client, tokens, webhook_server, monkeypatch):
    base, rec = webhook_server
    monkeypatch.setenv("NOTIFY_SLACK_WEBHOOK_URL", f"{base}/slack")
    tester = tokens["tester"]
    nid = _create_notif(client, tokens, kind="mention", title="Slack Ping", user="tester")
    pref = client.post("/api/notifications/preferences", headers=tester, json={
        "kind": "mention", "channel": "slack", "enabled": True,
    }).json()

    r = client.post(f"/api/notifications/{nid}/deliver", headers=tester, json={"channel": "slack"})
    assert r.status_code == 201, r.text
    assert r.json()["status"] == "sent" and r.json()["provider"] == "slack"
    assert len(rec.requests) == 1 and "Slack Ping" in json.loads(rec.requests[0]["body"])["text"]

    inbox = client.post(f"/api/notifications/{nid}/deliver", headers=tester, json={"channel": "in_app"})
    assert inbox.status_code == 201, inbox.text
    assert inbox.json()["status"] == "sent" and inbox.json()["provider"] == "inbox"
    assert inbox.json()["target"] == f"user:{tokens['ids']['tester']}"

    bad = client.post(f"/api/notifications/{nid}/deliver", headers=tester, json={"channel": "fax"})
    assert bad.status_code == 400
    assert client.post(f"/api/notifications/{nid}/deliver", headers=tokens["writer"],
                       json={"channel": "in_app"}).status_code == 404

    # channel channel nonaktif -> skipped
    client.patch(f"/api/notifications/preferences/{pref['id']}", headers=tester, json={"enabled": False})
    skipped = client.post(f"/api/notifications/{nid}/deliver", headers=tester, json={"channel": "slack"})
    assert skipped.status_code == 201
    assert skipped.json()["status"] == "skipped"
    assert skipped.json()["reason"] == "disabled_by_preference"


def test_dnd_and_not_configured_skips(client, tokens, monkeypatch):
    for key in ("NOTIFY_TELEGRAM_BOT_TOKEN", "NOTIFY_TELEGRAM_CHAT_ID", "SMTP_HOST", "NOTIFY_EMAIL_TO"):
        monkeypatch.delenv(key, raising=False)
    tester = tokens["tester"]
    nid = _create_notif(client, tokens, kind="deadline", title="DND & Config", user="tester")
    pref = client.post("/api/notifications/preferences", headers=tester, json={
        "kind": "deadline", "channel": "telegram", "enabled": True,
        "dnd_start": "00:00", "dnd_end": "23:59",
    }).json()

    dnd = client.post(f"/api/notifications/{nid}/deliver", headers=tester, json={"channel": "telegram"})
    assert dnd.status_code == 201 and dnd.json()["status"] == "skipped"
    assert dnd.json()["reason"] == "dnd"

    client.patch(f"/api/notifications/preferences/{pref['id']}", headers=tester,
                 json={"dnd_start": "", "dnd_end": ""})
    tg = client.post(f"/api/notifications/{nid}/deliver", headers=tester, json={"channel": "telegram"})
    assert tg.status_code == 201 and tg.json()["reason"] == "not_configured"

    client.patch(f"/api/notifications/preferences/{pref['id']}", headers=tester, json={"channel": "email"})
    em = client.post(f"/api/notifications/{nid}/deliver", headers=tester, json={"channel": "email"})
    assert em.status_code == 201 and em.json()["reason"] == "smtp_not_configured"


def test_webhook_failure_recorded_as_failed(client, tokens, monkeypatch):
    # Port tertutup di localhost memastikan koneksi gagal cepat.
    monkeypatch.setenv("NOTIFY_WEBHOOK_URL", "http://127.0.0.1:9/tidak-ada")
    monkeypatch.setenv("NOTIFY_WEBHOOK_TIMEOUT", "1")
    tester = tokens["tester"]
    nid = _create_notif(client, tokens, kind="system", title="Webhook Gagal", user="tester")
    prefs = client.get("/api/notifications/preferences", headers=tester,
                       params={"kind": "system"}).json()
    pid = prefs[0]["id"]
    client.patch(f"/api/notifications/preferences/{pid}", headers=tester,
                 json={"channel": "webhook", "enabled": True, "dnd_start": "", "dnd_end": ""})
    r = client.post(f"/api/notifications/{nid}/deliver", headers=tester, json={"channel": "webhook"})
    assert r.status_code == 201, r.text
    body = r.json()
    assert body["status"] == "failed"
    assert body["last_error"] and body["sent_at"] is None


def test_notification_create_dispatches_skips_without_config(client, tokens, monkeypatch):
    for key in ("NOTIFY_WEBHOOK_URL", "NOTIFY_SLACK_WEBHOOK_URL", "SMTP_HOST", "NOTIFY_EMAIL_TO",
                "NOTIFY_TELEGRAM_BOT_TOKEN"):
        monkeypatch.delenv(key, raising=False)
    nid = _create_notif(client, tokens, kind="announcement", title="Auto Dispatch", user="writer")
    rows = client.get(f"/api/notifications/{nid}/deliveries", headers=tokens["writer"]).json()
    assert {r["channel"] for r in rows} == {"email", "webhook", "slack", "telegram"}
    assert all(r["status"] == "skipped" for r in rows)
