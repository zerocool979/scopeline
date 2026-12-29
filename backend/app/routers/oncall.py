from datetime import UTC, datetime

from fastapi import APIRouter, Depends, HTTPException, Query, Response
from sqlalchemy.orm import Session

from .. import audit
from ..database import get_db
from ..deps import current_user, load_engagement, require_roles
from ..models import OnCallShift, User, utcnow
from ..schemas import OnCallShiftIn, OnCallShiftOut, OnCallShiftUpdate

router = APIRouter(prefix="/api/engagements/{eid}/oncall", tags=["oncall"])


def _parse_dt(value: str | None) -> datetime | None:
    if not value:
        return None
    try:
        parsed = datetime.fromisoformat(value)
    except ValueError:
        raise HTTPException(422, "Format waktu tidak valid")
    if parsed.tzinfo is not None:
        parsed = parsed.astimezone(UTC).replace(tzinfo=None)
    return parsed


def _shift_out(s: OnCallShift) -> OnCallShiftOut:
    out = OnCallShiftOut.model_validate(s)
    out.user_name = s.user.username if s.user else None
    return out


@router.get("", response_model=list[OnCallShiftOut])
def list_oncall(
    eid: int,
    db: Session = Depends(get_db),
    user: User = Depends(current_user),
    user_id: int | None = Query(None),
):
    load_engagement(db, user, eid)
    q = db.query(OnCallShift).filter(OnCallShift.engagement_id == eid)
    if user_id is not None:
        q = q.filter(OnCallShift.user_id == user_id)
    return [_shift_out(s) for s in q.order_by(OnCallShift.start_at.desc()).all()]


@router.get("/current", response_model=list[OnCallShiftOut])
def current_oncall(eid: int, db: Session = Depends(get_db), user: User = Depends(current_user)):
    load_engagement(db, user, eid)
    now = utcnow()
    rows = db.query(OnCallShift).filter(
        OnCallShift.engagement_id == eid,
        OnCallShift.start_at <= now,
    ).all()
    rows = [s for s in rows if s.end_at is None or s.end_at >= now]
    rows.sort(key=lambda s: s.start_at, reverse=True)
    return [_shift_out(s) for s in rows]


@router.post("", response_model=OnCallShiftOut, status_code=201)
def create_oncall(
    eid: int,
    data: OnCallShiftIn,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles("lead", "reviewer")),
):
    load_engagement(db, user, eid)
    target = db.query(User).filter(User.id == data.user_id, User.is_active.is_(True)).first()
    if not target:
        raise HTTPException(422, "Penerima piket tidak valid")
    start_at = _parse_dt(data.start_at)
    if not start_at:
        raise HTTPException(422, "Waktu mulai wajib diisi")
    end_at = _parse_dt(data.end_at)
    if end_at and end_at <= start_at:
        raise HTTPException(422, "Waktu selesai harus setelah waktu mulai")
    s = OnCallShift(
        engagement_id=eid,
        user_id=data.user_id,
        role_label=data.role_label,
        start_at=start_at,
        end_at=end_at,
        note=data.note,
        created_by_id=user.id,
    )
    db.add(s)
    db.flush()
    audit.log(db, user, "oncall_created", "oncall_shift", s.id, f"{data.user_id}")
    db.commit()
    return _shift_out(s)


@router.patch("/{sid}", response_model=OnCallShiftOut)
def update_oncall(
    eid: int,
    sid: int,
    data: OnCallShiftUpdate,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles("lead", "reviewer")),
):
    load_engagement(db, user, eid)
    s = db.get(OnCallShift, sid)
    if not s or s.engagement_id != eid:
        raise HTTPException(404, "Jadwal piket tidak ditemukan")
    changes = data.model_dump(exclude_unset=True)
    if "user_id" in changes and changes["user_id"] is not None:
        target = db.query(User).filter(User.id == changes["user_id"], User.is_active.is_(True)).first()
        if not target:
            raise HTTPException(422, "Penerima piket tidak valid")
        s.user_id = changes["user_id"]
    if "start_at" in changes and changes["start_at"] is not None:
        s.start_at = _parse_dt(changes["start_at"])
    if "end_at" in changes:
        s.end_at = _parse_dt(changes["end_at"])
    if "role_label" in changes and changes["role_label"] is not None:
        s.role_label = changes["role_label"]
    if "note" in changes and changes["note"] is not None:
        s.note = changes["note"]
    if s.end_at and s.end_at <= s.start_at:
        raise HTTPException(422, "Waktu selesai harus setelah waktu mulai")
    audit.log(db, user, "oncall_updated", "oncall_shift", sid, ", ".join(changes))
    db.commit()
    return _shift_out(s)


@router.delete("/{sid}", status_code=204)
def delete_oncall(
    eid: int,
    sid: int,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles("lead", "reviewer")),
):
    load_engagement(db, user, eid)
    s = db.get(OnCallShift, sid)
    if not s or s.engagement_id != eid:
        raise HTTPException(404, "Jadwal piket tidak ditemukan")
    audit.log(db, user, "oncall_deleted", "oncall_shift", sid, "")
    db.delete(s)
    db.commit()
    return Response(status_code=204)
