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
    Finding,
    FixVerificationMatrix,
    RemediationRound,
    RemediationTicket,
    Retest,
    User,
    utcnow,
)
from ..schemas import (
    FixVerificationMatrixIn,
    FixVerificationMatrixOut,
    FixVerificationMatrixUpdate,
    RemediationRoundIn,
    RemediationRoundOut,
    RemediationTicketIn,
    RemediationTicketOut,
    RemediationTicketUpdate,
)

router = APIRouter(prefix="/api/engagements/{eid}/remediation-tickets", tags=["remediation_tickets"])


@router.get("", response_model=list[RemediationTicketOut])
def list_remediation_tickets(
    eid: int,
    db: Session = Depends(get_db),
    user: User = Depends(current_user),
    status: str | None = Query(None),
):
    load_engagement(db, user, eid)
    q = db.query(RemediationTicket).filter(RemediationTicket.engagement_id == eid)
    if status:
        q = q.filter(RemediationTicket.status == status)
    return [RemediationTicketOut.model_validate(r) for r in q.order_by(RemediationTicket.created_at.desc()).all()]


@router.post("", response_model=RemediationTicketOut, status_code=201)
def create_remediation_ticket(
    eid: int,
    data: RemediationTicketIn,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles("lead", "tester", "reviewer")),
):
    e = load_engagement(db, user, eid)
    f = db.query(Finding).filter(Finding.id == data.finding_id, Finding.engagement_id == eid).first()
    if not f:
        raise HTTPException(404, "Finding tidak ditemukan")
    rt = RemediationTicket(
        engagement_id=e.id,
        finding_id=data.finding_id,
        title=data.title,
        description=data.description,
        status=data.status,
        assignee_id=data.assignee_id,
        due_date=data.due_date,
    )
    db.add(rt)
    db.flush()
    audit.log(db, user, "remediation_ticket_created", "remediation_ticket", rt.id, data.title)
    db.commit()
    return RemediationTicketOut.model_validate(rt)


@router.get("/{rt_id}", response_model=RemediationTicketOut)
def get_remediation_ticket(
    eid: int,
    rt_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(current_user),
):
    load_engagement(db, user, eid)
    rt = db.query(RemediationTicket).filter(RemediationTicket.id == rt_id, RemediationTicket.engagement_id == eid).first()
    if not rt:
        raise HTTPException(404, "Remediation ticket tidak ditemukan")
    return RemediationTicketOut.model_validate(rt)


@router.patch("/{rt_id}", response_model=RemediationTicketOut)
def update_remediation_ticket(
    eid: int,
    rt_id: int,
    data: RemediationTicketUpdate,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles("lead", "tester", "reviewer")),
):
    load_engagement(db, user, eid)
    rt = db.query(RemediationTicket).filter(RemediationTicket.id == rt_id, RemediationTicket.engagement_id == eid).first()
    if not rt:
        raise HTTPException(404, "Remediation ticket tidak ditemukan")
    changes = data.model_dump(exclude_unset=True)
    for field, value in changes.items():
        if value is not None:
            setattr(rt, field, value)
    audit.log(db, user, "remediation_ticket_updated", "remediation_ticket", rt_id, ", ".join(changes))
    db.commit()
    return RemediationTicketOut.model_validate(rt)


@router.delete("/{rt_id}", status_code=204)
def delete_remediation_ticket(
    eid: int,
    rt_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles("lead", "reviewer")),
):
    load_engagement(db, user, eid)
    rt = db.query(RemediationTicket).filter(RemediationTicket.id == rt_id, RemediationTicket.engagement_id == eid).first()
    if not rt:
        raise HTTPException(404, "Remediation ticket tidak ditemukan")
    db.delete(rt)
    audit.log(db, user, "remediation_ticket_deleted", "remediation_ticket", rt_id, "")
    db.commit()
    return None


@router.post("/{rt_id}/rounds", response_model=RemediationRoundOut, status_code=201)
def create_remediation_round(
    eid: int,
    rt_id: int,
    data: RemediationRoundIn,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles("lead", "tester", "reviewer")),
):
    load_engagement(db, user, eid)
    rt = db.query(RemediationTicket).filter(RemediationTicket.id == rt_id, RemediationTicket.engagement_id == eid).first()
    if not rt:
        raise HTTPException(404, "Remediation ticket tidak ditemukan")
    r = RemediationRound(
        remediation_ticket_id=rt_id,
        round_no=data.round_no,
        status=data.status,
        tester_id=data.tester_id,
        scheduled_at=datetime.fromisoformat(data.scheduled_at) if data.scheduled_at else None,
        tested_at=datetime.fromisoformat(data.tested_at) if data.tested_at else None,
        notes=data.notes,
    )
    db.add(r)
    db.flush()
    audit.log(db, user, "remediation_round_created", "remediation_round", r.id, f"round {data.round_no}")
    db.commit()
    return RemediationRoundOut.model_validate(r)


@router.get("/{rt_id}/rounds", response_model=list[RemediationRoundOut])
def list_remediation_rounds(
    eid: int,
    rt_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(current_user),
):
    load_engagement(db, user, eid)
    rt = db.query(RemediationTicket).filter(RemediationTicket.id == rt_id, RemediationTicket.engagement_id == eid).first()
    if not rt:
        raise HTTPException(404, "Remediation ticket tidak ditemukan")
    rounds = db.query(RemediationRound).filter(RemediationRound.remediation_ticket_id == rt_id).order_by(RemediationRound.round_no.asc()).all()
    return [RemediationRoundOut.model_validate(r) for r in rounds]
