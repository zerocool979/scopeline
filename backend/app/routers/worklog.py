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
    Engagement,
    Finding,
    Ticket,
    Worklog,
    User,
    utcnow,
)
from ..schemas import (
    WorklogIn,
    WorklogOut,
    WorklogUpdate,
)

router = APIRouter(prefix="/api/engagements/{eid}/worklogs", tags=["worklogs"])


def _validate_entity(db: Session, eid: int, entity_type: str, entity_id: int):
    if entity_type == "ticket":
        obj = db.get(Ticket, entity_id)
    elif entity_type == "finding":
        obj = db.get(Finding, entity_id)
    else:
        raise HTTPException(422, "Jenis entitas tidak valid")
    if not obj or obj.engagement_id != eid:
        raise HTTPException(404, f"{entity_type} tidak ditemukan dalam engagement ini")
    return obj


@router.get("/summary", response_model=dict)
def worklog_summary(
    eid: int,
    db: Session = Depends(get_db),
    user: User = Depends(current_user),
    entity_type: str | None = None,
    entity_id: int | None = None,
    user_id: int | None = None,
    billable_only: bool = False,
):
    load_engagement(db, user, eid)
    q = db.query(Worklog).filter(Worklog.engagement_id == eid)
    if entity_type:
        q = q.filter(Worklog.entity_type == entity_type)
    if entity_id is not None:
        q = q.filter(Worklog.entity_id == entity_id)
    if user_id is not None:
        q = q.filter(Worklog.user_id == user_id)
    if billable_only:
        q = q.filter(Worklog.is_billable.is_(True))
    rows = q.all()
    total_minutes = sum(r.duration_minutes for r in rows)
    billable_minutes = sum(r.duration_minutes for r in rows if r.is_billable)
    per_user = {}
    per_activity = {}
    for r in rows:
        per_user[r.user_id] = per_user.get(r.user_id, 0) + r.duration_minutes
        per_activity[r.activity] = per_activity.get(r.activity, 0) + r.duration_minutes
    return {
        "engagement_id": eid,
        "total_minutes": total_minutes,
        "billable_minutes": billable_minutes,
        "total_hours": round(total_minutes / 60, 2),
        "billable_hours": round(billable_minutes / 60, 2),
        "count": len(rows),
        "per_user": per_user,
        "per_activity": per_activity,
    }


@router.get("", response_model=list[WorklogOut])
def list_worklogs(
    eid: int,
    db: Session = Depends(get_db),
    user: User = Depends(current_user),
    entity_type: str | None = Query(None),
    entity_id: int | None = Query(None),
    user_id: int | None = Query(None),
):
    load_engagement(db, user, eid)
    q = db.query(Worklog).filter(Worklog.engagement_id == eid)
    if entity_type:
        q = q.filter(Worklog.entity_type == entity_type)
    if entity_id is not None:
        q = q.filter(Worklog.entity_id == entity_id)
    if user_id is not None:
        q = q.filter(Worklog.user_id == user_id)
    return [WorklogOut.model_validate(w) for w in q.order_by(Worklog.created_at.desc()).all()]


@router.post("", response_model=WorklogOut, status_code=201)
def create_worklog(
    eid: int,
    data: WorklogIn,
    db: Session = Depends(get_db),
    user: User = Depends(current_user),
):
    load_engagement(db, user, eid)
    _validate_entity(db, eid, data.entity_type, data.entity_id)
    allowed_activities = ("investigation", "testing", "reporting", "review", "meeting", "other")
    if data.activity not in allowed_activities:
        raise HTTPException(422, "Aktivitas tidak valid")

    started = datetime.fromisoformat(data.started_at) if data.started_at else datetime.now(UTC).replace(tzinfo=None)
    stopped = datetime.fromisoformat(data.stopped_at) if data.stopped_at else None
    duration = data.duration_minutes
    if stopped and started and duration == 0:
        delta = stopped - started
        duration = int(delta.total_seconds() / 60)

    w = Worklog(
        engagement_id=eid,
        entity_type=data.entity_type,
        entity_id=data.entity_id,
        user_id=user.id,
        activity=data.activity,
        description=data.description,
        started_at=started,
        stopped_at=stopped,
        duration_minutes=duration,
        is_billable=data.is_billable,
    )
    db.add(w)
    db.flush()
    audit.log(db, user, "worklog_created", "worklog", w.id, f"{data.entity_type}:{data.entity_id}")
    db.commit()
    return WorklogOut.model_validate(w)


@router.get("/{wid}", response_model=WorklogOut)
def get_worklog(eid: int, wid: int, db: Session = Depends(get_db), user: User = Depends(current_user)):
    load_engagement(db, user, eid)
    w = db.get(Worklog, wid)
    if not w or w.engagement_id != eid:
        raise HTTPException(404, "Worklog tidak ditemukan")
    return WorklogOut.model_validate(w)


@router.patch("/{wid}", response_model=WorklogOut)
def update_worklog(
    eid: int,
    wid: int,
    data: WorklogUpdate,
    db: Session = Depends(get_db),
    user: User = Depends(current_user),
):
    load_engagement(db, user, eid)
    w = db.get(Worklog, wid)
    if not w or w.engagement_id != eid:
        raise HTTPException(404, "Worklog tidak ditemukan")
    if w.user_id != user.id and user.role not in ("lead", "admin"):
        raise HTTPException(403, "Hanya pemilik worklog atau lead/admin yang dapat mengubah")
    changes = data.model_dump(exclude_unset=True)
    for field, value in changes.items():
        if value is not None:
            setattr(w, field, value)
    # Recompute duration if both timestamps changed
    if w.started_at and w.stopped_at and w.duration_minutes == 0:
        delta = w.stopped_at - w.started_at
        w.duration_minutes = int(delta.total_seconds() / 60)
    audit.log(db, user, "worklog_updated", "worklog", wid, ", ".join(changes))
    db.commit()
    return WorklogOut.model_validate(w)


@router.post("/{wid}/stop", response_model=WorklogOut)
def stop_worklog(eid: int, wid: int, db: Session = Depends(get_db), user: User = Depends(current_user)):
    """Stop worklog (set stopped_at dan hitung durasi otomatis)."""
    load_engagement(db, user, eid)
    w = db.get(Worklog, wid)
    if not w or w.engagement_id != eid:
        raise HTTPException(404, "Worklog tidak ditemukan")
    if w.stopped_at:
        raise HTTPException(409, "Worklog sudah dihentikan")
    now = datetime.now(UTC).replace(tzinfo=None)
    w.stopped_at = now
    if w.started_at:
        delta = now - w.started_at
        w.duration_minutes = int(delta.total_seconds() / 60)
    audit.log(db, user, "worklog_stopped", "worklog", wid, f"durasi:{w.duration_minutes}menit")
    db.commit()
    return WorklogOut.model_validate(w)


@router.delete("/{wid}", status_code=204)
def delete_worklog(eid: int, wid: int, db: Session = Depends(get_db), user: User = Depends(current_user)):
    load_engagement(db, user, eid)
    w = db.get(Worklog, wid)
    if not w or w.engagement_id != eid:
        raise HTTPException(404, "Worklog tidak ditemukan")
    if w.user_id != user.id and user.role not in ("lead", "admin"):
        raise HTTPException(403, "Hanya pemilik worklog atau lead/admin yang dapat menghapus")
    db.delete(w)
    audit.log(db, user, "worklog_deleted", "worklog", wid, "")
    db.commit()
    return None


@router.get("/worklogs-summary", response_model=dict)
def worklog_summary(
    eid: int,
    db: Session = Depends(get_db),
    user: User = Depends(current_user),
    entity_type: str | None = None,
    entity_id: int | None = None,
    user_id: int | None = None,
    billable_only: bool = False,
):
    """Ringkasan worklog: total durasi, billable, per user, per aktivitas."""
    load_engagement(db, user, eid)
    q = db.query(Worklog).filter(Worklog.engagement_id == eid)
    if entity_type:
        q = q.filter(Worklog.entity_type == entity_type)
    if entity_id is not None:
        q = q.filter(Worklog.entity_id == entity_id)
    if user_id is not None:
        q = q.filter(Worklog.user_id == user_id)
    if billable_only:
        q = q.filter(Worklog.is_billable.is_(True))
    rows = q.all()
    total_minutes = sum(r.duration_minutes for r in rows)
    billable_minutes = sum(r.duration_minutes for r in rows if r.is_billable)
    per_user = {}
    per_activity = {}
    for r in rows:
        per_user[r.user_id] = per_user.get(r.user_id, 0) + r.duration_minutes
        per_activity[r.activity] = per_activity.get(r.activity, 0) + r.duration_minutes
    return {
        "engagement_id": eid,
        "total_minutes": total_minutes,
        "billable_minutes": billable_minutes,
        "total_hours": round(total_minutes / 60, 2),
        "billable_hours": round(billable_minutes / 60, 2),
        "count": len(rows),
        "per_user": per_user,
        "per_activity": per_activity,
    }
