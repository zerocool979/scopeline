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
    Evidence,
    Finding,
    FixVerificationMatrix,
    Ticket,
    User,
    utcnow,
)
from ..schemas import (
    FixVerificationMatrixIn,
    FixVerificationMatrixOut,
    FixVerificationMatrixUpdate,
)

router = APIRouter(prefix="/api/engagements/{eid}/fix-verification", tags=["fix_verification"])


@router.get("", response_model=list[FixVerificationMatrixOut])
def list_fix_verification(
    eid: int,
    db: Session = Depends(get_db),
    user: User = Depends(current_user),
    finding_id: int | None = Query(None),
    status: str | None = Query(None),
):
    load_engagement(db, user, eid)
    q = db.query(FixVerificationMatrix).filter(FixVerificationMatrix.engagement_id == eid)
    if finding_id is not None:
        q = q.filter(FixVerificationMatrix.finding_id == finding_id)
    if status:
        q = q.filter(FixVerificationMatrix.status == status)
    return [FixVerificationMatrixOut.model_validate(r) for r in q.order_by(FixVerificationMatrix.round_no.asc()).all()]


@router.post("", response_model=FixVerificationMatrixOut, status_code=201)
def create_fix_verification(
    eid: int,
    data: FixVerificationMatrixIn,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles("lead", "tester", "reviewer")),
):
    e = load_engagement(db, user, eid)
    f = db.query(Finding).filter(Finding.id == data.finding_id, Finding.engagement_id == eid).first()
    if not f:
        raise HTTPException(404, "Finding tidak ditemukan")
    if data.evidence_id is not None:
        ev = db.query(Evidence).filter(Evidence.id == data.evidence_id,
                                       Evidence.finding_id == data.finding_id).first()
        if not ev:
            raise HTTPException(404, "Bukti tidak ditemukan pada temuan ini")
    v = FixVerificationMatrix(
        engagement_id=e.id,
        finding_id=data.finding_id,
        round_no=data.round_no,
        status=data.status,
        verdict=data.verdict,
        reason=data.reason,
        evidence_id=data.evidence_id,
        verified_by_id=data.verified_by_id,
        verified_at=datetime.fromisoformat(data.verified_at) if data.verified_at else datetime.now(UTC).replace(tzinfo=None),
        notes=data.notes,
    )
    db.add(v)
    db.flush()
    audit.log(db, user, "fix_verification_created", "fix_verification_matrix", v.id,
              f"finding {data.finding_id} verdict:{data.verdict or '-'}")
    db.commit()
    return FixVerificationMatrixOut.model_validate(v)


@router.patch("/{vid}", response_model=FixVerificationMatrixOut)
def update_fix_verification(
    eid: int,
    vid: int,
    data: FixVerificationMatrixUpdate,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles("lead", "tester", "reviewer")),
):
    load_engagement(db, user, eid)
    v = db.query(FixVerificationMatrix).filter(FixVerificationMatrix.id == vid, FixVerificationMatrix.engagement_id == eid).first()
    if not v:
        raise HTTPException(404, "Fix verification tidak ditemukan")
    changes = data.model_dump(exclude_unset=True)
    if changes.get("evidence_id") is not None:
        ev = db.query(Evidence).filter(Evidence.id == changes["evidence_id"],
                                       Evidence.finding_id == v.finding_id).first()
        if not ev:
            raise HTTPException(404, "Bukti tidak ditemukan pada temuan ini")
    for field, value in changes.items():
        if value is not None:
            if field in ("verified_at",) and value:
                setattr(v, field, datetime.fromisoformat(value))
            else:
                setattr(v, field, value)
    audit.log(db, user, "fix_verification_updated", "fix_verification_matrix", vid, ", ".join(changes))
    db.commit()
    return FixVerificationMatrixOut.model_validate(v)


@router.delete("/{vid}", status_code=204)
def delete_fix_verification(
    eid: int,
    vid: int,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles("lead", "reviewer")),
):
    load_engagement(db, user, eid)
    v = db.query(FixVerificationMatrix).filter(FixVerificationMatrix.id == vid, FixVerificationMatrix.engagement_id == eid).first()
    if not v:
        raise HTTPException(404, "Fix verification tidak ditemukan")
    db.delete(v)
    audit.log(db, user, "fix_verification_deleted", "fix_verification_matrix", vid, "")
    db.commit()
    return None
