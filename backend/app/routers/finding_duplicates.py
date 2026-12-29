from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func
from sqlalchemy.orm import Session

from .. import audit
from ..cvss import CvssError, calculate, normalize_vector
from ..database import get_db
from ..deps import (
    current_user,
    load_engagement,
    require_roles,
)
from ..models import (
    Evidence,
    Finding,
    FindingDuplicate,
    User,
    utcnow,
)
from ..schemas import (
    FindingDuplicateIn,
    FindingDuplicateOut,
    FindingDuplicateUpdate,
    FindingMergeIn,
    FindingSplitIn,
)

router = APIRouter(prefix="/api/engagements/{eid}/finding-duplicates", tags=["finding_duplicates"])

DUPLICATE_ACTIONS = {"duplicate", "merge", "split"}


def _validate_action(action: str) -> str:
    norm = (action or "").strip().lower()
    if norm not in DUPLICATE_ACTIONS:
        raise HTTPException(422, "Aksi tidak valid (duplicate, merge, split)")
    return norm


def _load_finding(db: Session, eid: int, fid: int, message: str = "Finding tidak ditemukan") -> Finding:
    f = db.get(Finding, fid)
    if not f or f.engagement_id != eid:
        raise HTTPException(404, message)
    return f


def _finding_code(f: Finding) -> str:
    return f"F-{f.number:03d}"


@router.get("", response_model=list[FindingDuplicateOut])
def list_finding_duplicates(
    eid: int,
    db: Session = Depends(get_db),
    user: User = Depends(current_user),
    finding_id: int | None = Query(None),
    action: str | None = Query(None),
):
    load_engagement(db, user, eid)
    q = db.query(FindingDuplicate).join(Finding, FindingDuplicate.finding_id == Finding.id).filter(
        Finding.engagement_id == eid)
    if finding_id is not None:
        q = q.filter(FindingDuplicate.finding_id == finding_id)
    if action:
        q = q.filter(FindingDuplicate.action == action)
    return [FindingDuplicateOut.model_validate(d) for d in q.order_by(FindingDuplicate.created_at.desc()).all()]


@router.post("", response_model=FindingDuplicateOut, status_code=201)
def create_finding_duplicate(
    eid: int,
    data: FindingDuplicateIn,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles("lead", "reviewer")),
):
    load_engagement(db, user, eid)
    action = _validate_action(data.action)
    f = _load_finding(db, eid, data.finding_id)
    target = None
    if data.duplicate_of_id is not None:
        if data.duplicate_of_id == data.finding_id:
            raise HTTPException(422, "Temuan tidak dapat diduplikasi dengan dirinya sendiri")
        target = _load_finding(db, eid, data.duplicate_of_id, "Finding duplikat tidak ditemukan")
    if action == "duplicate":
        if target is None:
            raise HTTPException(422, "Temuan duplikat tujuan wajib diisi")
        f.status = "duplicate"
        f.status_reason = (f"Duplikat dari {_finding_code(target)}: {data.reason}" if data.reason
                           else f"Duplikat dari {_finding_code(target)}")
    d = FindingDuplicate(
        finding_id=data.finding_id,
        duplicate_of_id=data.duplicate_of_id,
        action=action,
        reason=data.reason,
        merged_by_id=user.id,
        merged_at=utcnow(),
    )
    db.add(d)
    db.flush()
    audit.log(db, user, "finding_duplicate_created", "finding_duplicate", d.id,
              f"finding:{data.finding_id} aksi:{action}")
    db.commit()
    return FindingDuplicateOut.model_validate(d)


@router.post("/merge", response_model=FindingDuplicateOut, status_code=201)
def merge_findings(
    eid: int,
    data: FindingMergeIn,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles("lead", "reviewer")),
):
    load_engagement(db, user, eid)
    primary = _load_finding(db, eid, data.primary_finding_id, "Temuan utama tidak ditemukan")
    duplicate = _load_finding(db, eid, data.duplicate_finding_id, "Temuan duplikat tidak ditemukan")
    if primary.id == duplicate.id:
        raise HTTPException(422, "Temuan utama dan duplikat harus berbeda")
    for ev in db.query(Evidence).filter(Evidence.finding_id == duplicate.id,
                                        Evidence.retest_id.is_(None)).all():
        ev.finding_id = primary.id
    duplicate.status = "duplicate"
    duplicate.status_reason = (f"Digabung ke {_finding_code(primary)}: {data.reason}" if data.reason
                               else f"Digabung ke {_finding_code(primary)}")
    d = FindingDuplicate(
        finding_id=duplicate.id,
        duplicate_of_id=primary.id,
        action="merge",
        reason=data.reason,
        merged_by_id=user.id,
        merged_at=utcnow(),
    )
    db.add(d)
    db.flush()
    audit.log(db, user, "finding_merged", "finding", duplicate.id,
              f"{_finding_code(duplicate)}->{_finding_code(primary)}")
    db.commit()
    return FindingDuplicateOut.model_validate(d)


@router.post("/split")
def split_finding(
    eid: int,
    data: FindingSplitIn,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles("lead", "reviewer")),
):
    load_engagement(db, user, eid)
    source = _load_finding(db, eid, data.finding_id)
    raw_vector = data.cvss_vector or source.cvss_vector
    try:
        score, severity = calculate(raw_vector)
        vector = normalize_vector(raw_vector)
    except CvssError as exc:
        raise HTTPException(422, str(exc))
    selected = []
    if data.evidence_ids:
        ids = set(data.evidence_ids)
        selected = (db.query(Evidence)
                    .filter(Evidence.finding_id == source.id, Evidence.retest_id.is_(None),
                            Evidence.id.in_(ids)).all())
        if len(selected) != len(ids):
            raise HTTPException(422, "Sebagian bukti tidak ditemukan pada temuan sumber")
    nxt = (db.query(func.max(Finding.number)).filter(Finding.engagement_id == eid).scalar() or 0) + 1
    new = Finding(
        engagement_id=eid,
        number=nxt,
        title=data.title,
        description=data.description,
        impact=data.impact,
        recommendation=data.recommendation,
        cvss_vector=vector,
        cvss_version="4.0",
        cvss_score=score,
        severity=severity,
        status="open",
        created_by_id=user.id,
        poc_steps=source.poc_steps,
        poc_request=source.poc_request,
        poc_response=source.poc_response,
        poc_screenshot=source.poc_screenshot,
        poc_video=source.poc_video,
    )
    db.add(new)
    db.flush()
    for ev in selected:
        ev.finding_id = new.id
    d = FindingDuplicate(
        finding_id=source.id,
        duplicate_of_id=new.id,
        action="split",
        reason=data.reason,
        merged_by_id=user.id,
        merged_at=utcnow(),
    )
    db.add(d)
    db.flush()
    audit.log(db, user, "finding_split", "finding", source.id,
              f"{_finding_code(source)}->{_finding_code(new)}")
    db.commit()
    return {"duplicate_id": d.id, "finding_id": new.id, "code": _finding_code(new)}


@router.patch("/{did}", response_model=FindingDuplicateOut)
def update_finding_duplicate(
    eid: int,
    did: int,
    data: FindingDuplicateUpdate,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles("lead", "reviewer")),
):
    load_engagement(db, user, eid)
    d = db.get(FindingDuplicate, did)
    if not d:
        raise HTTPException(404, "Finding duplicate tidak ditemukan")
    f = db.get(Finding, d.finding_id)
    if not f or f.engagement_id != eid:
        raise HTTPException(404, "Finding tidak ditemukan")
    changes = data.model_dump(exclude_unset=True)
    if changes.get("action") is not None:
        changes["action"] = _validate_action(changes["action"])
    if changes.get("finding_id") is not None:
        _load_finding(db, eid, changes["finding_id"])
    effective_fid = changes.get("finding_id") if changes.get("finding_id") is not None else d.finding_id
    effective_dup = changes.get("duplicate_of_id") if changes.get("duplicate_of_id") is not None else d.duplicate_of_id
    if effective_dup is not None:
        if effective_dup == effective_fid:
            raise HTTPException(422, "Temuan tidak dapat diduplikasi dengan dirinya sendiri")
        _load_finding(db, eid, effective_dup, "Finding duplikat tidak ditemukan")
    for field, value in changes.items():
        if value is not None:
            setattr(d, field, value)
    audit.log(db, user, "finding_duplicate_updated", "finding_duplicate", did, ", ".join(changes))
    db.commit()
    return FindingDuplicateOut.model_validate(d)


@router.delete("/{did}", status_code=204)
def delete_finding_duplicate(
    eid: int,
    did: int,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles("lead", "reviewer")),
):
    load_engagement(db, user, eid)
    d = db.get(FindingDuplicate, did)
    if not d:
        raise HTTPException(404, "Finding duplicate tidak ditemukan")
    f = db.get(Finding, d.finding_id)
    if not f or f.engagement_id != eid:
        raise HTTPException(404, "Finding tidak ditemukan")
    db.delete(d)
    audit.log(db, user, "finding_duplicate_deleted", "finding_duplicate", did, "")
    db.commit()
    return None
