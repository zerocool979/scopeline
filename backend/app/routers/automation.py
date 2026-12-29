"""Tahap 10 (Fase 6): otomasi terjadwal dan webhook outbound nyata.

- POST /api/automation/sla-sweep & /meeting-sweep (sudah ada, tetap).
- GET  /api/automation — daftar otomasi beserta waktu jalan terakhir dari audit log.
- CRUD /api/automation/webhooks — endpoint outbound dengan rahasia terenkripsi.
- GET  /api/automation/webhooks/{id}/deliveries — log pengiriman (HMAC, retry, status).
- POST /api/automation/webhooks/{id}/deliveries/{did}/replay — kirim ulang gagal.
- POST /api/automation/emit — uji kirim event (lead/admin), dipakai juga oleh test.
"""
import json

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from .. import audit
from ..automation_service import run_due_meetings, sla_sweep
from ..database import get_db
from ..deps import (
    accessible_engagements,
    current_user,
    load_engagement,
    require_roles,
)
from ..models import (
    AuditLog,
    User,
    Webhook,
    WebhookDelivery,
    utcnow,
)
from ..schemas import WebhookCreate, WebhookUpdate
from ..security import decrypt_secret, encrypt_secret
from ..webhook_service import (
    WEBHOOK_EVENTS,
    emit_event,
    recent_deliveries,
    replay_delivery,
)

router = APIRouter(prefix="/api/automation", tags=["automation"])

_AUTOMATIONS = (
    ("sla-sweep", "SLA sweep (breach + eskalasi)"),
    ("meeting-sweep", "MoM draft dari jadwal rapat jatuh tempo"),
    ("retest-automation", "Remediation ticket & regression check otomatis"),
)


@router.post("/sla-sweep", response_model=dict)
def run_global_sla_sweep(
    db: Session = Depends(get_db),
    user: User = Depends(require_roles("lead", "admin")),
):
    """Jalankan sweep SLA untuk seluruh engagement yang dapat diakses operator."""
    ids = [e.id for e in accessible_engagements(db, user)]
    return sla_sweep(db, ids, actor=user)


@router.post("/meeting-sweep", response_model=dict)
def run_meeting_sweep(
    db: Session = Depends(get_db),
    user: User = Depends(require_roles("lead", "admin")),
):
    """Buat MoM draft dari jadwal rapat yang sudah jatuh tempo."""
    ids = [e.id for e in accessible_engagements(db, user)]
    return run_due_meetings(db, ids, actor=user)


@router.get("")
def list_automations(
    db: Session = Depends(get_db),
    user: User = Depends(current_user),
    engagement_id: int | None = Query(None),
):
    """Daftar otomasi bawaan + waktu jalan terakhir dari log audit (bukan stub)."""
    out = []
    for key, label in _AUTOMATIONS:
        q = (db.query(AuditLog)
             .filter(AuditLog.action.in_(_automation_actions(key)))
             .order_by(AuditLog.id.desc()))
        if engagement_id is not None:
            q = q.filter(AuditLog.entity_id == engagement_id)
        last = q.first()
        out.append({
            "id": key, "name": label, "type": "scheduled",
            "status": "active",
            "last_run": last.created_at.isoformat() if last else None,
            "last_actor": last.username if last else None,
        })
    return out


def _automation_actions(key: str) -> list[str]:
    return {
        "sla-sweep": ["sla_sweep_completed", "sla_breach", "sla_escalated"],
        "meeting-sweep": ["meeting_mom_created", "meeting_sweep_completed"],
        "retest-automation": ["remediation_ticket_auto_created", "regression_check_auto_created",
                              "regression_sweep_created", "fix_verification_synced"],
    }[key]


# ---------- Webhook outbound ----------

def _load_webhook(db: Session, user: User, wid: int) -> Webhook:
    wh = db.get(Webhook, wid)
    if not wh:
        raise HTTPException(404, "Webhook tidak ditemukan")
    if wh.engagement_id is not None:
        load_engagement(db, user, wh.engagement_id)
    elif user.role not in ("lead", "admin"):
        raise HTTPException(403, "Hanya Project Manager/Admin yang melihat webhook global")
    return wh


def _webhook_out(wh: Webhook) -> dict:
    try:
        events = json.loads(wh.events) if wh.events else []
    except (TypeError, ValueError):
        events = []
    return {
        "id": wh.id, "engagement_id": wh.engagement_id, "url": wh.url,
        "events": events, "active": wh.active,
        "created_by_id": wh.created_by_id, "created_at": wh.created_at.isoformat(),
    }


@router.get("/webhooks")
def list_webhooks(db: Session = Depends(get_db), user: User = Depends(require_roles("lead", "admin")),
                  engagement_id: int | None = Query(None)):
    if engagement_id is not None:
        load_engagement(db, user, engagement_id)
        rows = db.query(Webhook).filter(Webhook.engagement_id == engagement_id).all()
    else:
        ids = [e.id for e in accessible_engagements(db, user)]
        rows = db.query(Webhook).filter(Webhook.engagement_id.in_(ids or [0])).all()
    return [_webhook_out(wh) for wh in rows]


def _assert_public_url(url: str) -> None:
    """SSRF guard: tolak URL yang mengarah ke host internal/loopback/metadata."""
    import ipaddress
    import socket
    from urllib.parse import urlparse

    from ..config import settings

    if settings.webhook_allow_private:
        return  # mode uji/integrasi lokal
    parsed = urlparse(url)
    host = parsed.hostname or ""
    if host in ("localhost", "") or host.endswith(".local") or host.endswith(".internal"):
        raise HTTPException(422, "URL webhook tidak boleh mengarah ke host internal")
    try:
        infos = socket.getaddrinfo(host, parsed.port or (443 if parsed.scheme == "https" else 80))
    except OSError as exc:
        raise HTTPException(422, f"Host webhook tidak dapat diresolusi: {exc}")
    for info in infos:
        ip = ipaddress.ip_address(info[4][0])
        if ip.is_private or ip.is_loopback or ip.is_link_local or ip.is_reserved or ip.is_multicast:
            raise HTTPException(422,
                                "URL webhook tidak boleh mengarah ke alamat internal "
                                "(proteksi SSRF)")


@router.post("/webhooks", status_code=201)
def create_webhook(data: WebhookCreate, db: Session = Depends(get_db),
                   user: User = Depends(require_roles("lead", "admin"))):
    if data.engagement_id is not None:
        load_engagement(db, user, data.engagement_id)
    url = data.url.strip()
    if not url.startswith(("http://", "https://")):
        raise HTTPException(422, "URL webhook harus http(s)")
    _assert_public_url(url)
    events = [e for e in (data.events or []) if e in WEBHOOK_EVENTS]
    unknown = [e for e in (data.events or []) if e not in WEBHOOK_EVENTS]
    if unknown:
        raise HTTPException(422, f"Event tidak dikenal: {', '.join(unknown)}")
    wh = Webhook(
        engagement_id=data.engagement_id, url=url[:2000],
        secret_encrypted=encrypt_secret(data.secret or ""),
        events=json.dumps(events), active=True, created_by_id=user.id,
    )
    db.add(wh)
    db.flush()
    audit.log(db, user, "webhook_created", "webhook", wh.id, f"{url} events:{events}")
    db.commit()
    return _webhook_out(wh)


@router.patch("/webhooks/{wid}")
def update_webhook(wid: int, data: WebhookUpdate, db: Session = Depends(get_db),
                   user: User = Depends(require_roles("lead", "admin"))):
    wh = _load_webhook(db, user, wid)
    changes = data.model_dump(exclude_unset=True)
    if "url" in changes and changes["url"] is not None:
        if not str(changes["url"]).startswith(("http://", "https://")):
            raise HTTPException(422, "URL webhook harus http(s)")
    if "events" in changes and changes["events"] is not None:
        unknown = [e for e in changes["events"] if e not in WEBHOOK_EVENTS]
        if unknown:
            raise HTTPException(422, f"Event tidak dikenal: {', '.join(unknown)}")
        wh.events = json.dumps(changes["events"])
    if "secret" in changes and changes["secret"] is not None:
        wh.secret_encrypted = encrypt_secret(changes["secret"])
    if "active" in changes and changes["active"] is not None:
        wh.active = bool(changes["active"])
    audit.log(db, user, "webhook_updated", "webhook", wid, ", ".join(k for k in changes))
    db.commit()
    return _webhook_out(wh)


@router.delete("/webhooks/{wid}", status_code=204)
def delete_webhook(wid: int, db: Session = Depends(get_db),
                   user: User = Depends(require_roles("lead", "admin"))):
    wh = _load_webhook(db, user, wid)
    db.delete(wh)
    audit.log(db, user, "webhook_deleted", "webhook", wid, wh.url)
    db.commit()
    return None


@router.get("/webhooks/{wid}/deliveries")
def list_webhook_deliveries(wid: int, db: Session = Depends(get_db),
                            user: User = Depends(require_roles("lead", "admin"))):
    wh = _load_webhook(db, user, wid)
    return [{
        "id": d.id, "event": d.event, "status": d.status, "attempts": d.attempts,
        "response_code": d.response_code, "last_error": d.last_error,
        "signature": d.signature,
        "payload": d.payload,
        "created_at": d.created_at.isoformat(),
        "delivered_at": d.delivered_at.isoformat() if d.delivered_at else None,
    } for d in recent_deliveries(db, wid, 50)]


@router.post("/webhooks/{wid}/deliveries/{did}/replay")
def replay_webhook_delivery(wid: int, did: int, db: Session = Depends(get_db),
                            user: User = Depends(require_roles("lead", "admin"))):
    wh = _load_webhook(db, user, wid)
    d = db.get(WebhookDelivery, did)
    if not d or d.webhook_id != wh.id:
        raise HTTPException(404, "Delivery tidak ditemukan")
    replay_delivery(db, d)
    audit.log(db, user, "webhook_replayed", "webhook_delivery", d.id, f"status:{d.status}")
    db.commit()
    return {"id": d.id, "status": d.status, "attempts": d.attempts,
            "response_code": d.response_code}


class EmitIn(BaseModel):
    event: str = Field(min_length=1, max_length=64)
    payload: dict = Field(default_factory=dict)


@router.post("/emit")
def emit_webhook_event(data: EmitIn, db: Session = Depends(get_db),
                       user: User = Depends(require_roles("lead", "admin"))):
    """Kirim event uji/cron ke webhook yang berlangganan (dipakai scheduler & test)."""
    if data.event not in WEBHOOK_EVENTS:
        raise HTTPException(422, f"Event tidak dikenal; pilih salah satu: {', '.join(WEBHOOK_EVENTS)}")
    sent = emit_event(db, data.event, data.payload, actor=user)
    audit.log(db, user, "webhook_event_emitted", "webhook", None, f"{data.event} terkirim:{sent}")
    db.commit()
    return {"event": data.event, "deliveries_sent": sent}
