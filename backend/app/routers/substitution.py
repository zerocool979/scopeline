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
    Substitution,
    User,
    utcnow,
)
from ..schemas import (
    SubstitutionIn,
    SubstitutionOut,
    SubstitutionUpdate,
)

router = APIRouter(prefix="/api/engagements/{eid}/substitutions", tags=["substitutions"])


@router.get("", response_model=list[SubstitutionOut])
def list_substitutions(
    eid: int,
    db: Session = Depends(get_db),
    user: User = Depends(current_user),
    is_active: bool | None = Query(None),
    original_owner_id: int | None = Query(None),
):
    load_engagement(db, user, eid)
    q = db.query(Substitution).filter(Substitution.engagement_id == eid)
    if is_active is not None:
        q = q.filter(Substitution.is_active == is_active)
    if original_owner_id is not None:
        q = q.filter(Substitution.original_owner_id == original_owner_id)
    return [SubstitutionOut.model_validate(s) for s in q.order_by(Substitution.start_at.desc()).all()]


@router.post("", response_model=SubstitutionOut, status_code=201)
def create_substitution(
    eid: int,
    data: SubstitutionIn,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles("lead", "reviewer")),
):
    e = load_engagement(db, user, eid)
    s = Substitution(
        engagement_id=e.id,
        original_owner_id=data.original_owner_id,
        substitute_owner_id=data.substitute_owner_id,
        assignable_type=data.assignable_type,
        assignable_id=data.assignable_id,
        reason=data.reason,
        start_at=datetime.fromisoformat(data.start_at) if data.start_at else datetime.now(UTC).replace(tzinfo=None),
        end_at=datetime.fromisoformat(data.end_at) if data.end_at else None,
        is_active=True,
        created_by_id=user.id,
    )
    db.add(s)
    db.flush()
    audit.log(db, user, "substitution_created", "substitution", s.id, f"{data.original_owner_id}->{data.substitute_owner_id}")
    db.commit()
    return SubstitutionOut.model_validate(s)


@router.get("/{sid}", response_model=SubstitutionOut)
def get_substitution(
    eid: int,
    sid: int,
    db: Session = Depends(get_db),
    user: User = Depends(current_user),
):
    load_engagement(db, user, eid)
    s = db.get(Substitution, sid)
    if not s or s.engagement_id != eid:
        raise HTTPException(404, "Substitution tidak ditemukan")
    return SubstitutionOut.model_validate(s)


@router.patch("/{sid}", response_model=SubstitutionOut)
def update_substitution(
    eid: int,
    sid: int,
    data: SubstitutionUpdate,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles("lead", "reviewer")),
):
    e = load_engagement(db, user, eid)
    s = db.get(Substitution, sid)
    if not s or s.engagement_id != eid:
        raise HTTPException(404, "Substitution tidak ditemukan")
    changes = data.model_dump(exclude_unset=True)
    for field, value in changes.items():
        if value is not None:
            if field in ("start_at", "end_at") and value:
                setattr(s, field, datetime.fromisoformat(value))
            else:
                setattr(s, field, value)
    audit.log(db, user, "substitution_updated", "substitution", sid, ", ".join(changes))
    db.commit()
    return SubstitutionOut.model_validate(s)
@router.delete("/{sid}", status_code=204)
def delete_substitution(
    eid: int,
    sid: int,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles("lead", "reviewer")),
):
    load_engagement(db, user, eid)
    s = db.get(Substitution, sid)
    if not s or s.engagement_id != eid:
        raise HTTPException(404, "Substitution tidak ditemukan")
    db.delete(s)
    audit.log(db, user, "substitution_deleted", "substitution", sid, "")
    db.commit()
    return None
