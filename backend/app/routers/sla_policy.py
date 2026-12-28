from datetime import UTC, datetime, timedelta

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from .. import audit
from ..automation_service import sla_sweep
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
    SLAPolicy,
    Ticket,
    TicketSLA,
    User,
    utcnow,
)
from ..schemas import (
    SLAPolicyIn,
    SLAPolicyOut,
    SLAPolicyUpdate,
    TicketSLAOut,
)

router = APIRouter(prefix="/api/engagements/{eid}/sla-policies", tags=["sla_policies"])


def _default_sla_policies(db: Session, eid: int, user: User):
    """Buat SLA policy default jika belum ada."""
    existing = db.query(SLAPolicy).filter(SLAPolicy.engagement_id == eid).count()
    if existing > 0:
        return
    defaults = [
        ("task", "low", 48, 168, "notify", "lead"),
        ("task", "medium", 24, 72, "notify", "lead"),
        ("task", "high", 8, 24, "escalate", "lead"),
        ("task", "urgent", 4, 8, "escalate", "lead"),
        ("blocker", "low", 24, 72, "notify", "lead"),
        ("blocker", "medium", 12, 36, "escalate", "lead"),
        ("blocker", "high", 4, 12, "escalate", "lead"),
        ("blocker", "urgent", 1, 4, "escalate", "lead"),
        ("change_request", "low", 72, 240, "notify", "lead"),
        ("change_request", "medium", 48, 120, "notify", "lead"),
        ("change_request", "high", 24, 48, "escalate", "lead"),
        ("evidence_request", "low", 48, 168, "notify", "lead"),
        ("evidence_request", "medium", 24, 72, "notify", "lead"),
        ("infra", "low", 24, 72, "notify", "lead"),
        ("infra", "medium", 8, 24, "escalate", "lead"),
        ("client_query", "low", 24, 72, "notify", "lead"),
        ("client_query", "medium", 8, 24, "notify", "lead"),
    ]
    for ttype, prio, resp, resolve, action, escalate in defaults:
        p = SLAPolicy(
            engagement_id=eid,
            ticket_type=ttype,
            priority=prio,
            response_hours=resp,
            resolve_hours=resolve,
            breach_action=action,
            escalate_to_role=escalate,
        )
        db.add(p)
    db.flush()


@router.get("", response_model=list[SLAPolicyOut])
def list_sla_policies(
    eid: int,
    db: Session = Depends(get_db),
    user: User = Depends(current_user),
    ticket_type: str | None = Query(None),
    priority: str | None = Query(None),
    is_active: bool | None = Query(None),
):
    load_engagement(db, user, eid)
    _default_sla_policies(db, eid, user)
    q = db.query(SLAPolicy).filter(SLAPolicy.engagement_id == eid)
    if ticket_type:
        q = q.filter(SLAPolicy.ticket_type == ticket_type)
    if priority:
        q = q.filter(SLAPolicy.priority == priority)
    if is_active is not None:
        q = q.filter(SLAPolicy.is_active == is_active)
    return [SLAPolicyOut.model_validate(p) for p in q.order_by(SLAPolicy.ticket_type.asc(), SLAPolicy.priority.asc()).all()]


@router.post("", response_model=SLAPolicyOut, status_code=201)
def create_sla_policy(
    eid: int,
    data: SLAPolicyIn,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles(*STAFF)),
):
    load_engagement(db, user, eid)
    allowed_types = ("task", "blocker", "change_request", "evidence_request", "infra", "client_query")
    allowed_priorities = ("low", "medium", "high", "urgent")
    if data.ticket_type not in allowed_types:
        raise HTTPException(422, "Jenis tiket tidak valid")
    if data.priority not in allowed_priorities:
        raise HTTPException(422, "Prioritas tidak valid")
    p = SLAPolicy(
        engagement_id=eid,
        ticket_type=data.ticket_type,
        priority=data.priority,
        response_hours=data.response_hours,
        resolve_hours=data.resolve_hours,
        breach_action=data.breach_action,
        escalate_to_role=data.escalate_to_role,
        is_active=data.is_active,
    )
    db.add(p)
    db.flush()
    audit.log(db, user, "sla_policy_created", "sla_policy", p.id, f"{data.ticket_type}:{data.priority}")
    db.commit()
    return SLAPolicyOut.model_validate(p)


@router.patch("/{pid}", response_model=SLAPolicyOut)
def update_sla_policy(
    eid: int,
    pid: int,
    data: SLAPolicyUpdate,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles(*STAFF)),
):
    load_engagement(db, user, eid)
    p = db.get(SLAPolicy, pid)
    if not p or p.engagement_id != eid:
        raise HTTPException(404, "SLA policy tidak ditemukan")
    changes = data.model_dump(exclude_unset=True)
    for field, value in changes.items():
        if value is not None:
            setattr(p, field, value)
    audit.log(db, user, "sla_policy_updated", "sla_policy", pid, ", ".join(changes))
    db.commit()
    return SLAPolicyOut.model_validate(p)


@router.delete("/{pid}", status_code=204)
def delete_sla_policy(eid: int, pid: int, db: Session = Depends(get_db), user: User = Depends(require_roles(*STAFF))):
    load_engagement(db, user, eid)
    p = db.get(SLAPolicy, pid)
    if not p or p.engagement_id != eid:
        raise HTTPException(404, "SLA policy tidak ditemukan")
    db.delete(p)
    audit.log(db, user, "sla_policy_deleted", "sla_policy", pid, "")
    db.commit()
    return None


@router.post("/sweep", response_model=dict)
def sweep_engagement_sla(
    eid: int,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles(*STAFF)),
):
    """Jalankan pemeriksaan breach dan escalation SLA untuk engagement ini."""
    load_engagement(db, user, eid)
    return sla_sweep(db, [eid], actor=user)


@router.get("/tickets/{tid}", response_model=TicketSLAOut)
def get_ticket_sla(
    eid: int,
    tid: int,
    db: Session = Depends(get_db),
    user: User = Depends(current_user),
):
    load_engagement(db, user, eid)
    sla_sweep(db, [eid], actor=user)
    t = db.get(Ticket, tid)
    if not t or t.engagement_id != eid:
        raise HTTPException(404, "Tiket tidak ditemukan")
    sla = db.query(TicketSLA).filter(TicketSLA.ticket_id == tid).first()
    if not sla:
        raise HTTPException(404, "SLA tracking tidak ditemukan untuk tiket ini")
    return TicketSLAOut.model_validate(sla)


@router.post("/tickets/{tid}/sla", response_model=TicketSLAOut, status_code=201)
def init_ticket_sla(
    eid: int,
    tid: int,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles(*STAFF)),
):
    """Inisialisasi SLA tracking untuk tiket berdasarkan kebijakan SLA."""
    load_engagement(db, user, eid)
    _default_sla_policies(db, eid, user)
    t = db.get(Ticket, tid)
    if not t or t.engagement_id != eid:
        raise HTTPException(404, "Tiket tidak ditemukan")
    existing = db.query(TicketSLA).filter(TicketSLA.ticket_id == tid).first()
    if existing:
        raise HTTPException(409, "SLA tracking sudah ada untuk tiket ini")

    # Cari SLA policy yang cocok
    policy = (
        db.query(SLAPolicy)
        .filter(
            SLAPolicy.engagement_id == eid,
            SLAPolicy.ticket_type == t.type,
            SLAPolicy.priority == t.priority,
            SLAPolicy.is_active.is_(True),
        )
        .first()
    )
    now = datetime.now(UTC).replace(tzinfo=None)
    sla = TicketSLA(
        ticket_id=tid,
        response_due_at=now + timedelta(hours=policy.response_hours) if policy else None,
        resolve_due_at=now + timedelta(hours=policy.resolve_hours) if policy else None,
    )
    db.add(sla)
    db.flush()
    audit.log(db, user, "ticket_sla_init", "ticket_sla", sla.id, f"Ticket T-{t.number:03d}")
    db.commit()
    return TicketSLAOut.model_validate(sla)
