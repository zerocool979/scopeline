"""Tahap 9 (Fase 5): Portal klien nyata.

- Manajemen token portal oleh PM: create/list/revoke (engagement-scoped).
- Akses publik tanpa akun via token: ringkasan engagement, temuan approved,
  progres retest, MoM terpublikasi, laporan final terpublikasi (checksum).
- Acknowledgement & risk acceptance klien per temuan (fix_planned/accept_risk).
- Ticket submission klien masuk ke inbox tim (Ticket tipe client_query).
- Guest reviewer: token dibatasi hanya ke temuan yang ditugaskan.
"""
import hashlib
import json
import secrets
from datetime import timedelta

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from .. import audit
from ..database import get_db
from ..deps import current_user, load_engagement, require_roles
from ..models import (
    ClientPortalToken,
    ClientSubmission,
    Engagement,
    Finding,
    FindingAcknowledgment,
    MoM,
    PublishedReport,
    Retest,
    Ticket,
    User,
    utcnow,
)
from ..notifications import notify_many
from ..webhook_service import safe_emit
from ..schemas import (
    PortalAckIn,
    PortalSubmissionIn,
    PortalTokenCreate,
    PortalTokenOut,
)
from .reports import report_checksum

router = APIRouter(prefix="/api", tags=["client_portal"])

ACK_DECISIONS = ("fix_planned", "accept_risk")
SUBMISSION_KINDS = ("question", "clarification", "retest_request")
PORTAL_ROLES = ("lead", "reviewer")


def _hash_token(raw: str) -> str:
    return hashlib.sha256(raw.encode()).hexdigest()


def _scope_ids(token: ClientPortalToken) -> set[int]:
    try:
        data = json.loads(token.scope_findings) if token.scope_findings else []
    except (TypeError, ValueError):
        data = []
    return {int(x) for x in data if str(x).isdigit()}


def _load_valid_token(db: Session, token_raw: str) -> ClientPortalToken:
    row = db.query(ClientPortalToken).filter(
        ClientPortalToken.token_hash == _hash_token(token_raw)).first()
    if not row or row.revoked_at is not None:
        raise HTTPException(404, "Token portal tidak ditemukan")
    if row.expires_at is not None and row.expires_at <= utcnow():
        raise HTTPException(410, "Token portal sudah kedaluwarsa")
    return row


def _finding_public(f: Finding, acks: list[FindingAcknowledgment]) -> dict:
    return {
        "id": f.id, "code": f"F-{f.number:03d}", "title": f.title,
        "description": f.description, "impact": f.impact, "recommendation": f.recommendation,
        "severity": f.severity, "cvss_score": f.cvss_score, "status": f.status,
        "due_date": f.due_date.isoformat() if f.due_date else None,
        "retests": [{"round_no": r.round_no, "result": r.result,
                     "tested_at": r.tested_at.isoformat()} for r in f.retests],
        "acknowledgments": [{
            "decision": a.decision, "note": a.note, "client_name": a.client_name,
            "valid_until": a.valid_until.isoformat() if a.valid_until else None,
            "acknowledged_at": a.acknowledged_at.isoformat(),
        } for a in acks if a.finding_id == f.id],
    }


# ---------- Manajemen token (PM/Head) ----------

@router.post("/engagements/{eid}/portal-tokens", response_model=PortalTokenOut, status_code=201)
def create_portal_token(eid: int, data: PortalTokenCreate, db: Session = Depends(get_db),
                        user: User = Depends(require_roles(*PORTAL_ROLES))):
    e = load_engagement(db, user, eid)
    raw = secrets.token_urlsafe(24)
    expires = None
    if data.expires_in_days:
        expires = utcnow() + timedelta(days=data.expires_in_days)
    scope = ""
    if data.kind == "guest_reviewer":
        ids = []
        for fid in data.finding_ids or []:
            f = db.get(Finding, fid)
            if not f or f.engagement_id != eid:
                raise HTTPException(404, f"Finding {fid} tidak ditemukan pada engagement ini")
            ids.append(fid)
        scope = json.dumps(sorted(set(ids)))
    t = ClientPortalToken(
        engagement_id=e.id, token_hash=_hash_token(raw), label=data.label.strip()[:120],
        kind=data.kind, scope_findings=scope, created_by_id=user.id, expires_at=expires,
    )
    db.add(t)
    db.flush()
    audit.log(db, user, "portal_token_created", "client_portal_token", t.id,
              f"{t.kind} label:{t.label}")
    db.commit()
    out = PortalTokenOut.model_validate(t)
    out.token = raw  # plaintext hanya dikembalikan sekali saat pembuatan
    return out


@router.get("/engagements/{eid}/portal-tokens", response_model=list[PortalTokenOut])
def list_portal_tokens(eid: int, db: Session = Depends(get_db),
                       user: User = Depends(require_roles(*PORTAL_ROLES))):
    load_engagement(db, user, eid)
    rows = (db.query(ClientPortalToken).filter(ClientPortalToken.engagement_id == eid)
            .order_by(ClientPortalToken.id.desc()).all())
    return [PortalTokenOut.model_validate(r) for r in rows]


@router.delete("/engagements/{eid}/portal-tokens/{tid}", status_code=204)
def revoke_portal_token(eid: int, tid: int, db: Session = Depends(get_db),
                        user: User = Depends(require_roles(*PORTAL_ROLES))):
    load_engagement(db, user, eid)
    t = db.query(ClientPortalToken).filter(
        ClientPortalToken.id == tid, ClientPortalToken.engagement_id == eid).first()
    if not t:
        raise HTTPException(404, "Token portal tidak ditemukan")
    if t.revoked_at is None:
        t.revoked_at = utcnow()
        audit.log(db, user, "portal_token_revoked", "client_portal_token", t.id, "")
        db.commit()
    return None


# ---------- Akses publik tanpa akun ----------

def _portal_context(db: Session, token_raw: str) -> tuple[ClientPortalToken, Engagement, list[Finding]]:
    t = _load_valid_token(db, token_raw)
    t.last_used_at = utcnow()
    e = db.get(Engagement, t.engagement_id)
    if not e:
        raise HTTPException(404, "Engagement tidak ditemukan")
    findings = [f for f in e.findings if f.review_status == "approved"]
    if t.kind == "guest_reviewer":
        allowed = _scope_ids(t)
        findings = [f for f in findings if f.id in allowed]
    db.commit()
    return t, e, findings


@router.get("/client-portal/{token}/overview")
def portal_overview(token: str, db: Session = Depends(get_db)):
    t, e, findings = _portal_context(db, token)
    acks = (db.query(FindingAcknowledgment)
            .filter(FindingAcknowledgment.finding_id.in_([f.id for f in findings] or [0]))
            .all())
    published = (db.query(PublishedReport)
                 .filter(PublishedReport.engagement_id == e.id)
                 .order_by(PublishedReport.published_at.desc()).all())
    moms = (db.query(MoM).filter(MoM.engagement_id == e.id, MoM.status == "published")
            .order_by(MoM.date.desc()).all())
    passed = sum(1 for f in findings if f.status == "retest_passed")
    return {
        "engagement": {
            "id": e.id, "name": e.name, "client": e.client, "status": e.status,
            "start_date": e.start_date.isoformat(), "end_date": e.end_date.isoformat(),
            "brand_name": e.brand_name, "brand_color": e.brand_color, "brand_logo": e.brand_logo,
        },
        "token_kind": t.kind,
        "summary": {
            "findings_total": len(findings),
            "retest_passed": passed,
            "retest_pending": len(findings) - passed,
        },
        "findings": [_finding_public(f, acks) for f in findings],
        "published_reports": [{
            "kind": p.kind, "checksum_sha256": p.checksum_sha256,
            "published_at": p.published_at.isoformat(),
        } for p in published],
        "moms": [{"id": m.id, "title": m.title, "date": m.date.isoformat(), "status": m.status}
                 for m in moms],
    }


@router.get("/client-portal/{token}/findings/{fid}")
def portal_finding(token: str, fid: int, db: Session = Depends(get_db)):
    t, e, findings = _portal_context(db, token)
    f = next((x for x in findings if x.id == fid), None)
    if not f:
        raise HTTPException(404, "Temuan tidak tersedia pada portal ini")
    acks = db.query(FindingAcknowledgment).filter(FindingAcknowledgment.finding_id == fid).all()
    return _finding_public(f, acks)


@router.post("/client-portal/{token}/findings/{fid}/acknowledge", status_code=201)
def portal_acknowledge(token: str, fid: int, data: PortalAckIn,
                       db: Session = Depends(get_db)):
    t, e, findings = _portal_context(db, token)
    f = next((x for x in findings if x.id == fid), None)
    if not f:
        raise HTTPException(404, "Temuan tidak tersedia pada portal ini")
    if data.decision == "accept_risk" and not data.valid_until:
        raise HTTPException(422, "Tanggal berakhir penerimaan risiko wajib diisi")
    a = FindingAcknowledgment(
        finding_id=f.id, portal_token_id=t.id, decision=data.decision,
        note=(data.note or "").strip()[:10000], client_name=(data.client_name or "").strip()[:120],
        valid_until=data.valid_until,
        source_hash=hashlib.sha256(f"{f.id}|{f.title}|{f.cvss_score}".encode()).hexdigest(),
        acknowledged_at=utcnow(),
    )
    db.add(a)
    db.flush()
    audit.log(db, None, "client_acknowledgment", "finding", f.id,
              f"portal:{t.id} {data.decision} oleh {a.client_name or 'klien'}")
    targets = [m.id for m in e.members if m.role in ("lead", "reviewer")]
    notify_many(db, targets, "approval", f"Klien mengakui temuan F-{f.number:03d}",
                f"Keputusan: {data.decision}", "finding", f.id, f"#/findings/{f.id}")
    safe_emit(db, "client.acknowledged", {"engagement_id": e.id, "finding_id": f.id,
                                          "decision": data.decision})
    db.commit()
    return {"finding_id": f.id, "decision": data.decision, "acknowledged_at": a.acknowledged_at.isoformat()}


@router.post("/client-portal/{token}/submissions", status_code=201)
def portal_submission(token: str, data: PortalSubmissionIn, db: Session = Depends(get_db)):
    t, e, _ = _portal_context(db, token)
    sub = ClientSubmission(
        engagement_id=e.id, portal_token_id=t.id,
        title=data.title.strip()[:200], body=(data.body or "").strip()[:20000],
        kind=data.kind, status="open",
    )
    db.add(sub)
    db.flush()
    ticket = Ticket(
        engagement_id=e.id,
        number=(db.query(Ticket).filter(Ticket.engagement_id == e.id)
                .order_by(Ticket.number.desc()).first().number + 1
                if db.query(Ticket).filter(Ticket.engagement_id == e.id).first() else 1),
        title=f"[Klien] {sub.title}"[:200],
        description=sub.body,
        type="client_query", priority="medium", status="todo",
        reporter_id=None, assignee_id=None,
    )
    db.add(ticket)
    db.flush()
    sub.ticket_id = ticket.id
    audit.log(db, None, "client_submission", "client_submission", sub.id,
              f"portal:{t.id} kind:{sub.kind} -> ticket:{ticket.id}")
    targets = [m.id for m in e.members if m.role in ("lead", "reviewer")]
    notify_many(db, targets, "system", f"Kiriman klien: {sub.title}",
                f"Jenis: {sub.kind}", "ticket", ticket.id, f"#/tickets/{ticket.id}")
    safe_emit(db, "client.submitted", {"engagement_id": e.id, "submission_id": sub.id,
                                       "ticket_id": ticket.id, "kind": sub.kind})
    db.commit()
    return {"submission_id": sub.id, "ticket_id": ticket.id, "status": sub.status}


@router.get("/engagements/{eid}/submissions")
def list_submissions(eid: int, db: Session = Depends(get_db),
                     user: User = Depends(current_user)):
    load_engagement(db, user, eid)
    rows = (db.query(ClientSubmission).filter(ClientSubmission.engagement_id == eid)
            .order_by(ClientSubmission.id.desc()).all())
    return [{
        "id": s.id, "title": s.title, "body": s.body, "kind": s.kind, "status": s.status,
        "ticket_id": s.ticket_id, "created_at": s.created_at.isoformat(),
    } for s in rows]


@router.patch("/engagements/{eid}/submissions/{sid}")
def update_submission(eid: int, sid: int, data: dict, db: Session = Depends(get_db),
                      user: User = Depends(require_roles(*PORTAL_ROLES))):
    load_engagement(db, user, eid)
    s = db.query(ClientSubmission).filter(
        ClientSubmission.id == sid, ClientSubmission.engagement_id == eid).first()
    if not s:
        raise HTTPException(404, "Kiriman klien tidak ditemukan")
    status = (data or {}).get("status")
    if status not in ("open", "in_progress", "resolved"):
        raise HTTPException(422, "Status tidak valid")
    s.status = status
    audit.log(db, user, "client_submission_updated", "client_submission", s.id, f"status:{status}")
    db.commit()
    return {"id": s.id, "status": s.status}


# Kompatibilitas rute lama (stub dihapus): overview memerlukan token portal
@router.get("/client-portal-legacy")
def client_portal_legacy():
    raise HTTPException(410, "Gunakan /api/client-portal/{token}/overview")
