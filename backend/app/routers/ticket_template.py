from datetime import UTC, datetime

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
    TicketTemplate,
    User,
    utcnow,
)
from ..schemas import (
    TicketCreateFromTemplate,
    TicketTemplateIn,
    TicketTemplateOut,
    TicketTemplateUpdate,
)

router = APIRouter(prefix="/api/engagements/{eid}/ticket-templates", tags=["ticket_templates"])


@router.get("", response_model=list[TicketTemplateOut])
def list_ticket_templates(
    eid: int,
    db: Session = Depends(get_db),
    user: User = Depends(current_user),
    status: str | None = Query(None),
    is_recurring: bool | None = Query(None),
):
    load_engagement(db, user, eid)
    q = db.query(TicketTemplate).filter(TicketTemplate.engagement_id == eid)
    if status:
        q = q.filter(TicketTemplate.status == status)
    if is_recurring is not None:
        q = q.filter(TicketTemplate.is_recurring == is_recurring)
    return [TicketTemplateOut.model_validate(t) for t in q.order_by(TicketTemplate.name.asc()).all()]


@router.post("", response_model=TicketTemplateOut, status_code=201)
def create_ticket_template(
    eid: int,
    data: TicketTemplateIn,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles(*STAFF)),
):
    load_engagement(db, user, eid)
    allowed_types = ("task", "blocker", "change_request", "evidence_request", "infra", "client_query")
    allowed_priorities = ("low", "medium", "high", "urgent")
    if data.type not in allowed_types:
        raise HTTPException(422, "Jenis tiket tidak valid")
    if data.priority not in allowed_priorities:
        raise HTTPException(422, "Prioritas tidak valid")
    t = TicketTemplate(
        engagement_id=eid,
        name=data.name,
        description=data.description,
        type=data.type,
        priority=data.priority,
        labels=data.labels,
        is_recurring=data.is_recurring,
        recurring_cron=data.recurring_cron,
        created_by_id=user.id,
    )
    db.add(t)
    db.flush()
    audit.log(db, user, "ticket_template_created", "ticket_template", t.id, data.name)
    db.commit()
    return TicketTemplateOut.model_validate(t)


@router.get("/{tid}", response_model=TicketTemplateOut)
def get_ticket_template(eid: int, tid: int, db: Session = Depends(get_db), user: User = Depends(current_user)):
    load_engagement(db, user, eid)
    t = db.get(TicketTemplate, tid)
    if not t or t.engagement_id != eid:
        raise HTTPException(404, "Templat tiket tidak ditemukan")
    return TicketTemplateOut.model_validate(t)


@router.patch("/{tid}", response_model=TicketTemplateOut)
def update_ticket_template(
    eid: int,
    tid: int,
    data: TicketTemplateUpdate,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles(*STAFF)),
):
    load_engagement(db, user, eid)
    t = db.get(TicketTemplate, tid)
    if not t or t.engagement_id != eid:
        raise HTTPException(404, "Templat tiket tidak ditemukan")
    changes = data.model_dump(exclude_unset=True)
    for field, value in changes.items():
        if value is not None:
            setattr(t, field, value)
    audit.log(db, user, "ticket_template_updated", "ticket_template", tid, ", ".join(changes))
    db.commit()
    return TicketTemplateOut.model_validate(t)


@router.delete("/{tid}", status_code=204)
def delete_ticket_template(eid: int, tid: int, db: Session = Depends(get_db), user: User = Depends(require_roles(*STAFF))):
    load_engagement(db, user, eid)
    t = db.get(TicketTemplate, tid)
    if not t or t.engagement_id != eid:
        raise HTTPException(404, "Templat tiket tidak ditemukan")
    db.delete(t)
    audit.log(db, user, "ticket_template_deleted", "ticket_template", tid, "")
    db.commit()
    return None


@router.post("/{tid}/instantiate", status_code=201)
def instantiate_template(
    eid: int,
    tid: int,
    data: TicketCreateFromTemplate,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles("lead", "tester", "reviewer")),
):
    """Buat tiket baru dari templat."""
    load_engagement(db, user, eid)
    t = db.get(TicketTemplate, tid)
    if not t or t.engagement_id != eid:
        raise HTTPException(404, "Templat tiket tidak ditemukan")
    if t.status != "active":
        raise HTTPException(409, "Templat tidak aktif")

    from sqlalchemy import func
    nxt = (db.query(func.max(Ticket.number)).filter(Ticket.engagement_id == eid).scalar() or 0) + 1
    ticket = Ticket(
        engagement_id=eid,
        number=nxt,
        title=data.title,
        description=data.description or t.description,
        type=t.type,
        priority=t.priority,
        status="todo",
        reporter_id=user.id,
        assignee_id=data.assignee_id,
        due_date=data.due_date,
        labels=t.labels,
    )
    db.add(ticket)
    db.flush()
    t.last_generated_at = datetime.now(UTC).replace(tzinfo=None)
    audit.log(db, user, "ticket_from_template", "ticket", ticket.id, f"dari template {t.name}")
    db.commit()

    from ..routers.collab import _ticket_out
    return _ticket_out(ticket)
