from datetime import UTC, datetime
import json
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from .. import audit
from ..automation_service import (
    ensure_regression_check,
    ensure_regression_sweep,
    upsert_fix_verification,
)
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
    Retest,
    User,
    utcnow,
)
from ..schemas import (
    RetestIn,
    RetestOut,
)

router = APIRouter(prefix="/api/engagements/{eid}/findings/{fid}/retests", tags=["retests"])


@router.post("", response_model=RetestOut, status_code=201)
def create_retest(
    eid: int,
    fid: int,
    data: RetestIn,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles("lead", "tester", "reviewer")),
):
    load_engagement(db, user, eid)
    f = db.query(Finding).filter(Finding.id == fid, Finding.engagement_id == eid).first()
    if not f:
        raise HTTPException(404, "Finding tidak ditemukan")
    nxt = (db.query(Retest).filter(Retest.finding_id == fid).count() or 0) + 1
    r = Retest(
        finding_id=fid,
        round_no=data.round_no or nxt,
        result=data.result,
        tested_at=data.tested_at or utcnow().date(),
        planned_at=data.planned_at,
        checklist=json.dumps([item.model_dump() for item in data.checklist]),
        notes=data.notes,
        tester_id=data.tester_id or user.id,
    )
    db.add(r)
    old = f.status
    f.status = "retest_passed" if data.result == "passed" else "open"
    db.flush()
    upsert_fix_verification(db, f, r, user)
    if data.result == "passed":
        ensure_regression_check(db, f, r, user)
    ensure_regression_sweep(db, f.engagement, r, user)
    audit.log(db, user, "retest_created", "retest", r.id, f"finding {fid} r{data.round_no}: {data.result}; {old}->{f.status}")
    db.commit()
    return RetestOut.model_validate(r)


@router.get("", response_model=list[RetestOut])
def list_retests(
    eid: int,
    fid: int,
    db: Session = Depends(get_db),
    user: User = Depends(current_user),
):
    load_engagement(db, user, eid)
    f = db.query(Finding).filter(Finding.id == fid, Finding.engagement_id == eid).first()
    if not f:
        raise HTTPException(404, "Temuan tidak ditemukan")
    rows = db.query(Retest).filter(Retest.finding_id == fid).order_by(Retest.round_no.asc()).all()
    return [RetestOut.model_validate(r) for r in rows]


@router.get("/{rt_id}", response_model=RetestOut)
def get_retest(
    eid: int,
    fid: int,
    rt_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(current_user),
):
    load_engagement(db, user, eid)
    f = db.query(Finding).filter(Finding.id == fid, Finding.engagement_id == eid).first()
    if not f:
        raise HTTPException(404, "Temuan tidak ditemukan")
    r = db.query(Retest).filter(Retest.id == rt_id, Retest.finding_id == fid).first()
    if not r:
        raise HTTPException(404, "Retest tidak ditemukan")
    return RetestOut.model_validate(r)


@router.delete("/{rt_id}", status_code=204)
def delete_retest(
    eid: int,
    fid: int,
    rt_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles("lead", "reviewer")),
):
    load_engagement(db, user, eid)
    f = db.query(Finding).filter(Finding.id == fid, Finding.engagement_id == eid).first()
    if not f:
        raise HTTPException(404, "Temuan tidak ditemukan")
    r = db.query(Retest).filter(Retest.id == rt_id, Retest.finding_id == fid).first()
    if not r:
        raise HTTPException(404, "Retest tidak ditemukan")
    db.delete(r)
    audit.log(db, user, "retest_deleted", "retest", rt_id, f"finding:{fid}")
    db.commit()
    return None
