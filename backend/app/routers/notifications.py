from fastapi import APIRouter, Depends, HTTPException, Query, Request
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session

from .. import audit
from ..automation_service import sla_sweep
from ..database import SessionLocal, get_db
from ..deps import (
    STAFF,
    accessible_engagements,
    current_user,
    load_engagement,
    realtime_user,
    require_roles,
)
from ..models import (
    Notification,
    NotificationDelivery,
    NotificationDigest,
    NotificationEscalation,
    NotificationPreference,
    User,
    utcnow,
)
from ..notification_delivery import CHANNELS, dispatch_notification
from ..realtime import clamp_timeout, stream_user_notifications, with_ready
from ..schemas import (
    NotificationDeliverIn,
    NotificationDeliveryOut,
    NotificationDigestIn,
    NotificationDigestOut,
    NotificationEscalationIn,
    NotificationEscalationOut,
    NotificationEscalationUpdate,
    NotificationIn,
    NotificationOut,
    NotificationPreferenceIn,
    NotificationPreferenceOut,
    NotificationPreferenceUpdate,
    NotificationUpdate,
)

SSE_HEADERS = {"Cache-Control": "no-cache", "X-Accel-Buffering": "no", "Connection": "keep-alive"}

router = APIRouter(prefix="/api/notifications", tags=["notifications"])


def _sweep_user_sla(db: Session, user: User) -> None:
    """Jalankan sweep SLA untuk engagement yang dapat diakses user.

    Aplikasi ini tidak memakai worker eksternal; sweep dijalankan secara lazy
    saat inbox dibuka agar breach/escalation tetap otomatis.
    """
    ids = [e.id for e in accessible_engagements(db, user)]
    if ids:
        sla_sweep(db, ids, actor=user)


# ---------- Notification Preferences ----------
@router.get("/preferences", response_model=list[NotificationPreferenceOut])
def list_notification_preferences(
    db: Session = Depends(get_db),
    user: User = Depends(current_user),
    kind: str | None = Query(None),
):
    q = db.query(NotificationPreference).filter(NotificationPreference.user_id == user.id)
    if kind:
        q = q.filter(NotificationPreference.kind == kind)
    return [NotificationPreferenceOut.model_validate(p) for p in q.all()]


@router.post("/preferences", response_model=NotificationPreferenceOut, status_code=201)
def create_notification_preference(
    data: NotificationPreferenceIn,
    db: Session = Depends(get_db),
    user: User = Depends(current_user),
):
    existing = (
        db.query(NotificationPreference)
        .filter(NotificationPreference.user_id == user.id, NotificationPreference.kind == data.kind)
        .first()
    )
    if existing:
        raise HTTPException(409, "Preference untuk jenis notifikasi ini sudah ada")
    p = NotificationPreference(
        user_id=user.id,
        kind=data.kind,
        channel=data.channel,
        enabled=data.enabled,
        dnd_start=data.dnd_start,
        dnd_end=data.dnd_end,
    )
    db.add(p)
    db.flush()
    audit.log(db, user, "notification_preference_created", "notification_preference", p.id, data.kind)
    db.commit()
    return NotificationPreferenceOut.model_validate(p)


@router.patch("/preferences/{pid}", response_model=NotificationPreferenceOut)
def update_notification_preference(
    pid: int,
    data: NotificationPreferenceUpdate,
    db: Session = Depends(get_db),
    user: User = Depends(current_user),
):
    p = db.get(NotificationPreference, pid)
    if not p or p.user_id != user.id:
        raise HTTPException(404, "Preferensi notifikasi tidak ditemukan")
    changes = data.model_dump(exclude_unset=True)
    for field, value in changes.items():
        if value is not None:
            setattr(p, field, value)
    audit.log(db, user, "notification_preference_updated", "notification_preference", pid, ", ".join(changes))
    db.commit()
    return NotificationPreferenceOut.model_validate(p)


@router.delete("/preferences/{pid}", status_code=204)
def delete_notification_preference(
    pid: int,
    db: Session = Depends(get_db),
    user: User = Depends(current_user),
):
    p = db.get(NotificationPreference, pid)
    if not p or p.user_id != user.id:
        raise HTTPException(404, "Preferensi notifikasi tidak ditemukan")
    db.delete(p)
    audit.log(db, user, "notification_preference_deleted", "notification_preference", pid, "")
    db.commit()
    return None


# ---------- Notifications ----------
@router.get("/unread-count", response_model=dict)
def count_unread_notifications(
    db: Session = Depends(get_db),
    user: User = Depends(current_user),
):
    _sweep_user_sla(db, user)
    count = db.query(Notification).filter(
        Notification.user_id == user.id,
        Notification.read_at.is_(None),
    ).count()
    return {"count": count}


@router.get("/stream")
def stream_notifications(
    request: Request,
    after_id: int | None = Query(None, ge=0),
    timeout: float = Query(25.0, ge=0, le=60),
    user: User = Depends(realtime_user),
):
    with SessionLocal() as db:
        actor = db.get(User, user.id)
        if actor is not None:
            _sweep_user_sla(db, actor)
            db.commit()
        if after_id is None:
            last = (
                db.query(Notification.id)
                .filter(Notification.user_id == user.id)
                .order_by(Notification.id.desc())
                .first()
            )
            after_id = last[0] if last else 0
    return StreamingResponse(
        with_ready(stream_user_notifications(user.id, after_id, clamp_timeout(timeout), request),
                   {"user_id": user.id, "after_id": after_id}),
        media_type="text/event-stream",
        headers=SSE_HEADERS,
    )


@router.get("", response_model=list[NotificationOut])
def list_notifications(
    db: Session = Depends(get_db),
    user: User = Depends(current_user),
    kind: str | None = Query(None),
    unread_only: bool = Query(False),
    limit: int = Query(100, ge=1, le=1000),
    offset: int = Query(0, ge=0),
):
    _sweep_user_sla(db, user)
    q = db.query(Notification).filter(Notification.user_id == user.id)
    if kind:
        q = q.filter(Notification.kind == kind)
    if unread_only:
        q = q.filter(Notification.read_at.is_(None))
    q = q.order_by(Notification.created_at.desc()).offset(offset).limit(limit)
    return [NotificationOut.model_validate(n) for n in q.all()]


@router.post("", response_model=NotificationOut, status_code=201)
def create_notification(
    data: NotificationIn,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles(*STAFF)),
):
    n = Notification(
        user_id=data.user_id,
        actor_id=data.actor_id,
        kind=data.kind,
        title=data.title,
        body=data.body,
        entity_type=data.entity_type,
        entity_id=data.entity_id,
        link=data.link,
    )
    db.add(n)
    db.flush()
    dispatch_notification(db, n)
    audit.log(db, user, "notification_created", "notification", n.id, data.title)
    db.commit()
    return NotificationOut.model_validate(n)


@router.get("/{nid}/deliveries", response_model=list[NotificationDeliveryOut])
def list_notification_deliveries(
    nid: int,
    db: Session = Depends(get_db),
    user: User = Depends(current_user),
):
    n = db.get(Notification, nid)
    if not n or n.user_id != user.id:
        raise HTTPException(404, "Notifikasi tidak ditemukan")
    rows = (
        db.query(NotificationDelivery)
        .filter(NotificationDelivery.notification_id == nid)
        .order_by(NotificationDelivery.id.desc())
        .all()
    )
    return [NotificationDeliveryOut.model_validate(d) for d in rows]


@router.post("/{nid}/deliver", response_model=NotificationDeliveryOut, status_code=201)
def deliver_notification(
    nid: int,
    data: NotificationDeliverIn | None = None,
    db: Session = Depends(get_db),
    user: User = Depends(current_user),
):
    n = db.get(Notification, nid)
    if not n or n.user_id != user.id:
        raise HTTPException(404, "Notifikasi tidak ditemukan")
    channel = (data.channel if data and data.channel else "")
    if channel:
        if channel not in CHANNELS:
            raise HTTPException(400, "Channel tidak didukung")
        rows = dispatch_notification(db, n, [channel])
    else:
        rows = dispatch_notification(db, n)
    row = rows[0]
    audit.log(db, user, "notification_delivered", "notification", nid, row.channel)
    db.commit()
    return NotificationDeliveryOut.model_validate(row)


@router.patch("/{nid}", response_model=NotificationOut)
def update_notification(
    nid: int,
    data: NotificationUpdate,
    db: Session = Depends(get_db),
    user: User = Depends(current_user),
):
    n = db.get(Notification, nid)
    if not n or n.user_id != user.id:
        raise HTTPException(404, "Notifikasi tidak ditemukan")
    changes = data.model_dump(exclude_unset=True)
    for field, value in changes.items():
        if value is not None:
            setattr(n, field, value)
    audit.log(db, user, "notification_updated", "notification", nid, ", ".join(changes))
    db.commit()
    return NotificationOut.model_validate(n)


@router.delete("/{nid}", status_code=204)
def delete_notification(
    nid: int,
    db: Session = Depends(get_db),
    user: User = Depends(current_user),
):
    n = db.get(Notification, nid)
    if not n or n.user_id != user.id:
        raise HTTPException(404, "Notifikasi tidak ditemukan")
    db.delete(n)
    audit.log(db, user, "notification_deleted", "notification", nid, "")
    db.commit()
    return None


@router.post("/{nid}/read", response_model=NotificationOut)
def mark_notification_read(
    nid: int,
    db: Session = Depends(get_db),
    user: User = Depends(current_user),
):
    n = db.get(Notification, nid)
    if not n or n.user_id != user.id:
        raise HTTPException(404, "Notifikasi tidak ditemukan")
    n.read_at = utcnow()
    audit.log(db, user, "notification_read", "notification", nid, "")
    db.commit()
    return NotificationOut.model_validate(n)


@router.post("/read-all", response_model=dict)
def mark_all_notifications_read(
    db: Session = Depends(get_db),
    user: User = Depends(current_user),
):
    updated = db.query(Notification).filter(
        Notification.user_id == user.id,
        Notification.read_at.is_(None),
    ).update({Notification.read_at: utcnow()}, synchronize_session=False)
    db.commit()
    return {"marked_read": True, "updated": updated}


# ---------- Notification Digests ----------
@router.get("/digests", response_model=list[NotificationDigestOut])
def list_notification_digests(
    db: Session = Depends(get_db),
    user: User = Depends(current_user),
    digest_type: str | None = Query(None),
):
    q = db.query(NotificationDigest).filter(NotificationDigest.user_id == user.id)
    if digest_type:
        q = q.filter(NotificationDigest.digest_type == digest_type)
    return [NotificationDigestOut.model_validate(d) for d in q.order_by(NotificationDigest.digest_date.desc()).all()]


@router.post("/digests", response_model=NotificationDigestOut, status_code=201)
def create_notification_digest(
    data: NotificationDigestIn,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles(*STAFF)),
):
    d = NotificationDigest(
        user_id=user.id,
        digest_type=data.digest_type,
        digest_date=data.digest_date,
        notification_count=data.notification_count,
        sent_at=data.sent_at,
    )
    db.add(d)
    db.flush()
    audit.log(db, user, "notification_digest_created", "notification_digest", d.id, data.digest_type)
    db.commit()
    return NotificationDigestOut.model_validate(d)


# ---------- Notification Escalations ----------
@router.get("/escalations", response_model=list[NotificationEscalationOut])
def list_notification_escalations(
    db: Session = Depends(get_db),
    user: User = Depends(current_user),
    notification_id: int | None = Query(None),
):
    q = db.query(NotificationEscalation).join(Notification).filter(Notification.user_id == user.id)
    if notification_id is not None:
        q = q.filter(NotificationEscalation.notification_id == notification_id)
    return [NotificationEscalationOut.model_validate(e) for e in q.all()]


@router.post("/escalations", response_model=NotificationEscalationOut, status_code=201)
def create_notification_escalation(
    data: NotificationEscalationIn,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles(*STAFF)),
):
    n = db.get(Notification, data.notification_id)
    if not n or n.user_id != user.id:
        raise HTTPException(404, "Notifikasi tidak ditemukan")
    e = NotificationEscalation(
        notification_id=data.notification_id,
        escalation_level=data.escalation_level,
        escalated_at=data.escalated_at,
        resolved_at=data.resolved_at,
    )
    db.add(e)
    db.flush()
    audit.log(db, user, "notification_escalation_created", "notification_escalation", e.id, str(data.notification_id))
    db.commit()
    return NotificationEscalationOut.model_validate(e)


@router.patch("/escalations/{eid}", response_model=NotificationEscalationOut)
def update_notification_escalation(
    eid: int,
    data: NotificationEscalationUpdate,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles(*STAFF)),
):
    e = db.get(NotificationEscalation, eid)
    if not e:
        raise HTTPException(404, "Escalation tidak ditemukan")
    n = db.get(Notification, e.notification_id)
    if not n or n.user_id != user.id:
        raise HTTPException(403, "Tidak memiliki akses ke escalation ini")
    changes = data.model_dump(exclude_unset=True)
    for field, value in changes.items():
        if value is not None:
            setattr(e, field, value)
    audit.log(db, user, "notification_escalation_updated", "notification_escalation", eid, ", ".join(changes))
    db.commit()
    return NotificationEscalationOut.model_validate(e)
