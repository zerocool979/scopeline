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
    SeverityOverride,
    User,
    utcnow,
)
from ..schemas import (
    SeverityOverrideIn,
    SeverityOverrideOut,
    SeverityOverrideUpdate,
)

router = APIRouter(prefix="/api/engagements/{eid}/severity-overrides", tags=["severity_overrides"])


@router.get("", response_model=list[SeverityOverrideOut])
def list_severity_overrides(
    eid: int,
    db: Session = Depends(get_db),
    user: User = Depends(current_user),
    finding_id: int | None = Query(None),
):
    load_engagement(db, user, eid)
    q = db.query(SeverityOverride).join(Finding).filter(Finding.engagement_id == eid)
    if finding_id is not None:
        q = q.filter(SeverityOverride.finding_id == finding_id)
    return [SeverityOverrideOut.model_validate(s) for s in q.order_by(SeverityOverride.created_at.desc()).all()]


@router.post("", response_model=SeverityOverrideOut, status_code=201)
def create_severity_override(
    eid: int,
    data: SeverityOverrideIn,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles("lead", "reviewer")),
):
    load_engagement(db, user, eid)
    f = db.get(Finding, data.finding_id)
    if not f or f.engagement_id != eid:
        raise HTTPException(404, "Finding tidak ditemukan")
    s = SeverityOverride(
        finding_id=data.finding_id,
        original_severity=data.original_severity,
        overridden_severity=data.overridden_severity,
        reason=data.reason,
        override_by_id=user.id,
    )
    db.add(s)
    db.flush()
    audit.log(db, user, "severity_override_created", "severity_override", s.id, f"finding:{data.finding_id}")
    db.commit()
    return SeverityOverrideOut.model_validate(s)


@router.patch("/{sid}", response_model=SeverityOverrideOut)
def update_severity_override(
    eid: int,
    sid: int,
    data: SeverityOverrideUpdate,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles("lead", "reviewer")),
):
    load_engagement(db, user, eid)
    s = db.get(SeverityOverride, sid)
    if not s:
        raise HTTPException(404, "Severity override tidak ditemukan")
    f = db.get(Finding, s.finding_id)
    if not f or f.engagement_id != eid:
        raise HTTPException(404, "Finding tidak ditemukan")
    changes = data.model_dump(exclude_unset=True)
    for field, value in changes.items():
        if value is not None:
            setattr(s, field, value)
    audit.log(db, user, "severity_override_updated", "severity_override", sid, ", ".join(changes))
    db.commit()
    return SeverityOverrideOut.model_validate(s)


@router.delete("/{sid}", status_code=204)
def delete_severity_override(
    eid: int,
    sid: int,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles("lead", "reviewer")),
):
    load_engagement(db, user, eid)
    s = db.get(SeverityOverride, sid)
    if not s:
        raise HTTPException(404, "Severity override tidak ditemukan")
    f = db.get(Finding, s.finding_id)
    if not f or f.engagement_id != eid:
        raise HTTPException(404, "Finding tidak ditemukan")
    db.delete(s)
    audit.log(db, user, "severity_override_deleted", "severity_override", sid, "")
    db.commit()
    return None
