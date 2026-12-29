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
    ApprovalDelegation,
    Engagement,
    User,
    utcnow,
)
from ..schemas import (
    ApprovalDelegationIn,
    ApprovalDelegationOut,
    ApprovalDelegationUpdate,
)

router = APIRouter(prefix="/api/engagements/{eid}/approval-delegations", tags=["approval_delegations"])


@router.get("", response_model=list[ApprovalDelegationOut])
def list_approval_delegations(
    eid: int,
    db: Session = Depends(get_db),
    user: User = Depends(current_user),
    is_active: bool | None = Query(None),
    delegator_id: int | None = Query(None),
):
    load_engagement(db, user, eid)
    q = db.query(ApprovalDelegation).filter(ApprovalDelegation.engagement_id == eid)
    if is_active is not None:
        q = q.filter(ApprovalDelegation.is_active == is_active)
    if delegator_id is not None:
        q = q.filter(ApprovalDelegation.delegator_id == delegator_id)
    return [ApprovalDelegationOut.model_validate(d) for d in q.order_by(ApprovalDelegation.start_at.desc()).all()]


@router.post("", response_model=ApprovalDelegationOut, status_code=201)
def create_approval_delegation(
    eid: int,
    data: ApprovalDelegationIn,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles("lead", "reviewer")),
):
    e = load_engagement(db, user, eid)
    allowed_types = ("approval", "review", "all", "operational")
    if data.delegation_type not in allowed_types:
        raise HTTPException(422, "Tipe delegasi tidak valid")
    d = ApprovalDelegation(
        engagement_id=e.id,
        delegator_id=data.delegator_id,
        delegatee_id=data.delegatee_id,
        delegation_type=data.delegation_type,
        start_at=datetime.fromisoformat(data.start_at) if data.start_at else datetime.now(UTC).replace(tzinfo=None),
        end_at=datetime.fromisoformat(data.end_at) if data.end_at else None,
        is_active=True,
        reason=data.reason,
        created_by_id=user.id,
    )
    db.add(d)
    db.flush()
    audit.log(db, user, "approval_delegation_created", "approval_delegation", d.id, f"{data.delegator_id}->{data.delegatee_id}")
    db.commit()
    return ApprovalDelegationOut.model_validate(d)


@router.get("/{did}", response_model=ApprovalDelegationOut)
def get_approval_delegation(
    eid: int,
    did: int,
    db: Session = Depends(get_db),
    user: User = Depends(current_user),
):
    load_engagement(db, user, eid)
    d = db.get(ApprovalDelegation, did)
    if not d or d.engagement_id != eid:
        raise HTTPException(404, "Delegasi approval tidak ditemukan")
    return ApprovalDelegationOut.model_validate(d)


@router.patch("/{did}", response_model=ApprovalDelegationOut)
def update_approval_delegation(
    eid: int,
    did: int,
    data: ApprovalDelegationUpdate,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles("lead", "reviewer")),
):
    e = load_engagement(db, user, eid)
    d = db.get(ApprovalDelegation, did)
    if not d or d.engagement_id != eid:
        raise HTTPException(404, "Delegasi approval tidak ditemukan")
    changes = data.model_dump(exclude_unset=True)
    if changes.get("delegation_type") is not None and changes["delegation_type"] not in ("approval", "review", "all", "operational"):
        raise HTTPException(422, "Tipe delegasi tidak valid")
    for field, value in changes.items():
        if value is not None:
            if field in ("start_at", "end_at") and value:
                setattr(d, field, datetime.fromisoformat(value))
            else:
                setattr(d, field, value)
    audit.log(db, user, "approval_delegation_updated", "approval_delegation", did, ", ".join(changes))
    db.commit()
    return ApprovalDelegationOut.model_validate(d)


@router.delete("/{did}", status_code=204)
def delete_approval_delegation(
    eid: int,
    did: int,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles("lead", "reviewer")),
):
    load_engagement(db, user, eid)
    d = db.get(ApprovalDelegation, did)
    if not d or d.engagement_id != eid:
        raise HTTPException(404, "Delegasi approval tidak ditemukan")
    db.delete(d)
    audit.log(db, user, "approval_delegation_deleted", "approval_delegation", did, "")
    db.commit()
    return None
