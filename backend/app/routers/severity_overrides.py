from datetime import UTC, datetime

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from .. import audit
from ..cvss import CvssError, calculate
from ..database import get_db
from ..deps import (
    current_user,
    load_engagement,
    require_roles,
)
from ..models import (
    Finding,
    SeverityOverride,
    User,
    utcnow,
)
from ..schemas import (
    SeverityOverrideIn,
    SeverityOverrideOut,
    SeverityOverrideReviewIn,
    SeverityOverrideUpdate,
)

router = APIRouter(prefix="/api/engagements/{eid}/severity-overrides", tags=["severity_overrides"])

SEVERITIES = {"critical", "high", "medium", "low", "none"}
REVIEW_ROLES = ("lead", "reviewer")


def _parse_dt(value: str | None) -> datetime | None:
    if value is None or value == "":
        return None
    try:
        parsed = datetime.fromisoformat(value)
    except ValueError:
        raise HTTPException(422, "Format waktu tidak valid")
    if parsed.tzinfo is not None:
        parsed = parsed.astimezone(UTC).replace(tzinfo=None)
    return parsed


def _normalize_severity(value: str) -> str:
    v = (value or "").strip().lower()
    if v == "informational":
        v = "none"
    if v not in SEVERITIES:
        raise HTTPException(422, "Severity tidak valid")
    return v


def _restore_finding_severity(db: Session, f: Finding, fallback: str | None = None) -> None:
    active = (db.query(SeverityOverride)
              .filter(SeverityOverride.finding_id == f.id, SeverityOverride.status == "approved")
              .order_by(SeverityOverride.approved_at.desc(), SeverityOverride.id.desc()).first())
    if active is not None and active.overridden_severity in SEVERITIES:
        f.severity = active.overridden_severity
        return
    restored: str | None = None
    if f.cvss_vector:
        try:
            _, base = calculate(f.cvss_vector)
        except CvssError:
            base = None
        if base in SEVERITIES:
            restored = base
    if restored is None and fallback in SEVERITIES:
        restored = fallback
    if restored is not None:
        f.severity = restored


def expire_overrides(db: Session, finding_id: int | None = None) -> int:
    now = utcnow()
    q = db.query(SeverityOverride).filter(
        SeverityOverride.status.in_(("pending", "approved")),
        SeverityOverride.expiry_at.isnot(None),
        SeverityOverride.expiry_at <= now,
    )
    if finding_id is not None:
        q = q.filter(SeverityOverride.finding_id == finding_id)
    rows = q.all()
    if not rows:
        return 0
    affected: dict[int, str] = {}
    for s in rows:
        if s.status == "approved":
            affected.setdefault(s.finding_id, s.original_severity)
        s.status = "expired"
    db.flush()
    for fid, fallback in affected.items():
        f = db.get(Finding, fid)
        if f is not None:
            _restore_finding_severity(db, f, fallback)
            audit.log(db, None, "severity_override_expired", "severity_override", None, f"finding:{fid}")
    db.commit()
    return len(rows)


@router.get("", response_model=list[SeverityOverrideOut])
def list_severity_overrides(
    eid: int,
    db: Session = Depends(get_db),
    user: User = Depends(current_user),
    finding_id: int | None = Query(None),
):
    load_engagement(db, user, eid)
    expire_overrides(db)
    q = db.query(SeverityOverride).join(Finding, SeverityOverride.finding_id == Finding.id).filter(
        Finding.engagement_id == eid)
    if finding_id is not None:
        q = q.filter(SeverityOverride.finding_id == finding_id)
    return [SeverityOverrideOut.model_validate(s) for s in q.order_by(SeverityOverride.created_at.desc()).all()]


@router.post("", response_model=SeverityOverrideOut, status_code=201)
def create_severity_override(
    eid: int,
    data: SeverityOverrideIn,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles(*REVIEW_ROLES)),
):
    load_engagement(db, user, eid)
    f = db.get(Finding, data.finding_id)
    if not f or f.engagement_id != eid:
        raise HTTPException(404, "Finding tidak ditemukan")
    original = (_normalize_severity(data.original_severity) if data.original_severity.strip()
                else _normalize_severity(f.severity))
    overridden = _normalize_severity(data.overridden_severity)
    reason = (data.reason or "").strip()
    if not reason:
        raise HTTPException(422, "Alasan wajib diisi")
    expiry = _parse_dt(data.expiry_at)
    if expiry is not None and expiry <= utcnow():
        raise HTTPException(422, "Kedaluwarsa harus di masa depan")
    s = SeverityOverride(
        finding_id=data.finding_id,
        original_severity=original,
        overridden_severity=overridden,
        reason=reason,
        override_by_id=user.id,
        override_at=None,
        expiry_at=expiry,
        status="pending",
        review_note="",
    )
    db.add(s)
    db.flush()
    audit.log(db, user, "severity_override_created", "severity_override", s.id,
              f"finding:{data.finding_id} {original}->{overridden}")
    db.commit()
    return SeverityOverrideOut.model_validate(s)


@router.post("/{sid}/review", response_model=SeverityOverrideOut)
def review_severity_override(
    eid: int,
    sid: int,
    data: SeverityOverrideReviewIn,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles(*REVIEW_ROLES)),
):
    load_engagement(db, user, eid)
    s = db.get(SeverityOverride, sid)
    if not s:
        raise HTTPException(404, "Severity override tidak ditemukan")
    f = db.get(Finding, s.finding_id)
    if not f or f.engagement_id != eid:
        raise HTTPException(404, "Finding tidak ditemukan")
    if s.status != "pending":
        raise HTTPException(409, "Override sudah diproses")
    if s.override_by_id == user.id:
        raise HTTPException(403, "Persetujuan harus oleh orang lain (empat mata)")
    note = (data.note or "").strip()
    if data.action == "approve":
        s.status = "approved"
        s.approved_by_id = user.id
        s.approved_at = utcnow()
        s.override_at = s.approved_at
        s.review_note = note
        f.severity = s.overridden_severity
        audit.log(db, user, "severity_override_approved", "severity_override", s.id,
                  f"finding:{f.id} {s.original_severity}->{s.overridden_severity}")
    else:
        s.status = "rejected"
        s.review_note = note
        audit.log(db, user, "severity_override_rejected", "severity_override", s.id, f"finding:{f.id}")
    db.commit()
    return SeverityOverrideOut.model_validate(s)


@router.patch("/{sid}", response_model=SeverityOverrideOut)
def update_severity_override(
    eid: int,
    sid: int,
    data: SeverityOverrideUpdate,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles(*REVIEW_ROLES)),
):
    load_engagement(db, user, eid)
    s = db.get(SeverityOverride, sid)
    if not s:
        raise HTTPException(404, "Severity override tidak ditemukan")
    f = db.get(Finding, s.finding_id)
    if not f or f.engagement_id != eid:
        raise HTTPException(404, "Finding tidak ditemukan")
    if s.status != "pending":
        raise HTTPException(409, "Hanya override berstatus pending yang dapat diubah")
    changes = data.model_dump(exclude_unset=True)
    if changes.get("finding_id") is not None and changes["finding_id"] != s.finding_id:
        nf = db.get(Finding, changes["finding_id"])
        if not nf or nf.engagement_id != eid:
            raise HTTPException(404, "Finding tidak ditemukan")
    if changes.get("original_severity") is not None:
        changes["original_severity"] = _normalize_severity(changes["original_severity"])
    if changes.get("overridden_severity") is not None:
        changes["overridden_severity"] = _normalize_severity(changes["overridden_severity"])
    if changes.get("reason") is not None:
        reason = changes["reason"].strip()
        if not reason:
            raise HTTPException(422, "Alasan wajib diisi")
        changes["reason"] = reason
    if "expiry_at" in changes:
        expiry = _parse_dt(changes["expiry_at"])
        if expiry is not None and expiry <= utcnow():
            raise HTTPException(422, "Kedaluwarsa harus di masa depan")
        s.expiry_at = expiry
    if "override_at" in changes:
        s.override_at = _parse_dt(changes["override_at"])
    for field, value in changes.items():
        if field in ("expiry_at", "override_at"):
            continue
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
    user: User = Depends(require_roles(*REVIEW_ROLES)),
):
    load_engagement(db, user, eid)
    s = db.get(SeverityOverride, sid)
    if not s:
        raise HTTPException(404, "Severity override tidak ditemukan")
    f = db.get(Finding, s.finding_id)
    if not f or f.engagement_id != eid:
        raise HTTPException(404, "Finding tidak ditemukan")
    was_applied = s.status in ("approved", "expired")
    fallback = s.original_severity
    db.delete(s)
    db.flush()
    if was_applied:
        _restore_finding_severity(db, f, fallback)
    audit.log(db, user, "severity_override_deleted", "severity_override", sid,
              "severity dipulihkan" if was_applied else "")
    db.commit()
    return None
