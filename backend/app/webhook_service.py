"""Tahap 10 (Fase 6): dispatcher webhook outbound.

Event yang dipancarkan: finding.created, review.requested, retest.passed,
sla.breached, report.published, client.acknowledged, client.submitted.

Setiap pengiriman diberi tanda tangan HMAC-SHA256 pada header
`X-SCOPELINE-Signature` (`sha256=<hex>`), dicatat di `webhook_deliveries`,
dan dicoba ulang hingga WEBHOOK_MAX_ATTEMPTS dengan jeda singkat.
"""
from __future__ import annotations

import hashlib
import hmac as hmac_mod
import json
import logging
from datetime import datetime

import httpx
from sqlalchemy.orm import Session

from .models import User, Webhook, WebhookDelivery, utcnow
from .security import decrypt_secret

logger = logging.getLogger("scopeline.webhook")

WEBHOOK_EVENTS = (
    "finding.created", "review.requested", "retest.passed",
    "sla.breached", "report.published", "client.acknowledged", "client.submitted",
)
DEFAULT_MAX_ATTEMPTS = 3


def sign_payload(secret: str, body: bytes) -> str:
    return "sha256=" + hmac_mod.new(secret.encode("utf-8"), body, hashlib.sha256).hexdigest()


def _webhook_secret(webhook: Webhook) -> str:
    try:
        return decrypt_secret(webhook.secret_encrypted)
    except ValueError:
        return ""


def emit_event(db: Session, event: str, payload: dict, *, actor: User | None = None,
               max_attempts: int = DEFAULT_MAX_ATTEMPTS, timeout: float = 4.0) -> int:
    """Kirim event ke seluruh webhook aktif yang berlangganan. Return jumlah pengiriman."""
    if event not in WEBHOOK_EVENTS:
        raise ValueError(f"Event tidak dikenal: {event}")
    body = json.dumps({"event": event, "data": payload,
                       "occurred_at": utcnow().isoformat()},
                      default=str, separators=(",", ":"), ensure_ascii=False).encode()
    rows = db.query(Webhook).filter(Webhook.active.is_(True)).all()
    sent = 0
    for wh in rows:
        subscribed = wh.events or ""
        try:
            events = json.loads(subscribed) if subscribed else []
        except (TypeError, ValueError):
            events = []
        if events and event not in events:
            continue
        if wh.engagement_id is not None and payload.get("engagement_id") not in (None, wh.engagement_id):
            continue
        delivery = WebhookDelivery(webhook_id=wh.id, event=event, payload=body.decode("utf-8"),
                                   status="pending", attempts=0)
        db.add(delivery)
        db.flush()
        secret = _webhook_secret(wh)
        signature = sign_payload(secret, body)
        delivery.signature = signature
        headers = {
            "Content-Type": "application/json",
            "X-SCOPELINE-Event": event,
            "X-SCOPELINE-Signature": signature,
        }
        for attempt in range(1, max_attempts + 1):
            delivery.attempts = attempt
            try:
                resp = httpx.post(wh.url, content=body, headers=headers, timeout=timeout)
                delivery.response_code = resp.status_code
                if 200 <= resp.status_code < 300:
                    delivery.status = "delivered"
                    delivery.delivered_at = utcnow()
                    delivery.last_error = ""
                    sent += 1
                    break
                delivery.last_error = f"HTTP {resp.status_code}"
            except httpx.HTTPError as exc:
                delivery.last_error = str(exc)[:500]
            delivery.status = "failed"
        db.flush()
    if actor is not None:
        pass  # audit dilakukan oleh pemanggil agar konteks lengkap
    db.commit()
    return sent


def recent_deliveries(db: Session, webhook_id: int, limit: int = 50) -> list[WebhookDelivery]:
    return (db.query(WebhookDelivery).filter(WebhookDelivery.webhook_id == webhook_id)
            .order_by(WebhookDelivery.id.desc()).limit(limit).all())


def replay_delivery(db: Session, delivery: WebhookDelivery, *, timeout: float = 4.0) -> WebhookDelivery:
    """Ulangi satu pengiriman gagal dengan percobaan tambahan."""
    wh = db.get(Webhook, delivery.webhook_id)
    if wh is None:
        return delivery
    body = delivery.payload.encode("utf-8")
    delivery.attempts += 1
    try:
        resp = httpx.post(wh.url, content=body,
                          headers={"Content-Type": "application/json",
                                   "X-SCOPELINE-Event": delivery.event,
                                   "X-SCOPELINE-Signature": delivery.signature},
                          timeout=timeout)
        delivery.response_code = resp.status_code
        if 200 <= resp.status_code < 300:
            delivery.status = "delivered"
            delivery.delivered_at = utcnow()
            delivery.last_error = ""
        else:
            delivery.last_error = f"HTTP {resp.status_code}"
    except httpx.HTTPError as exc:
        delivery.last_error = str(exc)[:500]
    db.commit()
    return delivery


def safe_emit(db: Session, event: str, payload: dict) -> None:
    """Emit event tanpa pernah mengganggu alur utama (dipakai di router)."""
    try:
        emit_event(db, event, payload)
    except Exception:  # noqa: BLE001 - webhook tidak boleh memutus operasi
        logger.exception("webhook emit gagal untuk %s", event)
