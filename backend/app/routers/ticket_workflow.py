from datetime import UTC, datetime
import json

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from .. import audit
from ..automation_service import record_ticket_status_change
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
    TicketWorkflow,
    User,
    utcnow,
)
from ..schemas import (
    TicketWorkflowIn,
    TicketWorkflowOut,
    TicketWorkflowTransition,
    TicketWorkflowUpdate,
)

router = APIRouter(prefix="/api/engagements/{eid}/ticket-workflow", tags=["ticket_workflow"])


def _default_workflows(db: Session, eid: int, user: User):
    """Buat workflow default yang belum ada per transisi."""
    defaults = [
        ("todo", "in_progress", ["lead", "tester", "reviewer"], [], False),
        ("in_progress", "review", ["lead", "tester", "reviewer"], [], False),
        ("review", "done", ["lead", "reviewer"], [], False),
        ("review", "blocked", ["lead", "tester", "reviewer"], ["reason"], True),
        ("blocked", "in_progress", ["lead", "tester", "reviewer"], [], False),
        ("todo", "blocked", ["lead", "reviewer"], ["reason"], True),
        ("blocked", "cancelled", ["lead"], [], False),
        ("in_progress", "cancelled", ["lead"], [], False),
        ("done", "cancelled", ["lead"], [], False),
    ]
    for fs, ts, roles, fields, reason_req in defaults:
        exists = db.query(TicketWorkflow).filter(
            TicketWorkflow.engagement_id == eid,
            TicketWorkflow.from_status == fs,
            TicketWorkflow.to_status == ts,
        ).first()
        if exists:
            continue
        w = TicketWorkflow(
            engagement_id=eid,
            from_status=fs,
            to_status=ts,
            allowed_roles=json.dumps(roles),
            required_fields=json.dumps(fields),
            condition_reason_required=reason_req,
            created_by_id=user.id,
        )
        db.add(w)
    db.flush()


@router.get("", response_model=list[TicketWorkflowOut])
def list_workflows(
    eid: int,
    db: Session = Depends(get_db),
    user: User = Depends(current_user),
    status: str | None = Query(None),
):
    load_engagement(db, user, eid)
    _default_workflows(db, eid, user)
    q = db.query(TicketWorkflow).filter(TicketWorkflow.engagement_id == eid)
    if status:
        q = q.filter(TicketWorkflow.status == status)
    return [TicketWorkflowOut.model_validate(w) for w in q.order_by(TicketWorkflow.from_status.asc(), TicketWorkflow.to_status.asc()).all()]


@router.post("", response_model=TicketWorkflowOut, status_code=201)
def create_workflow(
    eid: int,
    data: TicketWorkflowIn,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles(*STAFF)),
):
    load_engagement(db, user, eid)
    allowed_statuses = ("backlog", "todo", "in_progress", "review", "done", "blocked", "cancelled")
    if data.from_status not in allowed_statuses:
        raise HTTPException(422, "from_status tidak valid")
    if data.to_status not in allowed_statuses:
        raise HTTPException(422, "to_status tidak valid")
    w = TicketWorkflow(
        engagement_id=eid,
        from_status=data.from_status,
        to_status=data.to_status,
        allowed_roles=data.allowed_roles,
        required_fields=data.required_fields,
        condition_reason_required=data.condition_reason_required,
        created_by_id=user.id,
    )
    db.add(w)
    db.flush()
    audit.log(db, user, "ticket_workflow_created", "ticket_workflow", w.id, f"{data.from_status}->{data.to_status}")
    db.commit()
    return TicketWorkflowOut.model_validate(w)


@router.patch("/{wid}", response_model=TicketWorkflowOut)
def update_workflow(
    eid: int,
    wid: int,
    data: TicketWorkflowUpdate,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles(*STAFF)),
):
    load_engagement(db, user, eid)
    w = db.get(TicketWorkflow, wid)
    if not w or w.engagement_id != eid:
        raise HTTPException(404, "Workflow tidak ditemukan")
    changes = data.model_dump(exclude_unset=True)
    for field, value in changes.items():
        if value is not None:
            setattr(w, field, value)
    audit.log(db, user, "ticket_workflow_updated", "ticket_workflow", wid, ", ".join(changes))
    db.commit()
    return TicketWorkflowOut.model_validate(w)


@router.delete("/{wid}", status_code=204)
def delete_workflow(eid: int, wid: int, db: Session = Depends(get_db), user: User = Depends(require_roles(*STAFF))):
    load_engagement(db, user, eid)
    w = db.get(TicketWorkflow, wid)
    if not w or w.engagement_id != eid:
        raise HTTPException(404, "Workflow tidak ditemukan")
    db.delete(w)
    audit.log(db, user, "ticket_workflow_deleted", "ticket_workflow", wid, "")
    db.commit()
    return None


@router.post("/tickets/{tid}/transition", response_model=TicketWorkflowOut)
def transition_ticket_status(
    eid: int,
    tid: int,
    data: TicketWorkflowTransition,
    db: Session = Depends(get_db),
    user: User = Depends(current_user),
):
    """Transisi status tiket dengan validasi workflow engine (guard per role + required fields)."""
    load_engagement(db, user, eid)
    _default_workflows(db, eid, user)
    t = db.get(Ticket, tid)
    if not t or t.engagement_id != eid:
        raise HTTPException(404, "Tiket tidak ditemukan")

    # Cari workflow yang cocok
    w = (
        db.query(TicketWorkflow)
        .filter(
            TicketWorkflow.engagement_id == eid,
            TicketWorkflow.from_status == t.status,
            TicketWorkflow.to_status == data.to_status,
            TicketWorkflow.status == "active",
        )
        .first()
    )
    if not w:
        raise HTTPException(409, f"Transisi {t.status} -> {data.to_status} tidak diizinkan oleh workflow")

    # Cek role guard
    allowed_roles = json.loads(w.allowed_roles) if w.allowed_roles else []
    if allowed_roles and user.role not in allowed_roles:
        raise HTTPException(403, f"Role {user.role} tidak diizinkan untuk transisi ini")

    # Cek required fields
    required_fields = json.loads(w.required_fields) if w.required_fields else []
    if "reason" in required_fields and not data.reason.strip():
        raise HTTPException(422, "Alasan wajib diisi untuk transisi ini")
    if w.condition_reason_required and data.to_status == "blocked" and not data.reason.strip():
        raise HTTPException(422, "Alasan wajib diisi saat menetapkan status blocked")

    old_status = t.status
    t.status = data.to_status
    t.closed_at = datetime.now(UTC).replace(tzinfo=None) if data.to_status in ("done", "cancelled") else None
    record_ticket_status_change(db, t, data.to_status)

    audit.log(db, user, "ticket_workflow_transition", "ticket", tid, f"{old_status}->{data.to_status}: {data.reason}")
    db.commit()
    return TicketWorkflowOut.model_validate(w)
