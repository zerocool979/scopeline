from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from ..database import get_db
from ..deps import (
    STAFF,
    accessible_engagements,
    current_user,
)
from ..models import (
    Engagement,
    Finding,
    Notification,
    Ticket,
    User,
)
from .rag_health import _compute_rag
from ..schemas import ExecutiveSummaryOut, RAGStatusOut

router = APIRouter(prefix="/api/executive-summary", tags=["executive_summary"])


@router.get("", response_model=ExecutiveSummaryOut)
def get_global_executive_summary(
    db: Session = Depends(get_db),
    user: User = Depends(current_user),
):
    """Executive Summary Feed real-time untuk lead/admin: satu layar lintas engagement."""
    rows = accessible_engagements(db, user)
    rag_list = [_compute_rag(db, e) for e in rows]

    total_findings = 0
    open_findings = 0
    critical_findings = 0
    retest_passed_count = 0
    overdue_tickets = 0
    pending_approvals = 0

    from datetime import date
    today = date.today()

    for e in rows:
        findings = db.query(Finding).filter(Finding.engagement_id == e.id).all()
        tickets = db.query(Ticket).filter(Ticket.engagement_id == e.id).all()
        total_findings += len(findings)
        open_findings += len([f for f in findings if f.status == "open"])
        critical_findings += len([f for f in findings if f.severity == "critical"])
        retest_passed_count += len([f for f in findings if f.status == "retest_passed"])
        overdue_tickets += len([t for t in tickets if t.due_date and t.due_date < today and t.status not in ("done", "cancelled")])
        pending_approvals += db.query(Notification).filter(
            Notification.entity_id == e.id, Notification.read_at.is_(None)
        ).count()

    return ExecutiveSummaryOut(
        total_engagements=len(rows),
        active_engagements=len([e for e in rows if e.status == "active"]),
        completed_engagements=len([e for e in rows if e.status == "completed"]),
        total_findings=total_findings,
        open_findings=open_findings,
        critical_findings=critical_findings,
        retest_passed_count=retest_passed_count,
        overdue_tickets=overdue_tickets,
        pending_approvals=pending_approvals,
        engagements=rag_list,
    )
