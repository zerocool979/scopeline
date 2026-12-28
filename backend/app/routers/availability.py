"""Ketersediaan penguji dan kalender beban engagement."""
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from .. import audit
from ..assignment_service import workload_calendar
from ..database import get_db
from ..deps import current_user, load_engagement, require_roles
from ..models import TesterUnavailability, User
from ..schemas import AvailabilityIn, AvailabilityOut

router = APIRouter(prefix="/api", tags=["availability"])


@router.get("/availability", response_model=list[AvailabilityOut])
def list_availability(
    db: Session = Depends(get_db),
    user: User = Depends(current_user),
    user_id: int | None = Query(None),
):
    if user_id is not None and user_id != user.id:
        if user.role != "lead":
            raise HTTPException(403, "Hanya Project Manager yang dapat melihat ketersediaan pengguna lain")
        target = user_id
    else:
        target = user.id
    return (
        db.query(TesterUnavailability)
        .filter(TesterUnavailability.user_id == target)
        .order_by(TesterUnavailability.start_date.asc())
        .all()
    )


@router.post("/availability", response_model=AvailabilityOut, status_code=201)
def create_availability(
    data: AvailabilityIn,
    db: Session = Depends(get_db),
    user: User = Depends(current_user),
):
    item = TesterUnavailability(
        user_id=user.id,
        start_date=data.start_date,
        end_date=data.end_date,
        period_type=data.period_type,
        reason=data.reason,
        created_by_id=user.id,
    )
    db.add(item)
    db.flush()
    audit.log(db, user, "availability_created", "tester_unavailability", item.id,
              f"{item.period_type}:{item.start_date}:{item.end_date}")
    db.commit()
    return AvailabilityOut.model_validate(item)


@router.delete("/availability/{aid}", status_code=204)
def delete_availability(
    aid: int,
    db: Session = Depends(get_db),
    user: User = Depends(current_user),
):
    item = db.get(TesterUnavailability, aid)
    if not item:
        raise HTTPException(404, "Periode tidak tersedia tidak ditemukan")
    if item.user_id != user.id and user.role != "lead":
        raise HTTPException(403, "Anda tidak dapat menghapus ketersediaan pengguna lain")
    db.delete(item)
    audit.log(db, user, "availability_deleted", "tester_unavailability", aid, "")
    db.commit()
    return None


@router.get("/engagements/{eid}/workload-calendar", response_model=dict)
def get_workload_calendar(
    eid: int,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles("lead", "reviewer")),
):
    engagement = load_engagement(db, user, eid)
    return workload_calendar(db, engagement)
