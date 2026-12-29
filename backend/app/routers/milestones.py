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
    Milestone,
    User,
    utcnow,
)
from ..schemas import (
    MilestoneGateApprove,
    MilestoneIn,
    MilestoneOut,
    MilestoneUpdate,
)

router = APIRouter(prefix="/api/engagements/{eid}/milestones", tags=["milestones"])


@router.get("", response_model=list[MilestoneOut])
def list_milestones(
    eid: int,
    db: Session = Depends(get_db),
    user: User = Depends(current_user),
    phase: str | None = Query(None),
    status: str | None = Query(None),
):
    load_engagement(db, user, eid)
    q = db.query(Milestone).filter(Milestone.engagement_id == eid)
    if phase:
        q = q.filter(Milestone.phase == phase)
    if status:
        q = q.filter(Milestone.status == status)
    return [MilestoneOut.model_validate(m) for m in q.order_by(Milestone.start_date.asc()).all()]


@router.post("", response_model=MilestoneOut, status_code=201)
def create_milestone(
    eid: int,
    data: MilestoneIn,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles(*STAFF)),
):
    e = load_engagement(db, user, eid)
    m = Milestone(
        engagement_id=e.id,
        name=data.name,
        phase=data.phase,
        start_date=data.start_date,
        end_date=data.end_date,
        status=data.status,
        depends_on_id=data.depends_on_id,
        owner_id=data.owner_id,
        gate_required=data.gate_required,
        description=data.description,
    )
    db.add(m)
    db.flush()
    audit.log(db, user, "milestone_created", "milestone", m.id, data.name)
    db.commit()
    return MilestoneOut.model_validate(m)


@router.patch("/{mid}", response_model=MilestoneOut)
def update_milestone(
    eid: int,
    mid: int,
    data: MilestoneUpdate,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles(*STAFF)),
):
    load_engagement(db, user, eid)
    m = db.get(Milestone, mid)
    if not m or m.engagement_id != eid:
        raise HTTPException(404, "Milestone tidak ditemukan")
    changes = data.model_dump(exclude_unset=True)
    if changes.get("status") == "completed" and m.gate_required and not m.gate_approved:
        raise HTTPException(409, "Gate milestone belum disetujui")
    for field, value in changes.items():
        if value is not None:
            setattr(m, field, value)
    audit.log(db, user, "milestone_updated", "milestone", mid, ", ".join(changes))
    db.commit()
    return MilestoneOut.model_validate(m)


@router.post("/{mid}/gate", response_model=MilestoneOut)
def approve_milestone_gate(
    eid: int,
    mid: int,
    data: MilestoneGateApprove,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles("lead", "reviewer")),
):
    """Approve atau block milestone gate."""
    load_engagement(db, user, eid)
    m = db.get(Milestone, mid)
    if not m or m.engagement_id != eid:
        raise HTTPException(404, "Milestone tidak ditemukan")
    if not m.gate_required:
        raise HTTPException(409, "Milestone ini tidak memerlukan gate approval")
    m.gate_approved = data.approved
    m.gate_approved_by_id = user.id
    m.gate_approved_at = utcnow()
    audit.log(db, user, "milestone_gate", "milestone", mid, f"approved:{data.approved} reason:{data.block_reason}")
    db.commit()
    return MilestoneOut.model_validate(m)


@router.delete("/{mid}", status_code=204)
def delete_milestone(eid: int, mid: int, db: Session = Depends(get_db), user: User = Depends(require_roles(*STAFF))):
    load_engagement(db, user, eid)
    m = db.get(Milestone, mid)
    if not m or m.engagement_id != eid:
        raise HTTPException(404, "Milestone tidak ditemukan")
    db.delete(m)
    audit.log(db, user, "milestone_deleted", "milestone", mid, "")
    db.commit()
    return None
