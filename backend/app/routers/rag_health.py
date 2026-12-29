from datetime import date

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
    Assignment,
    Engagement,
    Finding,
    Milestone,
    Notification,
    Ticket,
    User,
    utcnow,
)
from ..schemas import (
    ExecutiveSummaryOut,
    RAGStatusOut,
    RiskRadarDimension,
    RiskRadarOut,
)

router = APIRouter(prefix="/api/engagements/{eid}/rag", tags=["rag_health"])


def _compute_rag(db: Session, e: Engagement) -> RAGStatusOut:
    """Hitung status RAG (Red/Amber/Green) untuk engagement."""
    today = date.today()
    findings = db.query(Finding).filter(Finding.engagement_id == e.id).all()
    tickets = db.query(Ticket).filter(Ticket.engagement_id == e.id).all()

    overdue_tickets = [t for t in tickets if t.due_date and t.due_date < today and t.status not in ("done", "cancelled")]
    critical_open = [f for f in findings if f.severity == "critical" and f.status == "open"]
    pending_approvals = db.query(Notification).filter(
        Notification.entity_id == e.id, Notification.read_at.is_(None)
    ).count()

    total_findings = len(findings)
    approved_findings = [f for f in findings if f.review_status == "approved"]
    readiness = round((len(approved_findings) / total_findings) * 100) if total_findings else 100

    reasons: list[str] = []
    rag = "green"
    if overdue_tickets or critical_open or pending_approvals > 5 or readiness < 50:
        rag = "red"
        if overdue_tickets:
            reasons.append(f"{len(overdue_tickets)} tiket terlambat")
        if critical_open:
            reasons.append(f"{len(critical_open)} temuan kritis terbuka")
        if pending_approvals > 5:
            reasons.append(f"{pending_approvals} persetujuan tertunda")
        if readiness < 50:
            reasons.append(f"readiness score {readiness}%")
    elif overdue_tickets or critical_open or pending_approvals > 0 or readiness < 80:
        rag = "amber"
        if overdue_tickets:
            reasons.append(f"{len(overdue_tickets)} tiket terlambat")
        if critical_open:
            reasons.append(f"{len(critical_open)} temuan kritis terbuka")
        if pending_approvals > 0:
            reasons.append(f"{pending_approvals} persetujuan tertunda")
        if readiness < 80:
            reasons.append(f"readiness score {readiness}%")

    return RAGStatusOut(
        engagement_id=e.id,
        rag=rag,
        overdue_count=len(overdue_tickets),
        critical_open_count=len(critical_open),
        pending_approvals=pending_approvals,
        readiness_score=readiness,
        reasons=reasons,
    )


@router.get("", response_model=RAGStatusOut)
def get_rag_status(
    eid: int,
    db: Session = Depends(get_db),
    user: User = Depends(current_user),
):
    e = load_engagement(db, user, eid)
    return _compute_rag(db, e)


@router.get("/all", response_model=list[RAGStatusOut])
def get_all_rag_status(
    db: Session = Depends(get_db),
    user: User = Depends(current_user),
):
    rows = accessible_engagements(db, user)
    return [_compute_rag(db, e) for e in rows]


@router.get("/health-score", response_model=dict)
def get_health_score(
    eid: int,
    db: Session = Depends(get_db),
    user: User = Depends(current_user),
):
    """Health Score: kombinasi overdue, temuan kritis, beban tim, persetujuan tertunda."""
    e = load_engagement(db, user, eid)
    rag = _compute_rag(db, e)
    # Health score = 100 - penalty
    penalty = 0
    penalty += rag.overdue_count * 10
    penalty += rag.critical_open_count * 15
    penalty += min(rag.pending_approvals, 10) * 5
    health = max(0, 100 - penalty)
    return {
        "engagement_id": e.id,
        "health_score": health,
        "rag": rag.rag,
        "readiness_score": rag.readiness_score,
        "overdue_count": rag.overdue_count,
        "critical_open_count": rag.critical_open_count,
        "pending_approvals": rag.pending_approvals,
        "reasons": rag.reasons,
    }


class _EngagementSummary:
    pass


@router.get("/executive-summary", response_model=ExecutiveSummaryOut, tags=["executive_summary"])
def get_executive_summary(
    eid: int,
    db: Session = Depends(get_db),
    user: User = Depends(current_user),
):
    """Executive Summary Feed untuk satu engagement."""
    e = load_engagement(db, user, eid)
    findings = db.query(Finding).filter(Finding.engagement_id == e.id).all()
    tickets = db.query(Ticket).filter(Ticket.engagement_id == e.id).all()
    retest_passed = [f for f in findings if f.status == "retest_passed"]
    critical = [f for f in findings if f.severity == "critical"]
    open_findings = [f for f in findings if f.status == "open"]
    today = date.today()
    overdue_tickets = [t for t in tickets if t.due_date and t.due_date < today and t.status not in ("done", "cancelled")]
    pending_approvals = db.query(Notification).filter(
        Notification.entity_id == e.id, Notification.read_at.is_(None)
    ).count()

    rag = _compute_rag(db, e)

    return ExecutiveSummaryOut(
        total_engagements=1,
        active_engagements=1 if e.status == "active" else 0,
        completed_engagements=1 if e.status == "completed" else 0,
        total_findings=len(findings),
        open_findings=len(open_findings),
        critical_findings=len(critical),
        retest_passed_count=len(retest_passed),
        overdue_tickets=len(overdue_tickets),
        pending_approvals=pending_approvals,
        engagements=[rag],
    )


def _level(score: int) -> str:
    if score >= 80:
        return "green"
    if score >= 50:
        return "amber"
    return "red"


@router.get("/risk-radar", response_model=RiskRadarOut)
def get_risk_radar(
    eid: int,
    db: Session = Depends(get_db),
    user: User = Depends(current_user),
):
    """Risk radar lima dimensi: jadwal, kualitas, kesiapan, sumber daya, tata kelola."""
    e = load_engagement(db, user, eid)
    today = date.today()
    rag = _compute_rag(db, e)
    findings = db.query(Finding).filter(Finding.engagement_id == e.id).all()
    milestones = db.query(Milestone).filter(Milestone.engagement_id == e.id).all()
    assignments = db.query(Assignment).filter(Assignment.engagement_id == e.id).all()

    overdue_ms = [m for m in milestones if m.end_date < today and m.status not in ("completed", "cancelled")]
    schedule_score = max(0, 100 - rag.overdue_count * 15 - len(overdue_ms) * 10)
    schedule_detail = f"{rag.overdue_count} tiket terlambat, {len(overdue_ms)} milestone lewat tenggat"

    critical_open = [f for f in findings if f.severity == "critical" and f.status == "open"]
    high_open = [f for f in findings if f.severity == "high" and f.status == "open"]
    quality_score = max(0, 100 - len(critical_open) * 25 - len(high_open) * 10)
    quality_detail = f"{len(critical_open)} temuan kritis dan {len(high_open)} temuan tinggi terbuka"

    readiness_score = rag.readiness_score
    readiness_detail = f"Readiness score {readiness_score}%"

    loads: dict[int, int] = {}
    for a in assignments:
        loads[a.assignee_id] = loads.get(a.assignee_id, 0) + a.capacity_pct
    over = [uid for uid, pct in loads.items() if pct > 100]
    resource_score = max(0, 100 - len(over) * 25)
    resource_detail = f"{len(over)} anggota melebihi kapasitas 100%"

    gov_score = max(0, 100 - rag.pending_approvals * 10)
    gov_detail = f"{rag.pending_approvals} persetujuan tertunda"

    dims = [
        RiskRadarDimension(name="schedule", score=schedule_score, level=_level(schedule_score), detail=schedule_detail),
        RiskRadarDimension(name="quality", score=quality_score, level=_level(quality_score), detail=quality_detail),
        RiskRadarDimension(name="readiness", score=readiness_score, level=_level(readiness_score), detail=readiness_detail),
        RiskRadarDimension(name="resource", score=resource_score, level=_level(resource_score), detail=resource_detail),
        RiskRadarDimension(name="governance", score=gov_score, level=_level(gov_score), detail=gov_detail),
    ]
    overall = round(sum(d.score for d in dims) / len(dims))
    return RiskRadarOut(engagement_id=e.id, overall_score=overall, level=_level(overall), dimensions=dims)
