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
    EvidenceVault,
    Finding,
    User,
    utcnow,
)
from ..schemas import (
    EvidenceVaultIn,
    EvidenceVaultOut,
    EvidenceVaultUpdate,
)

router = APIRouter(prefix="/api/engagements/{eid}/evidence-vaults", tags=["evidence_vaults"])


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
    return [EvidenceVaultOut.model_validate(v) for v in q.order_by(EvidenceVault.created_at.desc()).all()]


@router.post("", response_model=EvidenceVaultOut, status_code=201)
def create_evidence_vault(
    eid: int,
    data: EvidenceVaultIn,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles("lead", "reviewer", "tester")),
):
    load_engagement(db, user, eid)
    ev = db.get(Evidence, data.evidence_id)
    if not ev:
        raise HTTPException(404, "Evidence tidak ditemukan")
    f = db.get(Finding, ev.finding_id)
    if not f or f.engagement_id != eid:
        raise HTTPException(404, "Finding tidak ditemukan")
    v = EvidenceVault(
        evidence_id=data.evidence_id,
        checksum_sha256=data.checksum_sha256,
        thumbnail_path=data.thumbnail_path,
        preview_path=data.preview_path,
        virus_scan_result=data.virus_scan_result,
        version=data.version,
        retention_days=data.retention_days,
    )
    db.add(v)
    db.flush()
    audit.log(db, user, "evidence_vault_created", "evidence_vault", v.id, f"evidence:{data.evidence_id}")
    db.commit()
    return EvidenceVaultOut.model_validate(v)


@router.patch("/{vid}", response_model=EvidenceVaultOut)
def update_evidence_vault(
    eid: int,
    vid: int,
    data: EvidenceVaultUpdate,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles("lead", "reviewer", "tester")),
):
    load_engagement(db, user, eid)
    v = db.get(EvidenceVault, vid)
    if not v:
        raise HTTPException(404, "Evidence vault tidak ditemukan")
    ev = db.get(Evidence, v.evidence_id)
    if not ev:
        raise HTTPException(404, "Evidence tidak ditemukan")
    f = db.get(Finding, ev.finding_id)
    if not f or f.engagement_id != eid:
        raise HTTPException(404, "Finding tidak ditemukan")
    changes = data.model_dump(exclude_unset=True)
    for field, value in changes.items():
        if value is not None:
            setattr(v, field, value)
    audit.log(db, user, "evidence_vault_updated", "evidence_vault", vid, ", ".join(changes))
    db.commit()
    return EvidenceVaultOut.model_validate(v)


@router.delete("/{vid}", status_code=204)
def delete_evidence_vault(
    eid: int,
    vid: int,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles("lead", "reviewer", "tester")),
):
    load_engagement(db, user, eid)
    v = db.get(EvidenceVault, vid)
    if not v:
        raise HTTPException(404, "Evidence vault tidak ditemukan")
    ev = db.get(Evidence, v.evidence_id)
    if not ev:
        raise HTTPException(404, "Evidence tidak ditemukan")
    f = db.get(Finding, ev.finding_id)
    if not f or f.engagement_id != eid:
        raise HTTPException(404, "Finding tidak ditemukan")
    db.delete(v)
    audit.log(db, user, "evidence_vault_deleted", "evidence_vault", vid, "")
    db.commit()
    return None
