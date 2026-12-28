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
    ReviewSuggestion,
    User,
    utcnow,
)
from ..schemas import (
    ReviewSuggestionAction,
    ReviewSuggestionIn,
    ReviewSuggestionOut,
    ReviewSuggestionUpdate,
)

router = APIRouter(prefix="/api/engagements/{eid}/review-suggestions", tags=["review_suggestions"])


@router.get("", response_model=list[ReviewSuggestionOut])
def list_review_suggestions(
    eid: int,
    db: Session = Depends(get_db),
    user: User = Depends(current_user),
    entity_type: str | None = Query(None),
    entity_id: int | None = Query(None),
    status: str | None = Query(None),
):
    load_engagement(db, user, eid)
    q = db.query(ReviewSuggestion).filter(ReviewSuggestion.engagement_id == eid)
    if entity_type:
        q = q.filter(ReviewSuggestion.entity_type == entity_type)
    if entity_id is not None:
        q = q.filter(ReviewSuggestion.entity_id == entity_id)
    if status:
        q = q.filter(ReviewSuggestion.status == status)
    return [ReviewSuggestionOut.model_validate(s) for s in q.order_by(ReviewSuggestion.created_at.desc()).all()]


@router.post("", response_model=ReviewSuggestionOut, status_code=201)
def create_review_suggestion(
    eid: int,
    data: ReviewSuggestionIn,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles(*STAFF)),
):
    e = load_engagement(db, user, eid)
    s = ReviewSuggestion(
        engagement_id=e.id,
        entity_type=data.entity_type,
        entity_id=data.entity_id,
        field_name=data.field_name,
        original_text=data.original_text,
        suggested_text=data.suggested_text,
        diff_hunks=data.diff_hunks,
        suggested_by_id=user.id,
    )
    db.add(s)
    db.flush()
    audit.log(db, user, "review_suggestion_created", "review_suggestion", s.id, f"{data.entity_type}:{data.entity_id}:{data.field_name}")
    db.commit()
    return ReviewSuggestionOut.model_validate(s)


@router.patch("/{rs_id}", response_model=ReviewSuggestionOut)
def update_review_suggestion(
    eid: int,
    rs_id: int,
    data: ReviewSuggestionUpdate,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles(*STAFF)),
):
    load_engagement(db, user, eid)
    s = db.get(ReviewSuggestion, rs_id)
    if not s or s.engagement_id != eid:
        raise HTTPException(404, "Review suggestion tidak ditemukan")
    changes = data.model_dump(exclude_unset=True)
    for field, value in changes.items():
        if value is not None:
            setattr(s, field, value)
    audit.log(db, user, "review_suggestion_updated", "review_suggestion", rs_id, ", ".join(changes))
    db.commit()
    return ReviewSuggestionOut.model_validate(s)


@router.post("/{rs_id}/action", response_model=ReviewSuggestionOut)
def review_suggestion_action(
    eid: int,
    rs_id: int,
    data: ReviewSuggestionAction,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles("lead", "reviewer")),
):
    """Terima atau tolak saran perubahan (author accept/reject per hunk)."""
    load_engagement(db, user, eid)
    s = db.get(ReviewSuggestion, rs_id)
    if not s or s.engagement_id != eid:
        raise HTTPException(404, "Review suggestion tidak ditemukan")
    if s.status != "pending":
        raise HTTPException(409, "Saran sudah diproses")
    action = data.action.lower()
    if action not in ("accept", "reject"):
        raise HTTPException(400, "Aksi harus 'accept' atau 'reject'")
    s.status = "accepted" if action == "accept" else "rejected"
    s.reviewed_by_id = user.id
    s.reviewed_at = datetime.now(UTC).replace(tzinfo=None)
    s.review_note = data.review_note
    audit.log(db, user, f"review_suggestion_{action}", "review_suggestion", rs_id, data.review_note)
    db.commit()
    return ReviewSuggestionOut.model_validate(s)


@router.delete("/{rs_id}", status_code=204)
def delete_review_suggestion(
    eid: int,
    rs_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles(*STAFF)),
):
    load_engagement(db, user, eid)
    s = db.get(ReviewSuggestion, rs_id)
    if not s or s.engagement_id != eid:
        raise HTTPException(404, "Review suggestion tidak ditemukan")
    db.delete(s)
    audit.log(db, user, "review_suggestion_deleted", "review_suggestion", rs_id, "")
    db.commit()
    return None
