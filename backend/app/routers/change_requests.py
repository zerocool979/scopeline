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
    Asset,
    ChangeRequest,
    Engagement,
    RoERule,
    Stakeholder,
    User,
    utcnow,
)
from ..notifications import engagement_recipients, notify_many
from .scope_assets import reset_roe_approval
from ..schemas import (
    AssetIn,
    AssetOut,
    AssetUpdate,
    ChangeRequestAction,
    ChangeRequestIn,
    ChangeRequestOut,
    ChangeRequestUpdate,
    RoERuleIn,
    RoERuleOut,
    RoERuleUpdate,
    StakeholderIn,
    StakeholderOut,
    StakeholderUpdate,
)

router = APIRouter(prefix="/api/engagements/{eid}", tags=["change_requests"])


# ---------- Change Requests ----------
@router.get("/change-requests", response_model=list[ChangeRequestOut])
def list_change_requests(
    eid: int,
    db: Session = Depends(get_db),
    user: User = Depends(current_user),
    status: str | None = Query(None),
):
    load_engagement(db, user, eid)
    q = db.query(ChangeRequest).filter(ChangeRequest.engagement_id == eid)
    if status:
        q = q.filter(ChangeRequest.status == status)
    return [ChangeRequestOut.model_validate(c) for c in q.order_by(ChangeRequest.id.desc()).all()]


@router.post("/change-requests", response_model=ChangeRequestOut, status_code=201)
def create_change_request(
    eid: int,
    data: ChangeRequestIn,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles(*STAFF)),
):
    e = load_engagement(db, user, eid)
    c = ChangeRequest(
        engagement_id=e.id,
        title=data.title,
        description=data.description,
        scope_before=data.scope_before,
        scope_after=data.scope_after,
        roe_before=data.roe_before,
        roe_after=data.roe_after,
        reason=data.reason,
        requested_by_id=user.id,
    )
    db.add(c)
    db.flush()
    audit.log(db, user, "change_request_created", "change_request", c.id, data.title)
    db.commit()
    return ChangeRequestOut.model_validate(c)


@router.patch("/change-requests/{cid}", response_model=ChangeRequestOut)
def update_change_request(
    eid: int,
    cid: int,
    data: ChangeRequestUpdate,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles(*STAFF)),
):
    load_engagement(db, user, eid)
    c = db.get(ChangeRequest, cid)
    if not c or c.engagement_id != eid:
        raise HTTPException(404, "Change request tidak ditemukan")
    changes = data.model_dump(exclude_unset=True)
    for field, value in changes.items():
        if value is not None:
            setattr(c, field, value)
    audit.log(db, user, "change_request_updated", "change_request", cid, ", ".join(changes))
    db.commit()
    return ChangeRequestOut.model_validate(c)


@router.post("/change-requests/{cid}/action", response_model=ChangeRequestOut)
def change_request_action(
    eid: int,
    cid: int,
    data: ChangeRequestAction,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles("lead", "reviewer")),
):
    """Approval ganda: lead dan reviewer harus setuju (setiapnya satu kali)."""
    e = load_engagement(db, user, eid)
    c = db.get(ChangeRequest, cid)
    if not c or c.engagement_id != eid:
        raise HTTPException(404, "Change request tidak ditemukan")
    if c.status != "proposed":
        raise HTTPException(409, "Change request sudah diproses")
    action = data.action.lower()
    if action not in ("approve", "reject"):
        raise HTTPException(400, "Aksi harus 'approve' atau 'reject'")
    if action == "reject":
        c.status = "rejected"
        c.rejection_reason = data.rejection_reason or ""
        audit.log(db, user, "change_request_rejected", "change_request", cid, c.rejection_reason)
        db.commit()
        return ChangeRequestOut.model_validate(c)
    # approve: track per-approver using approved_by_id (first approver)
    if not c.approved_by_id:
        c.approved_by_id = user.id
        audit.log(db, user, "change_request_approved_partial", "change_request", cid, user.role)
        db.commit()
        return ChangeRequestOut.model_validate(c)
    first_approver = db.get(User, c.approved_by_id)
    if c.approved_by_id == user.id:
        raise HTTPException(409, "Approver pertama tidak dapat menyetujui dua kali")
    if first_approver and first_approver.role == user.role:
        raise HTTPException(409, "Approval ganda memerlukan satu lead dan satu reviewer")
    # second approver from a different role -> fully approved and apply changes
    c.status = "approved"
    c.approved_at = utcnow()
    applied = []
    if c.scope_after.strip() and c.scope_after != e.scope:
        e.scope = c.scope_after
        applied.append("scope")
    if c.roe_after.strip() and c.roe_after != e.roe_text:
        e.roe_text = c.roe_after
        applied.append("roe")
    if applied:
        reset_roe_approval(db, e, user, f"change_request:{cid} applied {','.join(applied)}")
    diff_detail = ", ".join(applied) or "no field changed"
    audit.log(
        db, user, "change_request_approved", "change_request", cid,
        f"full approval; first:{c.approved_by_id}; second:{user.id}; "
        f"roles:{first_approver.role if first_approver else '-'}:{user.role}; applied:{diff_detail}",
    )
    notify_many(db, engagement_recipients(e), "change_request",
                f"Change request disetujui: {c.title}",
                f"Perubahan diterapkan: {diff_detail}", "change_request", cid,
                f"#/engagements/{e.id}/governance", user.id)
    db.commit()
    return ChangeRequestOut.model_validate(c)


@router.get("/change-requests/{cid}/diff")
def change_request_diff(
    eid: int,
    cid: int,
    db: Session = Depends(get_db),
    user: User = Depends(current_user),
):
    load_engagement(db, user, eid)
    c = db.get(ChangeRequest, cid)
    if not c or c.engagement_id != eid:
        raise HTTPException(404, "Change request tidak ditemukan")
    fields = [
        ("scope", c.scope_before, c.scope_after),
        ("roe", c.roe_before, c.roe_after),
    ]
    return {
        "id": c.id,
        "title": c.title,
        "status": c.status,
        "changes": [
            {"field": name, "before": before, "after": after, "changed": before != after}
            for name, before, after in fields
        ],
    }
