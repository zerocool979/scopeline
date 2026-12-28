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
    ReviewQueue,
    ReviewSuggestion,
    ReviewChecklist,
    User,
    utcnow,
)
from ..schemas import (
    ReviewQueueIn,
    ReviewQueueOut,
    ReviewQueueUpdate,
)

router = APIRouter(prefix="/api/engagements/{eid}/review-queues", tags=["review_queue"])


@router.get("", response_model=list[ReviewQueueOut])
def list_review_queues(
    eid: int,
    db: Session = Depends(get_db),
    user: User = Depends(current_user),
    status: str | None = Query(None),
    reviewer_id: int | None = Query(None),
):
    load_engagement(db, user, eid)
    q = db.query(ReviewQueue).filter(ReviewQueue.engagement_id == eid)
    if status:
        q = q.filter(ReviewQueue.status == status)
    if reviewer_id is not None:
        q = q.filter(ReviewQueue.reviewer_id == reviewer_id)
    return [ReviewQueueOut.model_validate(r) for r in q.order_by(ReviewQueue.created_at.desc()).all()]


@router.post("", response_model=ReviewQueueOut, status_code=201)
def create_review_queue(
    eid: int,
    data: ReviewQueueIn,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles(*STAFF)),
):
    e = load_engagement(db, user, eid)
    r = ReviewQueue(
        engagement_id=e.id,
        entity_type=data.entity_type,
        entity_id=data.entity_id,
        reviewer_id=data.reviewer_id,
        status=data.status,
        priority=data.priority,
        age_days=data.age_days,
        review_round=data.review_round,
    )
    db.add(r)
    db.flush()
    audit.log(db, user, "review_queue_created", "review_queue", r.id, f"{data.entity_type}:{data.entity_id}")
    db.commit()
    return ReviewQueueOut.model_validate(r)


@router.patch("/{rq_id}", response_model=ReviewQueueOut)
def update_review_queue(
    eid: int,
    rq_id: int,
    data: ReviewQueueUpdate,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles(*STAFF)),
):
    load_engagement(db, user, eid)
    r = db.get(ReviewQueue, rq_id)
    if not r or r.engagement_id != eid:
        raise HTTPException(404, "Review queue tidak ditemukan")
    changes = data.model_dump(exclude_unset=True)
    for field, value in changes.items():
        if value is not None:
            setattr(r, field, value)
    audit.log(db, user, "review_queue_updated", "review_queue", rq_id, ", ".join(changes))
    db.commit()
    return ReviewQueueOut.model_validate(r)


@router.delete("/{rq_id}", status_code=204)
def delete_review_queue(
    eid: int,
    rq_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles(*STAFF)),
):
    load_engagement(db, user, eid)
    r = db.get(ReviewQueue, rq_id)
    if not r or r.engagement_id != eid:
        raise HTTPException(404, "Review queue tidak ditemukan")
    db.delete(r)
    audit.log(db, user, "review_queue_deleted", "review_queue", rq_id, "")
    db.commit()
    return None


@router.get("/dashboard", response_model=dict)
def four_eyes_dashboard(
    eid: int,
    db: Session = Depends(get_db),
    user: User = Depends(current_user),
):
    """Four-Eyes Dashboard: ringkasan antrean review per reviewer dan status."""
    load_engagement(db, user, eid)
    queues = db.query(ReviewQueue).filter(ReviewQueue.engagement_id == eid).all()
    by_reviewer: dict[int, dict] = {}
    by_status: dict[str, int] = {}
    for r in queues:
        rid = r.reviewer_id or 0
        by_reviewer.setdefault(rid, {"reviewer_id": rid, "total": 0, "pending": 0, "approved": 0, "changes_requested": 0, "blocked": 0})
        by_reviewer[rid]["total"] += 1
        by_reviewer[rid][r.status] = by_reviewer[rid].get(r.status, 0) + 1
        by_status[r.status] = by_status.get(r.status, 0) + 1
    return {
        "engagement_id": eid,
        "total_queues": len(queues),
        "by_reviewer": list(by_reviewer.values()),
        "by_status": by_status,
    }
