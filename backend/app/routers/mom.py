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
    MoM,
    User,
    utcnow,
)
from ..schemas import (
    MoMIn,
    MoMOut,
    MoMUpdate,
)

router = APIRouter(prefix="/api/engagements/{eid}/moms", tags=["moms"])


@router.get("", response_model=list[MoMOut])
def list_moms(
    eid: int,
    db: Session = Depends(get_db),
    user: User = Depends(current_user),
    status: str | None = Query(None),
):
    load_engagement(db, user, eid)
    q = db.query(MoM).filter(MoM.engagement_id == eid)
    if status:
        q = q.filter(MoM.status == status)
    return [MoMOut.model_validate(m) for m in q.order_by(MoM.created_at.desc()).all()]


@router.post("", response_model=MoMOut, status_code=201)
def create_mom(
    eid: int,
    data: MoMIn,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles("lead", "reviewer", "tester")),
):
    e = load_engagement(db, user, eid)
    mom = MoM(
        engagement_id=e.id,
        title=data.title,
        date=data.date,
        attendees=data.attendees,
        agenda=data.agenda,
        decisions=data.decisions,
        action_items=data.action_items,
        attachments=data.attachments,
        created_by_id=user.id,
    )
    db.add(mom)
    db.flush()
    audit.log(db, user, "mom_created", "mom", mom.id, data.title)
    db.commit()
    return MoMOut.model_validate(mom)


@router.get("/{mid}", response_model=MoMOut)
def get_mom(eid: int, mid: int, db: Session = Depends(get_db), user: User = Depends(current_user)):
    load_engagement(db, user, eid)
    mom = db.get(MoM, mid)
    if not mom or mom.engagement_id != eid:
        raise HTTPException(404, "MoM tidak ditemukan")
    return MoMOut.model_validate(mom)


@router.patch("/{mid}", response_model=MoMOut)
def update_mom(
    eid: int,
    mid: int,
    data: MoMUpdate,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles("lead", "reviewer", "tester")),
):
    load_engagement(db, user, eid)
    mom = db.get(MoM, mid)
    if not mom or mom.engagement_id != eid:
        raise HTTPException(404, "MoM tidak ditemukan")
    changes = data.model_dump(exclude_unset=True)
    for field, value in changes.items():
        if value is not None:
            setattr(mom, field, value)
    mom.version += 1
    audit.log(db, user, "mom_updated", "mom", mom.id, mom.title)
    db.commit()
    return MoMOut.model_validate(mom)


@router.post("/{mid}/publish", response_model=MoMOut)
def publish_mom(eid: int, mid: int, db: Session = Depends(get_db), user: User = Depends(require_roles("lead", "reviewer"))):
    load_engagement(db, user, eid)
    mom = db.get(MoM, mid)
    if not mom or mom.engagement_id != eid:
        raise HTTPException(404, "MoM tidak ditemukan")
    mom.status = "published"
    mom.published_at = datetime.now(UTC).replace(tzinfo=None)
    audit.log(db, user, "mom_published", "mom", mom.id, mom.title)
    db.commit()
    return MoMOut.model_validate(mom)
