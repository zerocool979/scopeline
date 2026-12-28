"""Helper pembuatan notifikasi dan deteksi @mention untuk fondasi kolaborasi."""
import re

from sqlalchemy.orm import Session

from .models import Engagement, Notification, User, utcnow

MENTION_RE = re.compile(r"@([A-Za-z0-9_.-]{3,64})")


def notify(db: Session, user_id: int, kind: str, title: str, body: str = "",
           entity_type: str = "", entity_id: int | None = None, link: str = "",
           actor_id: int | None = None) -> Notification | None:
    if not user_id or user_id == actor_id:
        return None
    row = Notification(user_id=user_id, actor_id=actor_id, kind=kind, title=title[:200],
                       body=body[:500], entity_type=entity_type, entity_id=entity_id,
                       link=link[:255], created_at=utcnow())
    db.add(row)
    db.flush()
    from .notification_delivery import dispatch_notification
    dispatch_notification(db, row)
    return row


def notify_many(db: Session, user_ids, kind: str, title: str, body: str = "",
                entity_type: str = "", entity_id: int | None = None, link: str = "",
                actor_id: int | None = None, exclude: set[int] | None = None) -> int:
    skip = set(exclude or ())
    if actor_id:
        skip.add(actor_id)
    count = 0
    for uid in dict.fromkeys(user_ids):
        if uid and uid not in skip:
            notify(db, uid, kind, title, body, entity_type, entity_id, link, actor_id)
            count += 1
    return count


def engagement_recipients(e: Engagement, *, include_lead: bool = True) -> list[int]:
    ids = [m.id for m in e.members]
    if include_lead and e.created_by_id:
        ids.append(e.created_by_id)
    return list(dict.fromkeys(ids))


def notify_mentions(db: Session, e: Engagement, body: str, actor: User,
                    entity_type: str, entity_id: int, link: str) -> int:
    names = set(MENTION_RE.findall(body or ""))
    if not names:
        return 0
    allowed = {m.id for m in e.members}
    if e.created_by_id:
        allowed.add(e.created_by_id)
    users = db.query(User).filter(User.username.in_(names), User.is_active.is_(True)).all()
    return notify_many(db, [u.id for u in users if u.id in allowed], "mention",
                       f"@{actor.username} menyebut Anda", (body or "")[:500],
                       entity_type, entity_id, link, actor.id)
