from datetime import UTC, datetime
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from .. import audit
from ..database import get_db
from ..deps import (
    STAFF,
    accessible_engagements,
    current_user,
    load_engagement,
    require_roles,
)
from ..models import (
    AutoBotNotification,
    Engagement,
    User,
    utcnow,
)
from ..schemas import (
    AutoBotNotificationIn,
    AutoBotNotificationOut,
)

router = APIRouter(prefix="/api/engagements/{eid}/auto-bot-notifications", tags=["auto_bot_notification"])


@router.get("", response_model=list[AutoBotNotificationOut])
def list_auto_bot_notifications(
    eid: int,
    db: Session = Depends(get_db),
    user: User = Depends(current_user),
    channel: str | None = Query(None),
    event_type: str | None = Query(None),
    delivered: bool | None = Query(None),
):
    load_engagement(db, user, eid)
    q = db.query(AutoBotNotification).filter(AutoBotNotification.engagement_id == eid)
    if channel:
        q = q.filter(AutoBotNotification.channel == channel)
    if event_type:
        q = q.filter(AutoBotNotification.event_type == event_type)
    if delivered is not None:
        q = q.filter(AutoBotNotification.delivered == delivered)
    return [AutoBotNotificationOut.model_validate(n) for n in q.order_by(AutoBotNotification.created_at.desc()).all()]


@router.post("", response_model=AutoBotNotificationOut, status_code=201)
def create_auto_bot_notification(
    eid: int,
    data: AutoBotNotificationIn,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles("lead", "reviewer", "admin")),
):
    e = load_engagement(db, user, eid)
    n = AutoBotNotification(
        engagement_id=e.id,
        channel=data.channel,
        event_type=data.event_type,
        title=data.title,
        body=data.body,
        entity_type=data.entity_type,
        entity_id=data.entity_id,
        delivered=False,
    )
    db.add(n)
    db.flush()
    audit.log(db, user, "auto_bot_notification_created", "auto_bot_notification", n.id, f"{data.channel}:{data.event_type}")
    db.commit()
    return AutoBotNotificationOut.model_validate(n)


@router.patch("/{n_id}/deliver", response_model=AutoBotNotificationOut)
def mark_as_delivered(
    eid: int,
    n_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles("lead", "reviewer", "admin")),
):
    load_engagement(db, user, eid)
    n = db.get(AutoBotNotification, n_id)
    if not n or n.engagement_id != eid:
        raise HTTPException(404, "Notifikasi tidak ditemukan")
    n.delivered = True
    n.delivered_at = datetime.now(UTC).replace(tzinfo=None)
    audit.log(db, user, "auto_bot_notification_delivered", "auto_bot_notification", n_id, "")
    db.commit()
    return AutoBotNotificationOut.model_validate(n)


@router.delete("/{n_id}", status_code=204)
def delete_auto_bot_notification(
    eid: int,
    n_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles("lead", "reviewer", "admin")),
):
    load_engagement(db, user, eid)
    n = db.get(AutoBotNotification, n_id)
    if not n or n.engagement_id != eid:
        raise HTTPException(404, "Notifikasi tidak ditemukan")
    db.delete(n)
    audit.log(db, user, "auto_bot_notification_deleted", "auto_bot_notification", n_id, "")
    db.commit()
    return None
