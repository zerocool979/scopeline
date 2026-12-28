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
    Stakeholder,
    User,
    utcnow,
)
from ..schemas import (
    StakeholderIn,
    StakeholderOut,
    StakeholderUpdate,
)

router = APIRouter(prefix="/api/engagements/{eid}/stakeholders", tags=["stakeholders"])


@router.get("", response_model=list[StakeholderOut])
def list_stakeholders(
    eid: int,
    db: Session = Depends(get_db),
    user: User = Depends(current_user),
    role: str | None = Query(None),
    raci: str | None = Query(None),
):
    load_engagement(db, user, eid)
    q = db.query(Stakeholder).filter(Stakeholder.engagement_id == eid)
    if role:
        q = q.filter(Stakeholder.role == role)
    if raci:
        q = q.filter(Stakeholder.raci == raci)
    return [StakeholderOut.model_validate(s) for s in q.order_by(Stakeholder.id.asc()).all()]


@router.post("", response_model=StakeholderOut, status_code=201)
def create_stakeholder(
    eid: int,
    data: StakeholderIn,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles(*STAFF)),
):
    e = load_engagement(db, user, eid)
    s = Stakeholder(
        engagement_id=e.id,
        user_id=data.user_id,
        name=data.name,
        role=data.role,
        raci=data.raci,
        email=data.email,
        phone=data.phone,
    )
    db.add(s)
    db.flush()
    audit.log(db, user, "stakeholder_created", "stakeholder", s.id, data.name)
    db.commit()
    return StakeholderOut.model_validate(s)


@router.patch("/{sid}", response_model=StakeholderOut)
def update_stakeholder(
    eid: int,
    sid: int,
    data: StakeholderUpdate,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles(*STAFF)),
):
    load_engagement(db, user, eid)
    s = db.get(Stakeholder, sid)
    if not s or s.engagement_id != eid:
        raise HTTPException(404, "Stakeholder tidak ditemukan")
    changes = data.model_dump(exclude_unset=True)
    for field, value in changes.items():
        if value is not None:
            setattr(s, field, value)
    audit.log(db, user, "stakeholder_updated", "stakeholder", sid, ", ".join(changes))
    db.commit()
    return StakeholderOut.model_validate(s)


@router.delete("/{sid}", status_code=204)
def delete_stakeholder(eid: int, sid: int, db: Session = Depends(get_db), user: User = Depends(require_roles(*STAFF))):
    load_engagement(db, user, eid)
    s = db.get(Stakeholder, sid)
    if not s or s.engagement_id != eid:
        raise HTTPException(404, "Stakeholder tidak ditemukan")
    db.delete(s)
    audit.log(db, user, "stakeholder_deleted", "stakeholder", sid, "")
    db.commit()
    return None
