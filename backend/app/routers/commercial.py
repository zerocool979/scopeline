"""Tahap 11 (Fase 7): komersial — kontrak, milestone, invoice, costing, SLA.

Semua angka dari data nyata (kontrak, worklog, TicketSLA). Gateway pembayaran
(Xendit/Midtrans) menunggu kredensial — dicatat sebagai blocker.
"""
from datetime import date

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from .. import audit
from ..database import get_db
from ..deps import current_user, load_engagement, require_roles
from ..models import (
    Contract,
    ContractMilestone,
    Engagement,
    Invoice,
    TicketSLA,
    User,
    Worklog,
    utcnow,
)
from ..schemas import ContractIn, ContractUpdate, InvoiceIn, InvoiceUpdate

router = APIRouter(prefix="/api/commercial", tags=["commercial"])


def _contract_out(c: Contract) -> dict:
    return {
        "id": c.id, "engagement_id": c.engagement_id, "client_name": c.client_name,
        "value": c.value, "currency": c.currency, "billing_model": c.billing_model,
        "rate_card": c.rate_card, "start_date": c.start_date, "end_date": c.end_date,
        "status": c.status, "notes": c.notes,
        "milestones": [{"id": m.id, "name": m.name, "amount": m.amount,
                        "due_date": m.due_date, "status": m.status} for m in c.milestones],
        "invoices": [{
            "id": i.id, "number": i.number, "amount": i.amount, "currency": i.currency,
            "status": i.status, "due_date": i.due_date,
            "issued_at": i.issued_at.isoformat() if i.issued_at else None,
            "paid_at": i.paid_at.isoformat() if i.paid_at else None,
        } for i in c.invoices],
        "invoiced_total": sum(i.amount for i in c.invoices if i.status in ("sent", "paid")),
        "paid_total": sum(i.amount for i in c.invoices if i.status == "paid"),
    }


def _load_contract(db: Session, user: User, cid: int) -> Contract:
    c = db.get(Contract, cid)
    if not c:
        raise HTTPException(404, "Kontrak tidak ditemukan")
    load_engagement(db, user, c.engagement_id)
    return c


@router.post("/contracts", status_code=201)
def create_contract(data: ContractIn, db: Session = Depends(get_db),
                    user: User = Depends(require_roles("lead", "admin"))):
    e = load_engagement(db, user, data.engagement_id)
    if data.end_date and data.start_date and data.end_date < data.start_date:
        raise HTTPException(422, "Tanggal selesai kontrak sebelum tanggal mulai")
    c = Contract(
        engagement_id=e.id, client_name=(data.client_name or e.client)[:200],
        value=data.value, currency=data.currency[:8], billing_model=data.billing_model,
        rate_card=data.rate_card, start_date=data.start_date, end_date=data.end_date,
        status=data.status, notes=data.notes, created_by_id=user.id,
    )
    db.add(c)
    db.flush()
    for m in data.milestones:
        db.add(ContractMilestone(contract_id=c.id, name=m.name[:200], amount=m.amount,
                                 due_date=m.due_date, status=m.status))
    audit.log(db, user, "contract_created", "contract", c.id,
              f"{c.client_name} {c.value} {c.currency} {c.billing_model}")
    db.commit()
    return _contract_out(db.get(Contract, c.id))


@router.get("/contracts")
def list_contracts(eid: int | None = Query(None), db: Session = Depends(get_db),
                   user: User = Depends(require_roles("lead", "admin"))):
    if eid is not None:
        load_engagement(db, user, eid)
        rows = db.query(Contract).filter(Contract.engagement_id == eid).all()
    else:
        ids = [x.id for x in accessible(db, user)]
        rows = db.query(Contract).filter(Contract.engagement_id.in_(ids or [0])).all()
    return [_contract_out(c) for c in rows]


def accessible(db: Session, user: User):
    from ..deps import accessible_engagements

    return accessible_engagements(db, user)


@router.get("/contracts/{cid}")
def get_contract(cid: int, db: Session = Depends(get_db),
                 user: User = Depends(require_roles("lead", "admin"))):
    return _contract_out(_load_contract(db, user, cid))


@router.patch("/contracts/{cid}")
def update_contract(cid: int, data: ContractUpdate, db: Session = Depends(get_db),
                    user: User = Depends(require_roles("lead", "admin"))):
    c = _load_contract(db, user, cid)
    changes = data.model_dump(exclude_unset=True)
    changes = {k: v for k, v in changes.items() if v is not None}
    if "end_date" in changes and "start_date" in changes \
            and changes["end_date"] and changes["start_date"] and changes["end_date"] < changes["start_date"]:
        raise HTTPException(422, "Tanggal selesai kontrak sebelum tanggal mulai")
    for k, v in changes.items():
        setattr(c, k, v)
    audit.log(db, user, "contract_updated", "contract", c.id, ", ".join(changes))
    db.commit()
    return _contract_out(c)


@router.delete("/contracts/{cid}", status_code=204)
def delete_contract(cid: int, db: Session = Depends(get_db),
                    user: User = Depends(require_roles("lead", "admin"))):
    c = _load_contract(db, user, cid)
    if any(i.status == "paid" for i in c.invoices):
        raise HTTPException(409, "Kontrak dengan invoice terbayar tidak dapat dihapus")
    db.delete(c)
    audit.log(db, user, "contract_deleted", "contract", cid, c.client_name)
    db.commit()
    return None


# ---------- Invoice ----------

@router.post("/contracts/{cid}/invoices", status_code=201)
def create_invoice(cid: int, data: InvoiceIn, db: Session = Depends(get_db),
                   user: User = Depends(require_roles("lead", "admin"))):
    c = _load_contract(db, user, cid)
    inv = Invoice(contract_id=c.id, number=data.number.strip()[:64], amount=data.amount,
                  currency=data.currency[:8], status="draft", due_date=data.due_date,
                  notes=data.notes)
    db.add(inv)
    db.flush()
    audit.log(db, user, "invoice_created", "invoice", inv.id,
              f"contract:{c.id} {inv.amount} {inv.currency}")
    db.commit()
    return _contract_out(db.get(Contract, c.id))


@router.patch("/contracts/{cid}/invoices/{iid}")
def update_invoice(cid: int, iid: int, data: InvoiceUpdate, db: Session = Depends(get_db),
                   user: User = Depends(require_roles("lead", "admin"))):
    _load_contract(db, user, cid)
    inv = db.get(Invoice, iid)
    if not inv or inv.contract_id != cid:
        raise HTTPException(404, "Invoice tidak ditemukan")
    changes = data.model_dump(exclude_unset=True)
    if "status" in changes and changes["status"] is not None:
        old = inv.status
        inv.status = changes["status"]
        if changes["status"] == "sent" and inv.issued_at is None:
            inv.issued_at = utcnow()
        if changes["status"] == "paid":
            inv.paid_at = utcnow()
        audit.log(db, user, "invoice_status", "invoice", inv.id, f"{old}->{inv.status}")
    if "due_date" in changes:
        inv.due_date = changes["due_date"]
    if "notes" in changes and changes["notes"] is not None:
        inv.notes = changes["notes"]
    db.commit()
    return _contract_out(db.get(Contract, cid))


# ---------- Costing & margin (dari worklog) ----------

@router.get("/costing/{eid}")
def resource_costing(eid: int, db: Session = Depends(get_db),
                     user: User = Depends(require_roles("lead", "admin"))):
    load_engagement(db, user, eid)
    c = db.query(Contract).filter(Contract.engagement_id == eid).first()
    logs = db.query(Worklog).filter(Worklog.engagement_id == eid).all()
    minutes = sum(w.duration_minutes or 0 for w in logs)
    hours = round(minutes / 60, 2)
    rate = c.rate_card if c else None
    cost = round(hours * rate, 2) if rate is not None else None
    value = c.value if c else None
    margin = round(value - cost, 2) if (value is not None and cost is not None) else None
    return {
        "engagement_id": eid,
        "contract_value": value,
        "currency": c.currency if c else None,
        "hours_logged": hours,
        "rate_card": rate,
        "cost": cost,
        "margin": margin,
        "margin_pct": round(100 * margin / value, 1) if (margin is not None and value) else None,
        "billing_model": c.billing_model if c else None,
        "blocker": "Gateway pembayaran (Xendit/Midtrans) menunggu kredensial" if c else None,
    }


# ---------- SLA contract tracking per klien ----------

@router.get("/sla-tracking")
def sla_contract_tracking(eid: int | None = Query(None), db: Session = Depends(get_db),
                          user: User = Depends(require_roles("lead", "admin"))):
    """Kepatuhan SLA per klien (dari TicketSLA nyata)."""
    from ..models import Ticket

    engs = accessible(db, user)
    if eid is not None:
        engs = [e for e in engs if e.id == eid]
    out = []
    for e in engs:
        ticket_ids = [t.id for t in db.query(Ticket.id).filter(Ticket.engagement_id == e.id).all()]
        rows = db.query(TicketSLA).filter(TicketSLA.ticket_id.in_(ticket_ids or [0])).all()
        measured = [s for s in rows if s.resolved_at and s.resolve_due_at]
        breached = sum(1 for s in rows if s.resolve_breached)
        adherence = (round(100 * sum(1 for s in measured if s.resolved_at <= s.resolve_due_at)
                           / len(measured))) if measured else None
        out.append({
            "engagement_id": e.id, "client": e.client, "name": e.name,
            "tickets_with_sla": len(rows),
            "resolved_measured": len(measured),
            "breached": breached,
            "sla_adherence_pct": adherence,
            "open_breaches": sum(1 for s in rows if s.resolve_breached and not s.resolved_at),
        })
    return {"rows": out,
            "note": "Persentase dihitung dari TicketSLA nyata; kontrak SLA per klien mengikuti nilai kontrak."}
