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
    Ticket,
    User,
    utcnow,
)
from ..schemas import (
    BulkTicketAction,
    BulkTicketResult,
)

router = APIRouter(prefix="/api/engagements/{eid}/tickets/bulk", tags=["bulk_actions"])


@router.post("", response_model=BulkTicketResult)
def bulk_action(
    eid: int,
    data: BulkTicketAction,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles("lead", "reviewer", "tester")),
):
    """Aksi bulk pada multiple tiket: status_change, assign, priority_change, delete."""
    load_engagement(db, user, eid)
    allowed_actions = ("status_change", "assign", "priority_change", "delete")
    if data.action not in allowed_actions:
        raise HTTPException(422, "Aksi tidak valid")

    processed = 0
    failed = 0
    errors: list[str] = []

    for tid in data.ticket_ids:
        t = db.get(Ticket, tid)
        if not t:
            failed += 1
            errors.append(f"Tiket {tid} tidak ditemukan")
            continue
        if t.engagement_id != eid:
            failed += 1
            errors.append(f"Tiket {tid} bukan milik engagement ini")
            continue

        try:
            if data.action == "status_change":
                if not data.status:
                    raise ValueError("Status wajib diisi untuk status_change")
                t.status = data.status
                t.closed_at = utcnow() if data.status in ("done", "cancelled") else None
            elif data.action == "assign":
                if data.assignee_id is not None:
                    from ..models import User as UserModel
                    assignee = db.query(UserModel).filter(UserModel.id == data.assignee_id, UserModel.is_active.is_(True)).first()
                    if not assignee:
                        raise ValueError(f"Assignee {data.assignee_id} tidak valid")
                    t.assignee_id = data.assignee_id
            elif data.action == "priority_change":
                if not data.priority:
                    raise ValueError("Prioritas wajib diisi untuk priority_change")
                t.priority = data.priority
            elif data.action == "delete":
                db.delete(t)
                processed += 1
                continue
            processed += 1
        except Exception as exc:
            failed += 1
            errors.append(f"Tiket {tid}: {str(exc)}")

    audit.log(db, user, "ticket_bulk_action", "ticket", 0, f"{data.action}: {processed} sukses, {failed} gagal")
    db.commit()
    return BulkTicketResult(processed=processed, failed=failed, errors=errors)
