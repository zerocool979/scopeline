"""Pengiriman notifikasi multi-channel: preferensi, DND, webhook HMAC, Slack, Telegram, SMTP.

Target pengiriman hanya berasal dari environment variable (bukan input pengguna) untuk
mencegah SSRF. Semua env dibaca saat fungsi dipanggil agar dapat di-monkeypatch di test.
"""
import hashlib
import hmac
import json
import os
import smtplib
import urllib.parse
import urllib.request
from datetime import UTC, datetime
from email.message import EmailMessage

from sqlalchemy.orm import Session

from .models import Notification, NotificationDelivery, NotificationPreference, utcnow

CHANNELS = ("in_app", "email", "webhook", "slack", "telegram")
AUTO_CHANNELS = ("email", "webhook", "slack", "telegram")


def _env(name: str, default: str = "") -> str:
    return (os.getenv(name) or default).strip()


def _timeout() -> float:
    try:
        return max(0.5, min(float(_env("NOTIFY_HTTP_TIMEOUT", "3")), 30.0))
    except ValueError:
        return 3.0


def _parse_hhmm(value: str | None) -> int | None:
    try:
        hh, mm = (value or "").strip().split(":")
        h, m = int(hh), int(mm)
    except (ValueError, AttributeError):
        return None
    if 0 <= h < 24 and 0 <= m < 60:
        return h * 60 + m
    return None


def within_dnd(pref: NotificationPreference | None, now: datetime | None = None) -> bool:
    """Cek apakah waktu sekarang (UTC) berada dalam jendela DND HH:MM pengguna."""
    if pref is None:
        return False
    start = _parse_hhmm(pref.dnd_start)
    end = _parse_hhmm(pref.dnd_end)
    if start is None or end is None or start == end:
        return False
    now = now or datetime.now(UTC)
    cur = now.hour * 60 + now.minute
    if start < end:
        return start <= cur < end
    return cur >= start or cur < end


def pick_preference(db: Session, user_id: int, kind: str, channel: str) -> NotificationPreference | None:
    rows = (
        db.query(NotificationPreference)
        .filter(
            NotificationPreference.user_id == user_id,
            NotificationPreference.channel == channel,
            NotificationPreference.kind.in_([kind, "*"]),
        )
        .all()
    )
    exact = next((r for r in rows if r.kind == kind), None)
    return exact or next((r for r in rows if r.kind == "*"), None)


def _mask_url(url: str) -> str:
    p = urllib.parse.urlparse(url)
    host = p.hostname or ""
    if p.port:
        host = f"{host}:{p.port}"
    path = "/***" if p.path and p.path != "/" else ""
    return f"{p.scheme}://{host}{path}"[:255]


def _mask_email(addr: str) -> str:
    local, _, domain = addr.partition("@")
    if not domain:
        return "***"
    return f"{local[:2]}***@{domain}"[:255]


def _notification_payload(n: Notification) -> dict:
    return {
        "event": "notification.created",
        "notification": {
            "id": n.id,
            "user_id": n.user_id,
            "actor_id": n.actor_id,
            "kind": n.kind,
            "title": n.title,
            "body": n.body,
            "entity_type": n.entity_type,
            "entity_id": n.entity_id,
            "link": n.link,
            "created_at": n.created_at.isoformat() if n.created_at else None,
        },
    }


def _post_json(url: str, payload: dict, headers: dict | None = None) -> int:
    data = json.dumps(payload, default=str).encode()
    req = urllib.request.Request(
        url,
        data=data,
        method="POST",
        headers={"Content-Type": "application/json", "User-Agent": "SCOPELINE-Notifier/1.0", **(headers or {})},
    )
    with urllib.request.urlopen(req, timeout=_timeout()) as resp:
        return resp.status


def _send_webhook(url: str, secret: str, n: Notification) -> str:
    payload = _notification_payload(n)
    data = json.dumps(payload, default=str).encode()
    headers = {"Content-Type": "application/json", "User-Agent": "SCOPELINE-Notifier/1.0"}
    if secret:
        headers["X-SCOPELINE-Signature"] = "sha256=" + hmac.new(secret.encode(), data, hashlib.sha256).hexdigest()
    req = urllib.request.Request(url, data=data, method="POST", headers=headers)
    with urllib.request.urlopen(req, timeout=_timeout()) as resp:
        status = resp.status
    if not 200 <= status < 300:
        raise RuntimeError(f"HTTP {status}")
    return "webhook"


def _send_slack(url: str, n: Notification) -> str:
    text = f"*{n.title}*"
    if n.body:
        text += f"\n{n.body}"
    status = _post_json(url, {"text": text})
    if not 200 <= status < 300:
        raise RuntimeError(f"HTTP {status}")
    return "slack"


def _send_telegram(token: str, chat_id: str, n: Notification) -> str:
    text = n.title + (f"\n{n.body}" if n.body else "")
    status = _post_json(f"https://api.telegram.org/bot{token}/sendMessage", {"chat_id": chat_id, "text": text})
    if not 200 <= status < 300:
        raise RuntimeError(f"HTTP {status}")
    return "telegram"


def _send_email(host: str, recipients: list[str], n: Notification) -> str:
    msg = EmailMessage()
    msg["Subject"] = n.title[:200]
    msg["From"] = _env("SMTP_FROM") or _env("SMTP_USER") or "scopeline@localhost"
    msg["To"] = ", ".join(recipients)
    body = n.title + (f"\n\n{n.body}" if n.body else "")
    if n.link:
        body += f"\n\nTautan: {n.link}"
    msg.set_content(body)
    try:
        port = int(_env("SMTP_PORT", "587") or 587)
    except ValueError:
        port = 587
    with smtplib.SMTP(host, port, timeout=_timeout()) as smtp:
        smtp.ehlo()
        if _env("SMTP_TLS", "1") == "1":
            smtp.starttls()
            smtp.ehlo()
        user = _env("SMTP_USER")
        if user:
            smtp.login(user, os.getenv("SMTP_PASSWORD", ""))
        smtp.send_message(msg)
    return "smtp"


def _record(db: Session, n: Notification, channel: str, target: str, status: str,
            reason: str = "", provider: str = "", error: str = "") -> NotificationDelivery:
    row = NotificationDelivery(
        notification_id=n.id,
        user_id=n.user_id,
        channel=channel,
        target=(target or "")[:255],
        status=status,
        reason=reason,
        provider=provider or channel,
        attempts=1,
        last_error=(error or "")[:2000],
        sent_at=utcnow() if status == "sent" else None,
    )
    db.add(row)
    return row


def deliver_channel(db: Session, n: Notification, channel: str) -> NotificationDelivery:
    """Kirim satu notifikasi ke satu channel sesuai preferensi, DND, dan konfigurasi env."""
    if channel not in CHANNELS:
        return _record(db, n, channel, "", "failed", reason="unsupported_channel", error="channel tidak didukung")
    if channel == "in_app":
        return _record(db, n, "in_app", f"user:{n.user_id}", "sent", provider="inbox")
    pref = pick_preference(db, n.user_id, n.kind, channel)
    if pref is None or not pref.enabled:
        return _record(db, n, channel, "", "skipped", reason="disabled_by_preference")
    if within_dnd(pref):
        return _record(db, n, channel, "", "skipped", reason="dnd")

    target = ""
    try:
        if channel == "webhook":
            url = _env("NOTIFY_WEBHOOK_URL")
            if not url:
                return _record(db, n, channel, "", "skipped", reason="not_configured")
            target = _mask_url(url)
            provider = _send_webhook(url, _env("NOTIFY_WEBHOOK_SECRET"), n)
            return _record(db, n, channel, target, "sent", provider=provider)
        if channel == "slack":
            url = _env("NOTIFY_SLACK_WEBHOOK_URL")
            if not url:
                return _record(db, n, channel, "", "skipped", reason="not_configured")
            target = _mask_url(url)
            provider = _send_slack(url, n)
            return _record(db, n, channel, target, "sent", provider=provider)
        if channel == "telegram":
            token = _env("NOTIFY_TELEGRAM_BOT_TOKEN")
            chat_id = _env("NOTIFY_TELEGRAM_CHAT_ID")
            if not token or not chat_id:
                return _record(db, n, channel, "", "skipped", reason="not_configured")
            target = f"chat:{chat_id}"[:255]
            provider = _send_telegram(token, chat_id, n)
            return _record(db, n, channel, target, "sent", provider=provider)
        host = _env("SMTP_HOST")
        recipients = [r.strip() for r in _env("NOTIFY_EMAIL_TO").split(",") if r.strip()]
        if not host or not recipients:
            return _record(db, n, channel, "", "skipped", reason="smtp_not_configured")
        target = _mask_email(recipients[0])
        provider = _send_email(host, recipients, n)
        return _record(db, n, channel, target, "sent", provider=provider)
    except Exception as exc:  # kegagalan transport tidak boleh menggagalkan transaksi notifikasi
        return _record(db, n, channel, target, "failed", provider=channel,
                       error=f"{type(exc).__name__}: {exc}")


def dispatch_notification(db: Session, n: Notification,
                          channels: list[str] | tuple[str, ...] | None = None) -> list[NotificationDelivery]:
    """Catat dan kirim notifikasi ke channel eksternal (atau channel eksplisit)."""
    if n.id is None:
        db.flush()
    wanted = list(channels) if channels is not None else list(AUTO_CHANNELS)
    return [deliver_channel(db, n, ch) for ch in wanted]
