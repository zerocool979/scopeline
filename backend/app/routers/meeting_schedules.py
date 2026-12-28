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
    MeetingSchedule,
    User,
    utcnow,
)
from ..schemas import (
    MeetingScheduleIn,
    MeetingScheduleOut,
    MeetingScheduleUpdate,
)

router = APIRouter(prefix="/api/engagements/{eid}/meeting-schedules", tags=["meeting_schedules"])


@router.get("", response_model=list[MeetingScheduleOut])
def list_meeting_schedules(
    eid: int,
    db: Session = Depends(get_db),
    user: User = Depends(current_user),
    meeting_type: str | None = Query(None),
    is_active: bool | None = Query(None),
):
    load_engagement(db, user, eid)
    q = db.query(MeetingSchedule).filter(MeetingSchedule.engagement_id == eid)
    if meeting_type:
        q = q.filter(MeetingSchedule.meeting_type == meeting_type)
    if is_active is not None:
        q = q.filter(MeetingSchedule.is_active == is_active)
    return [MeetingScheduleOut.model_validate(s) for s in q.order_by(MeetingSchedule.meeting_type.asc()).all()]


@router.post("", response_model=MeetingScheduleOut, status_code=201)
def create_meeting_schedule(
    eid: int,
    data: MeetingScheduleIn,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles(*STAFF)),
):
    e = load_engagement(db, user, eid)
    s = MeetingSchedule(
        engagement_id=e.id,
        title=data.title,
        meeting_type=data.meeting_type,
        schedule_cron=data.schedule_cron,
        next_meeting_date=data.next_meeting_date,
        is_active=data.is_active,
        created_by_id=user.id,
    )
    db.add(s)
    db.flush()
    audit.log(db, user, "meeting_schedule_created", "meeting_schedule", s.id, data.title)
    db.commit()
    return MeetingScheduleOut.model_validate(s)


@router.patch("/{sid}", response_model=MeetingScheduleOut)
def update_meeting_schedule(
    eid: int,
    sid: int,
    data: MeetingScheduleUpdate,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles(*STAFF)),
):
    load_engagement(db, user, eid)
    s = db.get(MeetingSchedule, sid)
    if not s or s.engagement_id != eid:
        raise HTTPException(404, "Jadwal rapat tidak ditemukan")
    changes = data.model_dump(exclude_unset=True)
    for field, value in changes.items():
        if value is not None:
            setattr(s, field, value)
    audit.log(db, user, "meeting_schedule_updated", "meeting_schedule", sid, ", ".join(changes))
    db.commit()
    return MeetingScheduleOut.model_validate(s)


@router.delete("/{sid}", status_code=204)
def delete_meeting_schedule(eid: int, sid: int, db: Session = Depends(get_db), user: User = Depends(require_roles(*STAFF))):
    load_engagement(db, user, eid)
    s = db.get(MeetingSchedule, sid)
    if not s or s.engagement_id != eid:
        raise HTTPException(404, "Jadwal rapat tidak ditemukan")
    db.delete(s)
    audit.log(db, user, "meeting_schedule_deleted", "meeting_schedule", sid, "")
    db.commit()
    return None
