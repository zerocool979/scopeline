"""Deteksi bentrok penjadwalan penguji dan kalender beban."""
from sqlalchemy import select
from sqlalchemy.orm import Session

from .models import Assignment, Engagement, TesterUnavailability, User, engagement_members


def _overlaps(start_a, end_a, start_b, end_b) -> bool:
    return start_a <= end_b and start_b <= end_a


def find_member_conflicts(db: Session, engagement: Engagement, user_id: int) -> list[dict]:
    """Cari bentrok unavailable period, keanggotaan engagement lain, dan assignment lain."""
    user = db.get(User, user_id)
    if not user or user.role != "tester":
        return []
    conflicts: list[dict] = []
    unavail = (
        db.query(TesterUnavailability)
        .filter(
            TesterUnavailability.user_id == user_id,
            TesterUnavailability.start_date <= engagement.end_date,
            TesterUnavailability.end_date >= engagement.start_date,
        )
        .order_by(TesterUnavailability.start_date.asc())
        .all()
    )
    for item in unavail:
        conflicts.append({
            "type": "unavailability",
            "id": item.id,
            "period_type": item.period_type,
            "start_date": item.start_date.isoformat(),
            "end_date": item.end_date.isoformat(),
            "reason": item.reason,
        })
    other_ids = db.execute(
        select(engagement_members.c.engagement_id).where(
            engagement_members.c.user_id == user_id,
            engagement_members.c.engagement_id != engagement.id,
        )
    ).scalars().all()
    for other_id in other_ids:
        other = db.get(Engagement, other_id)
        if other and _overlaps(engagement.start_date, engagement.end_date, other.start_date, other.end_date):
            conflicts.append({
                "type": "engagement",
                "engagement_id": other.id,
                "name": other.name,
                "start_date": other.start_date.isoformat(),
                "end_date": other.end_date.isoformat(),
            })
    assignments = (
        db.query(Assignment)
        .filter(
            Assignment.assignee_id == user_id,
            Assignment.engagement_id != engagement.id,
            Assignment.due_date.is_not(None),
            Assignment.due_date >= engagement.start_date,
            Assignment.due_date <= engagement.end_date,
        )
        .all()
    )
    for assignment in assignments:
        conflicts.append({
            "type": "assignment",
            "assignment_id": assignment.id,
            "engagement_id": assignment.engagement_id,
            "assignable_type": assignment.assignable_type,
            "assignable_id": assignment.assignable_id,
            "due_date": assignment.due_date.isoformat(),
            "status": assignment.status,
        })
    return conflicts


def workload_calendar(db: Session, engagement: Engagement) -> dict:
    """Kalender beban per penguji untuk engagement dan periode tertentu."""
    member_ids = {row[0] for row in db.query(engagement_members.c.user_id).filter(
        engagement_members.c.engagement_id == engagement.id
    ).all()}
    users = (
        db.query(User)
        .filter(
            User.is_active.is_(True),
            (User.role == "tester") | (User.id.in_(member_ids or {-1})),
        )
        .order_by(User.username.asc())
        .all()
    )
    result = []
    for user in users:
        unavailability = (
            db.query(TesterUnavailability)
            .filter(TesterUnavailability.user_id == user.id)
            .order_by(TesterUnavailability.start_date.asc())
            .all()
        )
        engagement_ids = db.execute(
            select(engagement_members.c.engagement_id).where(engagement_members.c.user_id == user.id)
        ).scalars().all()
        engagements = []
        for eid in engagement_ids:
            e = db.get(Engagement, eid)
            if e:
                engagements.append({
                    "id": e.id,
                    "name": e.name,
                    "client": e.client,
                    "start_date": e.start_date.isoformat(),
                    "end_date": e.end_date.isoformat(),
                    "status": e.status,
                })
        engagements.sort(key=lambda x: x["start_date"])
        result.append({
            "user_id": user.id,
            "username": user.username,
            "full_name": user.full_name,
            "role": user.role,
            "is_member": user.id in member_ids,
            "unavailability": [
                {
                    "id": u.id,
                    "period_type": u.period_type,
                    "start_date": u.start_date.isoformat(),
                    "end_date": u.end_date.isoformat(),
                    "reason": u.reason,
                }
                for u in unavailability
            ],
            "engagements": engagements,
            "conflicts": find_member_conflicts(db, engagement, user.id),
        })
    return {
        "engagement_id": engagement.id,
        "engagement_name": engagement.name,
        "start_date": engagement.start_date.isoformat(),
        "end_date": engagement.end_date.isoformat(),
        "users": result,
    }
