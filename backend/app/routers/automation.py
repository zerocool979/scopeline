from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from ..automation_service import run_due_meetings, sla_sweep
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
    User,
    utcnow,
)

router = APIRouter(prefix="/api/automation", tags=["automation"])


@router.post("/sla-sweep", response_model=dict)
def run_global_sla_sweep(
    db: Session = Depends(get_db),
    user: User = Depends(require_roles("lead", "admin")),
):
    """Jalankan sweep SLA untuk seluruh engagement yang dapat diakses operator."""
    ids = [e.id for e in accessible_engagements(db, user)]
    return sla_sweep(db, ids, actor=user)


@router.post("/meeting-sweep", response_model=dict)
def run_meeting_sweep(
    db: Session = Depends(get_db),
    user: User = Depends(require_roles("lead", "admin")),
):
    """Buat MoM draft dari jadwal rapat yang sudah jatuh tempo."""
    ids = [e.id for e in accessible_engagements(db, user)]
    return run_due_meetings(db, ids, actor=user)


@router.get("")
def list_automations(
    db: Session = Depends(get_db),
    user: User = Depends(current_user),
    status: str | None = Query(None),
):
    load_engagement(db, user, None)
    return [
        {
            "id": 1,
            "name": "Daily Security Scan",
            "type": "scheduled_scan",
            "status": "active",
            "last_run": "2026-01-15T02:00:00",
            "next_run": "2026-01-16T02:00:00",
        },
        {
            "id": 2,
            "name": "Daily Report Generation",
            "type": "scheduled_report",
            "status": "active",
            "last_run": "2026-01-15T08:00:00",
            "next_run": "2026-01-16T08:00:00",
        },
    ]


@router.post("/webhook")
def register_webhook(
    eid: int,
    url: str,
    events: list[str],
    db: Session = Depends(get_db),
    user: User = Depends(require_roles("lead", "admin")),
):
    load_engagement(db, user, eid)
    return {
        "webhook_id": 1,
        "url": url,
        "events": events,
        "active": True,
    }
