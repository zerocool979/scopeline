from datetime import UTC, datetime

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from .. import audit
from ..database import get_db
from ..deps import current_user, load_engagement, require_roles
from ..models import Finding, RegressionCheck, Retest, User
from ..schemas import (
    RegressionCheckIn,
    RegressionCheckOut,
    RegressionCheckUpdate,
)

router = APIRouter(prefix="/api/engagements/{eid}/regression-checks", tags=["regression_checks"])
ALLOWED_STATUS = ("pending", "passed", "failed", "regression_detected")


def _query(db: Session, eid: int):
    return (
        db.query(RegressionCheck)
        .join(Finding, RegressionCheck.finding_id == Finding.id)
        .filter(Finding.engagement_id == eid)
    )


@router.get("", response_model=list[RegressionCheckOut])
def list_regression_checks(
    eid: int,
    db: Session = Depends(get_db),
    user: User = Depends(current_user),
    finding_id: int | None = Query(None),
    status: str | None = Query(None),
):
    load_engagement(db, user, eid)
    q = _query(db, eid)
    if finding_id is not None:
        q = q.filter(RegressionCheck.finding_id == finding_id)
    if status:
        q = q.filter(RegressionCheck.status == status)
    return [RegressionCheckOut.model_validate(r) for r in q.order_by(RegressionCheck.created_at.desc()).all()]


@router.post("", response_model=RegressionCheckOut, status_code=201)
def create_regression_check(
    eid: int,
    data: RegressionCheckIn,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles("lead", "tester", "reviewer")),
):
    load_engagement(db, user, eid)
    f = db.query(Finding).filter(Finding.id == data.finding_id, Finding.engagement_id == eid).first()
    if not f:
        raise HTTPException(404, "Finding tidak ditemukan")
    if data.status not in ALLOWED_STATUS:
        raise HTTPException(422, "Status regression check tidak valid")
    rt = db.query(Retest).filter(Retest.id == data.retest_round_id, Retest.finding_id == f.id).first()
    if not rt:
        raise HTTPException(404, "Retest tidak ditemukan")
    rc = RegressionCheck(
        finding_id=f.id,
        retest_round_id=rt.id,
        round_no=data.round_no,
        status=data.status,
        tested_at=datetime.fromisoformat(data.tested_at) if data.tested_at else datetime.now(UTC).replace(tzinfo=None),
        tester_id=data.tester_id or user.id,
        notes=data.notes,
    )
    db.add(rc)
    db.flush()
    audit.log(db, user, "regression_check_created", "regression_check", rc.id, f"finding {f.id}")
    db.commit()
    return RegressionCheckOut.model_validate(rc)


@router.get("/{rc_id}", response_model=RegressionCheckOut)
def get_regression_check(
    eid: int,
    rc_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(current_user),
):
    load_engagement(db, user, eid)
    rc = _query(db, eid).filter(RegressionCheck.id == rc_id).first()
    if not rc:
        raise HTTPException(404, "Regression check tidak ditemukan")
    return RegressionCheckOut.model_validate(rc)


@router.patch("/{rc_id}", response_model=RegressionCheckOut)
def update_regression_check(
    eid: int,
    rc_id: int,
    data: RegressionCheckUpdate,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles("lead", "tester", "reviewer")),
):
    load_engagement(db, user, eid)
    rc = _query(db, eid).filter(RegressionCheck.id == rc_id).first()
    if not rc:
        raise HTTPException(404, "Regression check tidak ditemukan")
    changes = data.model_dump(exclude_unset=True)
    if "status" in changes and changes["status"] not in ALLOWED_STATUS:
        raise HTTPException(422, "Status regression check tidak valid")
    for field, value in changes.items():
        if value is not None:
            if field == "tested_at":
                setattr(rc, field, datetime.fromisoformat(value))
            else:
                setattr(rc, field, value)
    audit.log(db, user, "regression_check_updated", "regression_check", rc_id, ", ".join(changes))
    db.commit()
    return RegressionCheckOut.model_validate(rc)


@router.delete("/{rc_id}", status_code=204)
def delete_regression_check(
    eid: int,
    rc_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles("lead", "reviewer")),
):
    load_engagement(db, user, eid)
    rc = _query(db, eid).filter(RegressionCheck.id == rc_id).first()
    if not rc:
        raise HTTPException(404, "Regression check tidak ditemukan")
    db.delete(rc)
    audit.log(db, user, "regression_check_deleted", "regression_check", rc_id, "")
    db.commit()
    return None
