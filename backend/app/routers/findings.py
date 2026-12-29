import csv
import hashlib
import io
import json
import re
import uuid
from datetime import date
from pathlib import Path

from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile
from fastapi.responses import Response
from pydantic import ValidationError
from sqlalchemy import func, or_
from sqlalchemy.orm import Session

from .. import audit
from ..automation_service import (
    ensure_regression_check,
    ensure_remediation_ticket,
    ensure_regression_sweep,
    record_ticket_status_change,
    upsert_fix_verification,
)
from ..config import settings
from ..cvss import CvssError, breakdown, calculate, nomenclature, normalize_vector
from ..database import get_db
from ..deps import AUTHORS, REVIEWERS, STAFF, TEXT_EDITORS, WRITERS, current_user, load_engagement, require_roles
from ..models import (
    AuditLog,
    Engagement,
    Evidence,
    EvidenceVault,
    EvidenceVaultLog,
    Finding,
    FindingTargetAsset,
    FindingTemplate,
    Retest,
    ScopeAsset,
    SeverityOverride,
    Ticket,
    User,
    utcnow,
)
from ..notifications import engagement_recipients, notify, notify_many
from ..schemas import CvssIn, FindingIn, FindingStatusIn, FindingUpdate, RetestIn, RetestOut, ReviewIn, TemplateIn
from ..security import decrypt_evidence, encrypt_evidence
from ..webhook_service import safe_emit
from .severity_overrides import expire_overrides

router = APIRouter(prefix="/api", tags=["findings"])

ALLOWED_UPLOAD = {
    "png": ("image/png", b"\x89PNG\r\n\x1a\n"),
    "jpg": ("image/jpeg", b"\xff\xd8\xff"),
    "jpeg": ("image/jpeg", b"\xff\xd8\xff"),
    "gif": ("image/gif", b"GIF8"),
    "pdf": ("application/pdf", b"%PDF-"),
    "txt": ("text/plain", None),
    "log": ("text/plain", None),
}
MAX_EVIDENCE_PER_FINDING = 20


TEXT_FIELDS = {"title", "description", "impact", "recommendation"}
POC_FIELDS = {"poc_steps", "poc_request", "poc_response", "poc_screenshot", "poc_video"}


def _breakdown_or_none(f: Finding):
    if f.cvss_version != "4.0":
        return None
    try:
        return breakdown(f.cvss_vector)
    except CvssError:
        return None


def _active_override(db: Session, fid: int) -> SeverityOverride | None:
    row = (db.query(SeverityOverride)
           .filter(SeverityOverride.finding_id == fid, SeverityOverride.status == "approved")
           .order_by(SeverityOverride.id.desc()).first())
    if row and row.expiry_at and row.expiry_at <= utcnow():
        return None
    return row


def _ev_out(ev: Evidence, blobs: bool = False) -> dict:
    out = {"id": ev.id, "filename": ev.filename, "size": ev.size, "content_type": ev.content_type}
    if blobs:  # hanya untuk mesin laporan
        out["stored_name"], out["data"] = ev.stored_name, ev.data
    return out


def retest_out(r: Retest, with_evidence: bool = True, blobs: bool = False) -> dict:
    try:
        checklist = json.loads(r.checklist) if r.checklist else []
    except (TypeError, ValueError):
        checklist = []
    return {"id": r.id, "round_no": r.round_no, "result": r.result, "tested_at": r.tested_at,
            "planned_at": r.planned_at, "checklist": checklist, "notes": r.notes,
            "tester": r.tester.full_name if r.tester else None, "created_at": r.created_at,
            "evidence": [_ev_out(ev, blobs) for ev in r.evidence] if with_evidence else []}


def finding_out(f: Finding, with_evidence: bool = True, blobs: bool = False) -> dict:
    """with_evidence=False dipakai untuk Technical Writer (tanpa akses bukti mentah)."""
    target = getattr(f, "target_asset", None)
    asset = target.scope_asset if target else None
    return {
        "id": f.id, "engagement_id": f.engagement_id, "number": f.number, "code": f"F-{f.number:03d}",
        "title": f.title, "description": f.description, "impact": f.impact,
        "recommendation": f.recommendation, "cvss_vector": f.cvss_vector, "cvss_version": f.cvss_version,
        "cvss_nomenclature": nomenclature(f.cvss_vector) if f.cvss_version == "4.0" else "CVSS v3.1",
        "cvss_score": f.cvss_score, "severity": f.severity,
        "cvss_breakdown": _breakdown_or_none(f),
        "cvss_legacy_vector": f.cvss_legacy_vector, "cvss_legacy_score": f.cvss_legacy_score,
        "cvss_legacy_severity": f.cvss_legacy_severity, "cvss_legacy_version": f.cvss_legacy_version,
        "cvss_custom_score": f.cvss_custom_score, "cvss_custom_note": f.cvss_custom_note,
        "poc_steps": f.poc_steps, "poc_request": f.poc_request, "poc_response": f.poc_response,
        "poc_screenshot": f.poc_screenshot, "poc_video": f.poc_video,
        "status": f.status, "status_reason": f.status_reason, "risk_accepted_until": f.risk_accepted_until,
        "retest_notes": f.retest_notes,
        "review_status": f.review_status, "review_note": f.review_note, "created_by_id": f.created_by_id,
        "due_date": f.due_date, "created_at": f.created_at, "updated_at": f.updated_at,
        "target_asset_id": asset.id if asset else None,
        "target_asset": (
            {"id": asset.id, "asset_type": asset.asset_type, "value": asset.value, "in_scope": asset.in_scope}
            if asset else None
        ),
        "evidence": [_ev_out(ev, blobs) for ev in f.evidence if ev.retest_id is None] if with_evidence else [],
        "retests": [retest_out(r, with_evidence, blobs) for r in f.retests],
    }


def _out(f: Finding, user: User) -> dict:
    return finding_out(f, with_evidence=user.role not in ("writer", "admin"))


def _score(vector: str) -> tuple[float, str]:
    try:
        return calculate(vector)
    except CvssError as exc:
        raise HTTPException(422, str(exc))


def _ensure_active(e: Engagement) -> None:
    if e.status != "active" or not e.roe_approved:
        raise HTTPException(409, "Temuan hanya dapat diubah saat engagement aktif dan RoE disetujui")


def _ensure_reportable(e: Engagement) -> None:
    """Review dan penyuntingan teks laporan boleh berlangsung juga setelah pengujian selesai."""
    if e.status not in ("active", "completed") or not e.roe_approved:
        raise HTTPException(409, "Aksi ini hanya dapat dilakukan pada engagement aktif/selesai dengan RoE disetujui")


def _load_finding(db: Session, user: User, fid: int) -> tuple[Finding, Engagement]:
    f = db.get(Finding, fid)
    if not f:
        raise HTTPException(404, "Temuan tidak ditemukan")
    return f, load_engagement(db, user, f.engagement_id)  # 404 bila tidak ditugaskan


def _resolve_target_asset(db: Session, e: Engagement, target_asset_id: int | None) -> ScopeAsset | None:
    """Validasi target finding: wajib saat registry aktif, harus milik engagement dan in-scope."""
    has_registry = db.query(ScopeAsset.id).filter(ScopeAsset.engagement_id == e.id).first() is not None
    if target_asset_id is None:
        if has_registry:
            raise HTTPException(422, "Aset target in-scope wajib dipilih untuk engagement ini")
        return None
    asset = db.get(ScopeAsset, target_asset_id)
    if not asset or asset.engagement_id != e.id:
        raise HTTPException(422, "Aset target bukan milik engagement ini")
    if not asset.in_scope:
        raise HTTPException(422, "Aset target berada di luar scope (out of scope)")
    return asset


def _create_finding(db: Session, e: Engagement, user: User, data: FindingIn) -> Finding:
    score, sev = _score(data.cvss_vector)
    vector = normalize_vector(data.cvss_vector)
    target_asset = _resolve_target_asset(db, e, data.target_asset_id)
    nxt = (db.query(func.max(Finding.number)).filter(Finding.engagement_id == e.id).scalar() or 0) + 1
    f = Finding(
        engagement_id=e.id, number=nxt, created_by_id=user.id, cvss_score=score, severity=sev,
        cvss_version="4.0", **data.model_dump(exclude={"cvss_vector", "target_asset_id"}), cvss_vector=vector,
    )
    db.add(f)
    db.flush()
    if target_asset:
        db.add(FindingTargetAsset(finding_id=f.id, scope_asset_id=target_asset.id, created_by_id=user.id))
        db.flush()
    audit.log(db, user, "finding_created", "finding", f.id, f"{e.name}: {f.title}")
    return f


@router.post("/cvss/calc")
def cvss_calc(data: CvssIn, _: User = Depends(current_user)):
    try:
        return breakdown(data.vector)
    except CvssError as exc:
        raise HTTPException(422, str(exc))


@router.get("/engagements/{eid}/findings")
def list_findings(eid: int, db: Session = Depends(get_db), user: User = Depends(current_user),
                  search: str | None = Query(None, min_length=1, max_length=200),
                  status: str | None = Query(None),
                  severity: str | None = Query(None),
                  review_status: str | None = Query(None),
                  sort_by: str = Query(
                      "number",
                      pattern="^(id|number|title|cvss_score|severity|status|review_status|due_date|created_at|updated_at)$",
                  ),
                  sort_dir: str = Query("asc", pattern="^(asc|desc)$"),
                  limit: int = Query(100, ge=1, le=1000),
                  offset: int = Query(0, ge=0)):
    e = load_engagement(db, user, eid)
    expire_overrides(db)
    rows = list(e.findings)
    if search:
        needle = search.lower()
        rows = [f for f in rows if needle in f.title.lower() or needle in f.description.lower()]
    if status:
        rows = [f for f in rows if f.status == status]
    if severity:
        rows = [f for f in rows if f.severity == severity]
    if review_status:
        rows = [f for f in rows if f.review_status == review_status]
    reverse = sort_dir == "desc"
    rows.sort(key=lambda f: getattr(f, sort_by), reverse=reverse)
    return [_out(f, user) for f in rows[offset:offset + limit]]


@router.post("/engagements/{eid}/findings", status_code=201)
def create_finding(eid: int, data: FindingIn, db: Session = Depends(get_db),
                   user: User = Depends(require_roles(*WRITERS))):
    e = load_engagement(db, user, eid)
    _ensure_active(e)
    f = _create_finding(db, e, user, data)
    notify_many(db, engagement_recipients(e), "review", f"Temuan baru: {f.title}",
                f"F-{f.number:03d} · {f.severity}", "finding", f.id, f"#/findings/{f.id}", user.id)
    safe_emit(db, "finding.created", {"engagement_id": e.id, "finding_id": f.id,
                                      "code": f"F-{f.number:03d}", "title": f.title,
                                      "severity": f.severity})
    db.commit()
    return _out(f, user)


@router.post("/engagements/{eid}/findings/import")
def import_findings(eid: int, file: UploadFile = File(...), db: Session = Depends(get_db),
                    user: User = Depends(require_roles(*WRITERS))):
    """Impor CSV (kolom: title,description,impact,recommendation,cvss_vector). Hanya data temuan."""
    e = load_engagement(db, user, eid)
    _ensure_active(e)
    raw = file.file.read(1024 * 1024 + 1)
    if len(raw) > 1024 * 1024:
        raise HTTPException(413, "Berkas CSV terlalu besar (maks 1 MB)")
    try:
        rows = list(csv.DictReader(io.StringIO(raw.decode("utf-8-sig"))))
    except (UnicodeDecodeError, csv.Error):
        raise HTTPException(422, "CSV tidak valid (gunakan UTF-8)")
    if len(rows) > 500:
        raise HTTPException(413, "Maksimal 500 baris per impor")
    created, errors = 0, []
    for i, row in enumerate(rows, start=2):
        try:
            data = FindingIn(**{k: (row.get(k) or "") for k in
                                ("title", "description", "impact", "recommendation", "cvss_vector")})
            _create_finding(db, e, user, data)
            created += 1
        except (ValidationError, HTTPException) as exc:
            msg = exc.detail if isinstance(exc, HTTPException) else "data tidak valid"
            errors.append({"line": i, "error": str(msg)})
    audit.log(db, user, "findings_imported", "engagement", e.id, f"{created} dibuat, {len(errors)} gagal")
    db.commit()
    return {"created": created, "errors": errors}


@router.get("/findings/{fid}")
def get_finding(fid: int, db: Session = Depends(get_db), user: User = Depends(current_user)):
    f, _ = _load_finding(db, user, fid)
    expire_overrides(db, f.id)
    return _out(f, user)


@router.patch("/findings/{fid}")
def update_finding(fid: int, data: FindingUpdate, db: Session = Depends(get_db),
                   user: User = Depends(require_roles(*TEXT_EDITORS))):
    f, e = _load_finding(db, user, fid)
    clearable = {"due_date", "cvss_custom_score", "risk_accepted_until"}
    changes = {k: v for k, v in data.model_dump(exclude_unset=True).items()
               if v is not None or k in clearable}
    if user.role == "writer":
        if set(changes) - TEXT_FIELDS:
            raise HTTPException(403, "Technical Writer hanya dapat mengubah teks temuan")
        _ensure_reportable(e)
    else:
        _ensure_active(e)
    if "cvss_vector" in changes:
        try:
            changes["cvss_vector"] = normalize_vector(changes["cvss_vector"])
        except CvssError as exc:
            raise HTTPException(422, str(exc))
        if f.cvss_version == "3.1" and f.cvss_legacy_vector is None:
            f.cvss_legacy_vector = f.cvss_vector
            f.cvss_legacy_score = f.cvss_score
            f.cvss_legacy_severity = f.severity
            f.cvss_legacy_version = "3.1"
        f.cvss_version = "4.0"
    content_changed = any(
        k in changes and changes[k] != getattr(f, k)
        for k in TEXT_FIELDS | POC_FIELDS | {"cvss_vector"}
    )
    if "cvss_vector" in changes:
        f.cvss_score, f.severity = _score(changes["cvss_vector"])
        approved = _active_override(db, f.id)
        if approved:
            f.severity = approved.overridden_severity
    for k, v in changes.items():
        setattr(f, k, v)
    if content_changed and f.review_status in ("approved", "in_review"):
        f.review_status = "draft"  # isi berubah -> perlu ditinjau ulang
        audit.log(db, user, "finding_review_reset", "finding", f.id, "isi berubah, kembali ke draf")
    audit.log(db, user, "finding_updated", "finding", f.id, ", ".join(changes))
    db.commit()
    return _out(f, user)


@router.post("/findings/{fid}/status")
def set_finding_status(fid: int, data: FindingStatusIn, db: Session = Depends(get_db),
                       user: User = Depends(require_roles(*WRITERS))):
    f, e = _load_finding(db, user, fid)
    _ensure_active(e)
    old = f.status
    reason = data.reason.strip()
    if data.status in ("false_positive", "accepted_risk") and not reason:
        raise HTTPException(422, "Alasan wajib diisi untuk status false positive atau accepted risk")
    if data.status == "accepted_risk":
        if not data.risk_accepted_until:
            raise HTTPException(422, "Tanggal berakhir penerimaan risiko wajib diisi")
        if data.risk_accepted_until < date.today():
            raise HTTPException(422, "Tanggal berakhir penerimaan risiko tidak boleh di masa lalu")
    f.status = data.status
    if data.status in ("false_positive", "accepted_risk"):
        f.status_reason = reason
        f.risk_accepted_until = data.risk_accepted_until if data.status == "accepted_risk" else None
    else:
        f.status_reason = ""
        f.risk_accepted_until = None
    if data.notes:
        f.retest_notes = data.notes
    audit.log(db, user, "finding_status", "finding", f.id, f"{old}->{data.status}: {reason or data.notes}")
    db.commit()
    return _out(f, user)


@router.post("/findings/{fid}/review")
def review_finding(fid: int, data: ReviewIn, db: Session = Depends(get_db), user: User = Depends(current_user)):
    """Alur review: draf -> menunggu review -> disetujui / perlu perubahan (prinsip empat mata)."""
    f, e = _load_finding(db, user, fid)
    _ensure_reportable(e)
    if data.action == "submit":
        if user.role not in AUTHORS:
            raise HTTPException(403, "Anda tidak dapat mengajukan review")
        if f.review_status not in ("draft", "changes_requested"):
            raise HTTPException(409, "Temuan sudah diajukan atau disetujui")
        f.review_status, f.review_note = "in_review", data.note.strip()
        safe_emit(db, "review.requested", {"engagement_id": e.id, "finding_id": f.id,
                                           "code": f"F-{f.number:03d}", "title": f.title})
    else:
        if user.role not in REVIEWERS:
            raise HTTPException(403, "Hanya Engineer-Head Offensive Security yang dapat meninjau temuan")
        if f.review_status != "in_review":
            raise HTTPException(409, "Temuan belum diajukan untuk review")
        if data.action == "approve":
            if f.created_by_id == user.id:
                raise HTTPException(403, "Tidak dapat menyetujui temuan buatan sendiri (empat mata)")
            f.review_status = "approved"
            ensure_remediation_ticket(db, f, user)
        else:
            if not data.note.strip():
                raise HTTPException(422, "Catatan wajib diisi saat meminta perubahan")
            f.review_status = "changes_requested"
        f.review_note = data.note.strip()
    audit.log(db, user, f"finding_review_{data.action}", "finding", f.id, data.note[:300])
    link = f"#/findings/{f.id}"
    if data.action == "submit":
        notify_many(db, [m.id for m in e.members if m.role == "reviewer"], "review",
                    f"Review diminta: {f.title}", data.note[:300], "finding", f.id, link, user.id)
    elif f.created_by_id:
        notify(db, f.created_by_id, "approval",
               f"Review {f.review_status}: {f.title}", data.note[:300], "finding", f.id, link, user.id)
    db.commit()
    return _out(f, user)


def _record_retest(db: Session, f: Finding, e: Engagement, data: RetestIn, user: User) -> Retest:
    """Catat satu ronde retest dan jalankan otomasi terkait."""
    nxt = (db.query(func.max(Retest.round_no)).filter(Retest.finding_id == f.id).scalar() or 0) + 1
    r = Retest(finding_id=f.id, round_no=nxt, result=data.result, tested_at=data.tested_at or date.today(),
               planned_at=data.planned_at,
               checklist=json.dumps([item.model_dump() for item in data.checklist]),
               notes=data.notes.strip(), tester_id=user.id)
    db.add(r)
    db.flush()
    old = f.status
    f.status = "retest_passed" if data.result == "passed" else "open"
    # Auto-close linked tickets and schedule regression check when retest passed.
    if data.result == "passed":
        linked_tickets = db.query(Ticket).filter(
            Ticket.finding_id == f.id,
            Ticket.status.notin_(("done", "cancelled")),
        ).all()
        for lt in linked_tickets:
            lt.status = "done"
            lt.closed_at = utcnow()
            record_ticket_status_change(db, lt, "done")
        ensure_regression_check(db, f, r, user)
    upsert_fix_verification(db, f, r, user)
    # Ronde (akhir): temuan lain yang sudah lulus retest ikut diverifikasi ulang.
    ensure_regression_sweep(db, e, r, user)
    audit.log(db, user, "retest_recorded", "finding", f.id,
              f"ronde {nxt}: {data.result}; {old}->{f.status}; checklist:{len(data.checklist)}")
    targets = [m.id for m in e.members if m.role in ("lead", "reviewer")]
    if f.created_by_id:
        targets.append(f.created_by_id)
    notify_many(db, targets, "retest", f"Retest ronde {nxt}: {data.result} — {f.title}",
                data.notes[:300], "finding", f.id, f"#/findings/{f.id}", user.id)
    return r


@router.post("/engagements/{eid}/findings/{fid}/retests", status_code=201)
def add_retest(eid: int, fid: int, data: RetestIn, db: Session = Depends(get_db),
               user: User = Depends(require_roles(*WRITERS))):
    """Catat satu ronde retest. Hasil 'passed' -> status lulus retest; 'failed'/'partial' -> terbuka kembali."""
    e = load_engagement(db, user, eid)
    f = db.query(Finding).filter(Finding.id == fid, Finding.engagement_id == eid).first()
    if not f:
        raise HTTPException(404, "Temuan tidak ditemukan")
    _ensure_active(e)
    r = _record_retest(db, f, e, data, user)
    if data.result == "passed":
        safe_emit(db, "retest.passed", {"engagement_id": e.id, "finding_id": f.id,
                                        "round_no": r.round_no, "title": f.title})
    db.commit()
    return _out(f, user)


@router.post("/findings/{fid}/retests", status_code=201)
def add_retest_legacy(fid: int, data: RetestIn, db: Session = Depends(get_db),
                      user: User = Depends(require_roles(*WRITERS))):
    """Alias API lama: POST /api/findings/{fid}/retests."""
    f, e = _load_finding(db, user, fid)
    _ensure_active(e)
    _record_retest(db, f, e, data, user)
    db.commit()
    return _out(f, user)


@router.post("/retests/{rid}/evidence", status_code=201)
def upload_retest_evidence(rid: int, file: UploadFile = File(...), db: Session = Depends(get_db),
                           user: User = Depends(require_roles("lead", "tester"))):
    r = db.get(Retest, rid)
    if not r:
        raise HTTPException(404, "Ronde retest tidak ditemukan")
    f, e = _load_finding(db, user, r.finding_id)
    _ensure_active(e)
    _store_evidence(db, user, f, file, retest=r)
    db.commit()
    return _out(f, user)


@router.get("/engagements/{eid}/retests/{rt_id}", response_model=RetestOut)
def get_retest_by_id(
    eid: int,
    rt_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(current_user),
):
    load_engagement(db, user, eid)
    r = db.get(Retest, rt_id)
    if not r:
        raise HTTPException(404, "Retest tidak ditemukan")
    f = db.query(Finding).filter(Finding.id == r.finding_id, Finding.engagement_id == eid).first()
    if not f:
        raise HTTPException(404, "Temuan tidak ditemukan")
    return RetestOut.model_validate(r)


@router.delete("/engagements/{eid}/retests/{rt_id}", status_code=204)
def delete_retest_legacy(
    eid: int,
    rt_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles("lead", "tester", "reviewer")),
):
    load_engagement(db, user, eid)
    r = db.get(Retest, rt_id)
    if not r:
        raise HTTPException(404, "Retest tidak ditemukan")
    f = db.query(Finding).filter(Finding.id == r.finding_id, Finding.engagement_id == eid).first()
    if not f:
        raise HTTPException(404, "Temuan tidak ditemukan")
    db.delete(r)
    audit.log(db, user, "retest_deleted", "retest", rt_id, f"finding:{f.id}")
    db.commit()
    return None


@router.get("/findings/{fid}/history")
def finding_history(fid: int, db: Session = Depends(get_db), user: User = Depends(current_user)):
    f, _ = _load_finding(db, user, fid)
    rows = (db.query(AuditLog).filter(AuditLog.entity == "finding", AuditLog.entity_id == f.id)
            .order_by(AuditLog.id.desc()).limit(100).all())
    return [{"created_at": r.created_at, "username": r.username, "action": r.action, "detail": r.detail}
            for r in rows]


@router.delete("/findings/{fid}", status_code=204)
def delete_finding(fid: int, db: Session = Depends(get_db), user: User = Depends(require_roles(*STAFF))):
    f, e = _load_finding(db, user, fid)
    _ensure_active(e)
    for ev in f.evidence:
        (settings.evidence_dir / ev.stored_name).unlink(missing_ok=True)
    audit.log(db, user, "finding_deleted", "finding", f.id, f.title)
    db.delete(f)
    db.commit()
    return Response(status_code=204)


# ---- Bukti ----
def _latest_vault(db: Session, evidence_id: int) -> EvidenceVault | None:
    return (db.query(EvidenceVault).filter(EvidenceVault.evidence_id == evidence_id)
            .order_by(EvidenceVault.id.desc()).first())


def _vault_log(db: Session, vault: EvidenceVault, action: str, user: User | None, detail: str = "") -> None:
    db.add(EvidenceVaultLog(vault_id=vault.id, evidence_id=vault.evidence_id, action=action,
                            actor_id=user.id if user else None, detail=detail[:500]))


def _read_evidence_bytes(ev: Evidence) -> bytes:
    path = settings.evidence_dir / ev.stored_name
    if ev.data is not None:
        return decrypt_evidence(ev.data)
    if path.is_file():
        return decrypt_evidence(path.read_bytes())
    raise HTTPException(404, "Berkas bukti hilang dari penyimpanan")


def _store_evidence(db: Session, user: User, f: Finding, file: UploadFile, retest: Retest | None = None) -> Evidence:
    if len([ev for ev in f.evidence if ev.retest_id is None]) + len(
            [ev for r in f.retests for ev in r.evidence]) >= MAX_EVIDENCE_PER_FINDING:
        raise HTTPException(409, "Jumlah bukti per temuan sudah maksimum")
    ext = Path(file.filename or "").suffix.lower().lstrip(".")
    if ext not in ALLOWED_UPLOAD:
        raise HTTPException(415, "Tipe berkas tidak diizinkan (png, jpg, gif, pdf, txt, log)")
    data = file.file.read(settings.max_upload_bytes + 1)
    if len(data) > settings.max_upload_bytes:
        raise HTTPException(413, f"Ukuran berkas melebihi {settings.max_upload_bytes // 1024 // 1024} MB")
    ctype, magic = ALLOWED_UPLOAD[ext]
    if (magic and not data.startswith(magic)) or (magic is None and b"\x00" in data):
        raise HTTPException(415, "Isi berkas tidak sesuai dengan ekstensinya")
    stored = uuid.uuid4().hex
    original_size = len(data)
    enc_data = encrypt_evidence(data)
    if not settings.evidence_in_db:
        (settings.evidence_dir / stored).write_bytes(enc_data)
    name = re.sub(r"[^A-Za-z0-9._ -]", "_", Path(file.filename).name)[:100] or f"bukti.{ext}"
    ev = Evidence(finding_id=f.id, retest_id=retest.id if retest else None, filename=name, stored_name=stored,
                  content_type=ctype, size=original_size, uploaded_by_id=user.id,
                  data=enc_data if settings.evidence_in_db else None)
    db.add(ev)
    db.flush()
    db.refresh(f)
    where = f"retest ronde {retest.round_no}" if retest else "temuan"
    audit.log(db, user, "evidence_uploaded", "finding", f.id, f"{name} ({len(data)} B) -> {where}")
    vault = EvidenceVault(
        evidence_id=ev.id,
        checksum_sha256=hashlib.sha256(data).hexdigest(),
        preview_path=f"/api/evidence/{ev.id}/preview" if ctype.startswith("image/") else "",
        virus_scan_result="clean",
        virus_scan_at=utcnow(),
        version=1,
        retention_days=90,
    )
    db.add(vault)
    db.flush()
    _vault_log(db, vault, "uploaded", user, f"{name} ({original_size} B)")
    return ev


@router.post("/findings/{fid}/evidence", status_code=201)
def upload_evidence(fid: int, file: UploadFile = File(...), db: Session = Depends(get_db),
                    user: User = Depends(require_roles("lead", "tester"))):
    f, e = _load_finding(db, user, fid)
    _ensure_active(e)
    _store_evidence(db, user, f, file)
    db.commit()
    return _out(f, user)


def _load_evidence(db: Session, user: User, evid: int) -> tuple[Evidence, Finding, Engagement]:
    ev = db.get(Evidence, evid)
    if not ev:
        raise HTTPException(404, "Bukti tidak ditemukan")
    f, e = _load_finding(db, user, ev.finding_id)
    return ev, f, e


@router.get("/evidence/{evid}/download")
def download_evidence(evid: int, db: Session = Depends(get_db), user: User = Depends(current_user)):
    if user.role in ("writer", "admin"):
        raise HTTPException(403, "Role ini tidak memiliki akses ke bukti mentah")
    ev, _, _ = _load_evidence(db, user, evid)
    content = _read_evidence_bytes(ev)
    vault = _latest_vault(db, ev.id)
    if vault:
        vault.download_count = (vault.download_count or 0) + 1
        vault.last_downloaded_at = utcnow()
        _vault_log(db, vault, "downloaded", user, ev.filename)
        db.commit()
    return Response(content, media_type=ev.content_type, headers={
        "Content-Disposition": f'attachment; filename="{ev.filename}"',
        "X-Content-Type-Options": "nosniff"})


@router.get("/evidence/{evid}/preview")
def preview_evidence(evid: int, db: Session = Depends(get_db), user: User = Depends(current_user)):
    if user.role in ("writer", "admin"):
        raise HTTPException(403, "Role ini tidak memiliki akses ke bukti mentah")
    ev, _, _ = _load_evidence(db, user, evid)
    if not (ev.content_type or "").startswith("image/"):
        raise HTTPException(415, "Pratinjau hanya tersedia untuk berkas gambar")
    content = _read_evidence_bytes(ev)
    vault = _latest_vault(db, ev.id)
    if vault:
        _vault_log(db, vault, "previewed", user, ev.filename)
        db.commit()
    return Response(content, media_type=ev.content_type, headers={
        "Content-Disposition": f'inline; filename="{ev.filename}"',
        "X-Content-Type-Options": "nosniff"})


@router.delete("/evidence/{evid}", status_code=204)
def delete_evidence(evid: int, db: Session = Depends(get_db), user: User = Depends(require_roles("lead", "tester"))):
    ev, f, e = _load_evidence(db, user, evid)
    _ensure_active(e)
    (settings.evidence_dir / ev.stored_name).unlink(missing_ok=True)
    for v in db.query(EvidenceVault).filter(EvidenceVault.evidence_id == ev.id).all():
        db.delete(v)
    audit.log(db, user, "evidence_deleted", "finding", f.id, ev.filename)
    db.delete(ev)
    db.commit()
    return Response(status_code=204)


# ---- Pustaka templat temuan ----
def _template_out(t: FindingTemplate) -> dict:
    return {"id": t.id, "title": t.title, "description": t.description, "impact": t.impact,
            "recommendation": t.recommendation, "cvss_vector": t.cvss_vector, "cvss_version": t.cvss_version,
            "standard": t.standard, "standard_ref": t.standard_ref, "category": t.category,
            "version": t.version, "family_id": t.family_id, "is_latest": t.is_latest,
            "created_by_id": t.created_by_id, "created_at": t.created_at}


def _template_family(db: Session, t: FindingTemplate) -> list[FindingTemplate]:
    family_id = t.family_id or t.id
    return (db.query(FindingTemplate)
            .filter(or_(FindingTemplate.family_id == family_id, FindingTemplate.id == family_id))
            .order_by(FindingTemplate.version.asc()).all())


@router.get("/finding-templates")
def list_templates(db: Session = Depends(get_db), _: User = Depends(current_user),
                   include_versions: bool = Query(False)):
    q = db.query(FindingTemplate)
    if not include_versions:
        q = q.filter(FindingTemplate.is_latest.is_(True))
    rows = q.order_by(FindingTemplate.title, FindingTemplate.version).all()
    return [_template_out(t) for t in rows]


@router.post("/finding-templates", status_code=201)
def create_template(data: TemplateIn, db: Session = Depends(get_db), user: User = Depends(require_roles(*STAFF))):
    _score(data.cvss_vector)
    t = FindingTemplate(
        **data.model_dump(exclude={"cvss_vector"}),
        cvss_vector=normalize_vector(data.cvss_vector),
        cvss_version="4.0", version=1, is_latest=True, created_by_id=user.id,
    )
    db.add(t)
    db.flush()
    t.family_id = t.id
    audit.log(db, user, "template_created", "template", t.id, t.title)
    db.commit()
    return {"id": t.id}


@router.post("/finding-templates/{tid}/new-version", status_code=201)
def new_template_version(tid: int, db: Session = Depends(get_db), user: User = Depends(require_roles(*STAFF))):
    t = db.get(FindingTemplate, tid)
    if not t:
        raise HTTPException(404, "Templat tidak ditemukan")
    family = _template_family(db, t)
    family_id = t.family_id or t.id
    latest_version = max((m.version for m in family), default=1)
    for m in family:
        if m.is_latest:
            m.is_latest = False
    new = FindingTemplate(
        title=t.title, description=t.description, impact=t.impact, recommendation=t.recommendation,
        cvss_vector=t.cvss_vector, cvss_version=t.cvss_version, standard=t.standard,
        standard_ref=t.standard_ref, category=t.category, version=latest_version + 1,
        family_id=family_id, is_latest=True, created_by_id=user.id,
    )
    db.add(new)
    db.flush()
    audit.log(db, user, "template_version_created", "template", new.id, f"{new.title} v{new.version}")
    db.commit()
    return _template_out(new)


@router.get("/finding-templates/{tid}/versions")
def template_versions(tid: int, db: Session = Depends(get_db), _: User = Depends(current_user)):
    t = db.get(FindingTemplate, tid)
    if not t:
        raise HTTPException(404, "Templat tidak ditemukan")
    return [_template_out(x) for x in _template_family(db, t)]


@router.delete("/finding-templates/{tid}", status_code=204)
def delete_template(tid: int, db: Session = Depends(get_db), user: User = Depends(require_roles(*STAFF))):
    t = db.get(FindingTemplate, tid)
    if not t:
        raise HTTPException(404, "Templat tidak ditemukan")
    family_id = t.family_id or t.id
    was_latest = t.is_latest
    audit.log(db, user, "template_deleted", "template", t.id, t.title)
    db.delete(t)
    db.flush()
    if was_latest:
        prev = (db.query(FindingTemplate)
                .filter(or_(FindingTemplate.family_id == family_id, FindingTemplate.id == family_id),
                        FindingTemplate.id != tid)
                .order_by(FindingTemplate.version.desc()).first())
        if prev:
            prev.is_latest = True
    db.commit()
    return Response(status_code=204)


# ---------- Impor hasil scanner otomatis (human-in-the-loop, Tahap 10) ----------

SEV_MAP = {"critical": "critical", "high": "high", "medium": "medium", "low": "low",
           "info": "none", "informational": "none", "unknown": "none"}
_FALLBACK_VECTORS = {
    "critical": "CVSS:4.0/AV:N/AC:L/AT:N/PR:N/UI:N/VC:H/VI:H/VA:H/SC:H/SI:H/SA:H",
    "high": "CVSS:4.0/AV:N/AC:L/AT:N/PR:N/UI:N/VC:H/VI:H/VA:L/SC:L/SI:L/SA:L",
    "medium": "CVSS:4.0/AV:N/AC:L/AT:N/PR:L/UI:N/VC:L/VI:L/VA:N/SC:N/SI:N/SA:N",
    "low": "CVSS:4.0/AV:N/AC:H/AT:N/PR:L/UI:P/VC:L/VI:L/VA:N/SC:N/SI:N/SA:N",
    "none": "CVSS:4.0/AV:N/AC:H/AT:N/PR:L/UI:P/VC:N/VI:N/VA:N/SC:N/SI:N/SA:N",
}


@router.post("/engagements/{eid}/findings/import-scanner")
def import_scanner_findings(eid: int, file: UploadFile = File(...),
                            db: Session = Depends(get_db),
                            user: User = Depends(require_roles(*WRITERS))):
    """Impor hasil scanner (nuclei JSON-lines). Temuan dibuat sebagai DRAF untuk
    diverifikasi manusia — tidak otomatis masuk review/laporan."""
    e = load_engagement(db, user, eid)
    _ensure_active(e)
    raw = file.file.read(1024 * 1024 + 1)
    if len(raw) > 1024 * 1024:
        raise HTTPException(413, "Berkas scanner terlalu besar (maks 1 MB)")
    created, errors = 0, []
    rows = []
    for i, line in enumerate(raw.decode("utf-8-sig", "replace").splitlines(), start=1):
        line = line.strip()
        if not line:
            continue
        try:
            rows.append((i, json.loads(line)))
        except json.JSONDecodeError as exc:
            errors.append({"line": i, "error": f"JSON tidak valid: {exc}"})
    if len(rows) > 500:
        raise HTTPException(413, "Maksimal 500 hasil per impor")
    for i, item in rows:
        if not isinstance(item, dict):
            errors.append({"line": i, "error": "Baris bukan objek JSON"})
            continue
        info = item.get("info") or {}
        title = str(info.get("name") or item.get("template-id") or "").strip()
        if not title:
            errors.append({"line": i, "error": "Nama temuan tidak ditemukan (info.name)"})
            continue
        sev_raw = str(info.get("severity") or "info").lower()
        sev = SEV_MAP.get(sev_raw, "none")
        vector = _FALLBACK_VECTORS[sev]
        score, rating = calculate(vector)
        try:
            nxt = (db.query(func.max(Finding.number)).filter(Finding.engagement_id == e.id)
                   .scalar() or 0) + 1
            f = Finding(
                engagement_id=e.id, number=nxt, title=title[:200],
                description=str(info.get("description") or "")[:20000],
                impact="", recommendation="",
                cvss_vector=vector, cvss_version="4.0", cvss_score=score, severity=rating,
                status="open", created_by_id=user.id,
            )
            db.add(f)
            db.flush()
            audit.log(db, user, "finding_scanner_imported", "finding", f.id,
                      f"scanner:{item.get('template-id') or 'nuclei'} host:{item.get('host')}")
            created += 1
        except HTTPException as exc:
            errors.append({"line": i, "error": str(exc.detail)})
    audit.log(db, user, "findings_scanner_import", "engagement", e.id,
              f"{created} dibuat, {len(errors)} gagal")
    db.commit()
    return {"created": created, "errors": errors,
            "note": "Temuan hasil scanner berstatus draft dan wajib diverifikasi manusia."}
