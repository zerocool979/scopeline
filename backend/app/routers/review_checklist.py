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
    ReviewChecklist,
    User,
    utcnow,
)
from ..schemas import (
    ReviewChecklistIn,
    ReviewChecklistOut,
    ReviewChecklistUpdate,
)

router = APIRouter(prefix="/api/engagements/{eid}/review-checklists", tags=["review_checklist"])


@router.get("", response_model=list[ReviewChecklistOut])
def list_review_checklists(
    eid: int,
    db: Session = Depends(get_db),
    user: User = Depends(current_user),
    entity_type: str | None = Query(None),
    entity_id: int | None = Query(None),
    checklist_type: str | None = Query(None),
):
    load_engagement(db, user, eid)
    q = db.query(ReviewChecklist).filter(ReviewChecklist.engagement_id == eid)
    if entity_type:
        q = q.filter(ReviewChecklist.entity_type == entity_type)
    if entity_id is not None:
        q = q.filter(ReviewChecklist.entity_id == entity_id)
    if checklist_type:
        q = q.filter(ReviewChecklist.checklist_type == checklist_type)
    return [ReviewChecklistOut.model_validate(c) for c in q.order_by(ReviewChecklist.created_at.desc()).all()]


@router.post("", response_model=ReviewChecklistOut, status_code=201)
def create_review_checklist(
    eid: int,
    data: ReviewChecklistIn,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles(*STAFF)),
):
    e = load_engagement(db, user, eid)
    c = ReviewChecklist(
        engagement_id=e.id,
        entity_type=data.entity_type,
        entity_id=data.entity_id,
        checklist_type=data.checklist_type,
        item_name=data.item_name,
        is_required=data.is_required,
        is_passed=data.is_passed,
        notes=data.notes,
        checked_by_id=user.id,
        checked_at=utcnow() if data.is_passed else None,
    )
    db.add(c)
    db.flush()
    audit.log(db, user, "review_checklist_created", "review_checklist", c.id, f"{data.entity_type}:{data.entity_id}:{data.item_name}")
    db.commit()
    return ReviewChecklistOut.model_validate(c)


@router.patch("/{rc_id}", response_model=ReviewChecklistOut)
def update_review_checklist(
    eid: int,
    rc_id: int,
    data: ReviewChecklistUpdate,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles(*STAFF)),
):
    load_engagement(db, user, eid)
    c = db.get(ReviewChecklist, rc_id)
    if not c or c.engagement_id != eid:
        raise HTTPException(404, "Review checklist tidak ditemukan")
    changes = data.model_dump(exclude_unset=True)
    for field, value in changes.items():
        if value is not None:
            setattr(c, field, value)
    if changes.get("is_passed") is True:
        c.checked_by_id = user.id
        c.checked_at = utcnow()
    audit.log(db, user, "review_checklist_updated", "review_checklist", rc_id, ", ".join(changes))
    db.commit()
    return ReviewChecklistOut.model_validate(c)


@router.delete("/{rc_id}", status_code=204)
def delete_review_checklist(
    eid: int,
    rc_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles(*STAFF)),
):
    load_engagement(db, user, eid)
    c = db.get(ReviewChecklist, rc_id)
    if not c or c.engagement_id != eid:
        raise HTTPException(404, "Review checklist tidak ditemukan")
    db.delete(c)
    audit.log(db, user, "review_checklist_deleted", "review_checklist", rc_id, "")
    db.commit()
    return None
