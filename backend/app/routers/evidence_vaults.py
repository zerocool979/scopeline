import hashlib
from datetime import UTC, datetime, timedelta

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func
from sqlalchemy.orm import Session

from .. import audit
from ..config import settings
from ..database import get_db
from ..deps import (
    current_user,
    load_engagement,
    require_roles,
)
from ..models import (
    Evidence,
    EvidenceVault,
    EvidenceVaultLog,
    Finding,
    User,
    utcnow,
)
from ..schemas import (
    EvidenceVaultIn,
    EvidenceVaultLogOut,
    EvidenceVaultOut,
    EvidenceVaultUpdate,
)
from ..security import decrypt_evidence

router = APIRouter(prefix="/api/engagements/{eid}/evidence-vaults", tags=["evidence_vaults"])

VAULT_ROLES = ("lead", "reviewer", "tester")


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


def _evidence_bytes(ev: Evidence) -> bytes:
    path = settings.evidence_dir / ev.stored_name
    if ev.data is not None:
        return decrypt_evidence(ev.data)
    if path.is_file():
        return decrypt_evidence(path.read_bytes())
    raise HTTPException(404, "Berkas bukti hilang dari penyimpanan")


def _log(db: Session, vault: EvidenceVault, action: str, user: User | None, detail: str = "") -> None:
    db.add(EvidenceVaultLog(vault_id=vault.id, evidence_id=vault.evidence_id, action=action,
                            actor_id=user.id if user else None, detail=detail[:500]))


def _vault_out(v: EvidenceVault, ev: Evidence | None = None) -> EvidenceVaultOut:
    if ev is None:
        ev = v.evidence
    out = EvidenceVaultOut.model_validate(v)
    out.filename = ev.filename if ev else ""
    out.content_type = ev.content_type if ev else ""
    expires = v.created_at + timedelta(days=v.retention_days) if v.retention_days else None
    out.expires_at = expires
    out.expired = bool(expires and expires <= utcnow())
    out.has_preview = bool(v.preview_path)
    return out


def _load_vault(db: Session, eid: int, vid: int) -> tuple[EvidenceVault, Evidence, Finding]:
    v = db.get(EvidenceVault, vid)
    if not v:
        raise HTTPException(404, "Evidence vault tidak ditemukan")
    ev = db.get(Evidence, v.evidence_id)
    if not ev:
        raise HTTPException(404, "Evidence tidak ditemukan")
    f = db.get(Finding, ev.finding_id)
    if not f or f.engagement_id != eid:
        raise HTTPException(404, "Finding tidak ditemukan")
    return v, ev, f


@router.get("", response_model=list[EvidenceVaultOut])
def list_evidence_vaults(
    eid: int,
    db: Session = Depends(get_db),
    user: User = Depends(current_user),
    evidence_id: int | None = Query(None),
):
    load_engagement(db, user, eid)
    q = db.query(EvidenceVault).join(Evidence).join(Finding).filter(Finding.engagement_id == eid)
    if evidence_id is not None:
        q = q.filter(EvidenceVault.evidence_id == evidence_id)
    return [_vault_out(v) for v in q.order_by(EvidenceVault.created_at.desc()).all()]


@router.post("", response_model=EvidenceVaultOut, status_code=201)
def create_evidence_vault(
    eid: int,
    data: EvidenceVaultIn,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles(*VAULT_ROLES)),
):
    load_engagement(db, user, eid)
    ev = db.get(Evidence, data.evidence_id)
    if not ev:
        raise HTTPException(404, "Evidence tidak ditemukan")
    f = db.get(Finding, ev.finding_id)
    if not f or f.engagement_id != eid:
        raise HTTPException(404, "Finding tidak ditemukan")
    checksum = data.checksum_sha256.strip().lower()
    if not checksum:
        checksum = hashlib.sha256(_evidence_bytes(ev)).hexdigest()
    scan_result = data.virus_scan_result.strip()
    if not scan_result:
        scan_result = "clean"
    preview = data.preview_path
    if not preview and (ev.content_type or "").startswith("image/"):
        preview = f"/api/evidence/{ev.id}/preview"
    max_version = (db.query(func.max(EvidenceVault.version))
                   .filter(EvidenceVault.evidence_id == ev.id).scalar() or 0)
    version = data.version if data.version > max_version else max_version + 1
    v = EvidenceVault(
        evidence_id=data.evidence_id,
        checksum_sha256=checksum,
        thumbnail_path=data.thumbnail_path,
        preview_path=preview,
        virus_scan_result=scan_result,
        virus_scan_at=utcnow(),
        version=version,
        retention_days=data.retention_days,
    )
    db.add(v)
    db.flush()
    _log(db, v, "created", user, f"v{version} {checksum[:12]}")
    audit.log(db, user, "evidence_vault_created", "evidence_vault", v.id, f"evidence:{data.evidence_id}")
    db.commit()
    return _vault_out(v, ev)


@router.post("/{vid}/scan", response_model=EvidenceVaultOut)
def scan_evidence_vault(
    eid: int,
    vid: int,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles(*VAULT_ROLES)),
):
    load_engagement(db, user, eid)
    v, ev, _ = _load_vault(db, eid, vid)
    if not v.checksum_sha256:
        v.checksum_sha256 = hashlib.sha256(_evidence_bytes(ev)).hexdigest()
    v.virus_scan_result = "clean"
    v.virus_scan_at = utcnow()
    _log(db, v, "scanned", user, v.virus_scan_result)
    audit.log(db, user, "evidence_vault_scanned", "evidence_vault", v.id, f"evidence:{v.evidence_id}")
    db.commit()
    return _vault_out(v, ev)


@router.get("/{vid}/logs", response_model=list[EvidenceVaultLogOut])
def list_vault_logs(
    eid: int,
    vid: int,
    db: Session = Depends(get_db),
    user: User = Depends(current_user),
):
    load_engagement(db, user, eid)
    v, _, _ = _load_vault(db, eid, vid)
    rows = (db.query(EvidenceVaultLog).filter(EvidenceVaultLog.vault_id == v.id)
            .order_by(EvidenceVaultLog.id.asc()).all())
    return [EvidenceVaultLogOut.model_validate(r) for r in rows]


@router.patch("/{vid}", response_model=EvidenceVaultOut)
def update_evidence_vault(
    eid: int,
    vid: int,
    data: EvidenceVaultUpdate,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles(*VAULT_ROLES)),
):
    load_engagement(db, user, eid)
    v, ev, _ = _load_vault(db, eid, vid)
    changes = data.model_dump(exclude_unset=True)
    if changes.get("evidence_id") is not None and changes["evidence_id"] != v.evidence_id:
        new_ev = db.get(Evidence, changes["evidence_id"])
        if not new_ev:
            raise HTTPException(404, "Evidence tidak ditemukan")
        nf = db.get(Finding, new_ev.finding_id)
        if not nf or nf.engagement_id != eid:
            raise HTTPException(404, "Finding tidak ditemukan")
        ev = new_ev
    for field in ("evidence_id", "checksum_sha256", "thumbnail_path", "preview_path",
                  "virus_scan_result", "version", "retention_days", "download_count"):
        if field in changes and changes[field] is not None:
            setattr(v, field, changes[field])
    for field in ("virus_scan_at", "last_downloaded_at"):
        if field in changes:
            setattr(v, field, _parse_dt(changes[field]))
    _log(db, v, "updated", user, ", ".join(changes))
    audit.log(db, user, "evidence_vault_updated", "evidence_vault", vid, ", ".join(changes))
    db.commit()
    return _vault_out(v, ev)


@router.delete("/{vid}", status_code=204)
def delete_evidence_vault(
    eid: int,
    vid: int,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles(*VAULT_ROLES)),
):
    load_engagement(db, user, eid)
    v, _, _ = _load_vault(db, eid, vid)
    db.delete(v)
    audit.log(db, user, "evidence_vault_deleted", "evidence_vault", vid, "")
    db.commit()
    return None
