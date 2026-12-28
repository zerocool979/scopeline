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
    FindingDuplicate,
    User,
    utcnow,
)
from ..schemas import (
    FindingDuplicateIn,
    FindingDuplicateOut,
    FindingDuplicateUpdate,
)

router = APIRouter(prefix="/api/engagements/{eid}/finding-duplicates", tags=["finding_duplicates"])


@router.get("", response_model=list[FindingDuplicateOut])
def list_finding_duplicates(
    eid: int,
    db: Session = Depends(get_db),
    user: User = Depends(current_user),
    finding_id: int | None = Query(None),
    action: str | None = Query(None),
):
    load_engagement(db, user, eid)
    q = db.query(FindingDuplicate).join(Finding).filter(Finding.engagement_id == eid)
    if finding_id is not None:
        q = q.filter(FindingDuplicate.finding_id == finding_id)
    if action:
        q = q.filter(FindingDuplicate.action == action)
    return [FindingDuplicateOut.model_validate(d) for d in q.order_by(FindingDuplicate.created_at.desc()).all()]


@router.post("", response_model=FindingDuplicateOut, status_code=201)
def create_finding_duplicate(
    eid: int,
    data: FindingDuplicateIn,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles("lead", "reviewer")),
):
    load_engagement(db, user, eid)
    f = db.get(Finding, data.finding_id)
    if not f or f.engagement_id != eid:
        raise HTTPException(404, "Finding tidak ditemukan")
    d = FindingDuplicate(
        finding_id=data.finding_id,
        duplicate_of_id=data.duplicate_of_id,
        action=data.action,
        reason=data.reason,
        merged_by_id=user.id,
    )
    db.add(d)
    db.flush()
    audit.log(db, user, "finding_duplicate_created", "finding_duplicate", d.id, f"finding:{data.finding_id}")
    db.commit()
    return FindingDuplicateOut.model_validate(d)


@router.patch("/{did}", response_model=FindingDuplicateOut)
def update_finding_duplicate(
    eid: int,
    did: int,
    data: FindingDuplicateUpdate,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles("lead", "reviewer")),
):
    load_engagement(db, user, eid)
    d = db.get(FindingDuplicate, did)
    if not d:
        raise HTTPException(404, "Finding duplicate tidak ditemukan")
    f = db.get(Finding, d.finding_id)
    if not f or f.engagement_id != eid:
        raise HTTPException(404, "Finding tidak ditemukan")
    changes = data.model_dump(exclude_unset=True)
    for field, value in changes.items():
        if value is not None:
            setattr(d, field, value)
    audit.log(db, user, "finding_duplicate_updated", "finding_duplicate", did, ", ".join(changes))
    db.commit()
    return FindingDuplicateOut.model_validate(d)


@router.delete("/{did}", status_code=204)
def delete_finding_duplicate(
    eid: int,
    did: int,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles("lead", "reviewer")),
):
    load_engagement(db, user, eid)
    d = db.get(FindingDuplicate, did)
    if not d:
        raise HTTPException(404, "Finding duplicate tidak ditemukan")
    f = db.get(Finding, d.finding_id)
    if not f or f.engagement_id != eid:
        raise HTTPException(404, "Finding tidak ditemukan")
    db.delete(d)
    audit.log(db, user, "finding_duplicate_deleted", "finding_duplicate", did, "")
    db.commit()
    return None
