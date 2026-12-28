"""Tautan unduh laporan final untuk klien tanpa akun."""
from datetime import UTC, datetime, timedelta
import hashlib
import hmac
import re
import secrets

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import Response
from sqlalchemy.orm import Session

from .. import audit
from ..config import settings
from ..database import get_db
from ..deps import load_engagement, require_roles
from ..models import Engagement, ReportApproval, ReportShareLink, User, utcnow
from ..reporting import PdfUnavailable, build_docx, docx_to_pdf
from ..schemas import ReportLinkCreatedOut, ReportLinkDownloadIn, ReportLinkIn, ReportLinkOut
from .engagements import eng_out
from .findings import finding_out
from .reports import _active_template, _report_fingerprint

router = APIRouter(prefix="/api", tags=["report_links"])
DOCX_MIME = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"


def _access_hash(code: str) -> str:
    return hmac.new(settings.secret_key.encode("utf-8"), code.encode("utf-8"), hashlib.sha256).hexdigest()


def _share_url(token: str) -> str:
    return f"/share.html?token={token}"


def _out(link: ReportShareLink) -> ReportLinkOut:
    return ReportLinkOut.model_validate(link).model_copy(update={"share_url": _share_url(link.token)})


def _final_fingerprint(db: Session, e: Engagement, kind: str) -> tuple[str, bool]:
    tpl = _active_template(db, kind)
    fingerprint = _report_fingerprint(e, kind, tpl)
    roles = {row.approver_role for row in db.query(ReportApproval).filter_by(
        engagement_id=e.id, kind=kind, fingerprint=fingerprint
    ).all()}
    return fingerprint, {"lead", "reviewer"}.issubset(roles)


@router.post("/engagements/{eid}/report-links", response_model=ReportLinkCreatedOut, status_code=201)
def create_report_link(
    eid: int,
    data: ReportLinkIn,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles("lead")),
):
    e = load_engagement(db, user, eid)
    fingerprint, approved = _final_fingerprint(db, e, data.report_kind)
    if not approved:
        raise HTTPException(409, "Laporan final harus disetujui Project Manager dan Engineer-Head Offensive Security")
    now = utcnow()
    if data.expires_at is not None:
        expires = data.expires_at
        if expires.tzinfo is not None:
            expires = expires.astimezone(UTC).replace(tzinfo=None)
    else:
        expires = now + timedelta(hours=data.expires_in_hours)
    if expires <= now:
        raise HTTPException(422, "Masa berlaku tautan harus di masa depan")
    code = data.access_code or secrets.token_urlsafe(9)
    if len(code) < 6:
        raise HTTPException(422, "Kode akses minimal 6 karakter")
    link = ReportShareLink(
        engagement_id=e.id,
        report_kind=data.report_kind,
        token=secrets.token_urlsafe(32),
        access_code_hash=_access_hash(code),
        approval_fingerprint=fingerprint,
        expires_at=expires,
        max_downloads=data.max_downloads,
        download_count=0,
        created_by_id=user.id,
    )
    db.add(link)
    db.flush()
    audit.log(db, user, "report_link_created", "report_share_link", link.id,
              f"kind={link.report_kind}; max={link.max_downloads}; expires={expires.isoformat()}")
    db.commit()
    payload = _out(link).model_dump()
    payload["access_code"] = code
    return ReportLinkCreatedOut(**payload)


@router.get("/engagements/{eid}/report-links", response_model=list[ReportLinkOut])
def list_report_links(
    eid: int,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles("lead", "reviewer")),
):
    load_engagement(db, user, eid)
    rows = (
        db.query(ReportShareLink)
        .filter(ReportShareLink.engagement_id == eid)
        .order_by(ReportShareLink.id.desc())
        .all()
    )
    return [_out(link) for link in rows]


@router.delete("/engagements/{eid}/report-links/{lid}", status_code=204)
def revoke_report_link(
    eid: int,
    lid: int,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles("lead")),
):
    load_engagement(db, user, eid)
    link = db.query(ReportShareLink).filter(
        ReportShareLink.id == lid, ReportShareLink.engagement_id == eid
    ).first()
    if not link:
        raise HTTPException(404, "Tautan laporan tidak ditemukan")
    if link.revoked_at is None:
        link.revoked_at = utcnow()
        audit.log(db, user, "report_link_revoked", "report_share_link", link.id, f"kind={link.report_kind}")
        db.commit()
    return None


@router.post("/public/report-links/{token}/download")
def download_report_link(
    token: str,
    data: ReportLinkDownloadIn,
    format: str = Query("docx", pattern="^(docx|pdf)$"),
    db: Session = Depends(get_db),
):
    link = db.query(ReportShareLink).filter(ReportShareLink.token == token).first()
    if not link:
        raise HTTPException(404, "Tautan laporan tidak ditemukan")
    now = utcnow()
    if link.revoked_at is not None:
        raise HTTPException(410, "Tautan laporan sudah dicabut")
    if link.expires_at <= now:
        raise HTTPException(410, "Tautan laporan sudah kedaluwarsa")
    if link.download_count >= link.max_downloads:
        raise HTTPException(410, "Batas jumlah unduhan tautan sudah tercapai")
    if not hmac.compare_digest(link.access_code_hash, _access_hash(data.access_code)):
        raise HTTPException(403, "Kode akses tidak valid")
    e = db.get(Engagement, link.engagement_id)
    if not e:
        raise HTTPException(404, "Engagement tidak ditemukan")
    tpl = _active_template(db, link.report_kind)
    fingerprint = _report_fingerprint(e, link.report_kind, tpl)
    if fingerprint != link.approval_fingerprint:
        raise HTTPException(409, "Laporan final berubah setelah tautan dibuat; minta tautan baru")
    roles = {row.approver_role for row in db.query(ReportApproval).filter_by(
        engagement_id=e.id, kind=link.report_kind, fingerprint=fingerprint
    ).all()}
    if not {"lead", "reviewer"}.issubset(roles):
        raise HTTPException(409, "Persetujuan final laporan tidak lagi berlaku")
    chosen = [f for f in e.findings if f.review_status == "approved"]
    findings = [finding_out(f, with_evidence=True, blobs=True) for f in chosen]
    label = f"v{tpl.version}" if tpl else "bawaan"
    docx = build_docx(
        link.report_kind, eng_out(e), findings, evidence_dir=settings.evidence_dir,
        template_bytes=tpl.data if tpl else None, template_label=label, hidden=0, draft=False,
    )
    if format == "pdf":
        if not settings.enable_pdf:
            raise HTTPException(503, "Ekspor PDF dinonaktifkan di server ini. Gunakan DOCX.")
        try:
            body, mime = docx_to_pdf(docx), "application/pdf"
        except PdfUnavailable as exc:
            raise HTTPException(503, str(exc)) from exc
    else:
        body, mime = docx, DOCX_MIME
    link.download_count += 1
    link.last_downloaded_at = now
    audit.log(db, None, "report_link_downloaded", "report_share_link", link.id,
              f"kind={link.report_kind}; count={link.download_count}/{link.max_downloads}; format={format}")
    db.commit()
    slug = re.sub(r"[^A-Za-z0-9]+", "-", e.name).strip("-")[:40] or f"engagement-{e.id}"
    return Response(body, media_type=mime, headers={
        "Content-Disposition": f'attachment; filename="laporan-final-{link.report_kind}-{slug}.{format}"'
    })
