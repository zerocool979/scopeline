from datetime import date

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field
from sqlalchemy import func
from sqlalchemy.orm import Session

from .. import audit
from ..automation_service import record_ticket_status_change, sla_sweep
from ..database import get_db
from ..deps import current_user, load_engagement, require_roles
from ..models import (
    ASSIGNMENT_ENTITIES,
    ASSIGNMENT_STATUS,
    COMMENT_ENTITIES,
    TICKET_PRIORITY,
    TICKET_STATUS,
    TICKET_TYPES,
    Assignment,
    AssignmentHistory,
    BoardColumn,
    Comment,
    Evidence,
    Finding,
    Note,
    Ticket,
    User,
    utcnow,
)
from ..notifications import engagement_recipients, notify, notify_many, notify_mentions
from ..schemas import AssignmentHistoryOut

router = APIRouter(prefix="/api", tags=["collaboration"])


# ---------- skema ----------
class CommentIn(BaseModel):
    entity_type: str = Field(pattern="^(finding|ticket|note|evidence|engagement)$")
    entity_id: int
    body: str = Field(min_length=1, max_length=20000)
    parent_id: int | None = None


class CommentUpdate(BaseModel):
    body: str = Field(min_length=1, max_length=20000)


class TicketIn(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    description: str = Field(default="", max_length=20000)
    type: str = Field(default="task")
    priority: str = Field(default="medium")
    assignee_id: int | None = None
    finding_id: int | None = None
    due_date: date | None = None
    labels: str = Field(default="", max_length=500)


class TicketUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=200)
    description: str | None = Field(default=None, max_length=20000)
    type: str | None = None
    priority: str | None = None
    assignee_id: int | None = None
    finding_id: int | None = None
    due_date: date | None = None
    labels: str | None = Field(default=None, max_length=500)


class TicketStatusIn(BaseModel):
    status: str


class AssignmentIn(BaseModel):
    assignable_type: str = Field(pattern="^(ticket|finding|action_item|milestone)$")
    assignable_id: int
    assignee_id: int
    reviewer_id: int | None = None
    capacity_pct: int = Field(default=100, ge=1, le=200)
    due_date: date | None = None


class AssignmentUpdate(BaseModel):
    status: str | None = None
    assignee_id: int | None = None
    reviewer_id: int | None = None
    capacity_pct: int | None = Field(default=None, ge=1, le=200)
    due_date: date | None = None
    handover_note: str | None = Field(default=None, max_length=5000)


# ---------- helper ----------
def _enum(value: str, allowed: tuple[str, ...], label: str) -> str:
    if value not in allowed:
        raise HTTPException(422, f"{label} tidak valid")
    return value


def _entity_exists(db: Session, eid: int, entity_type: str, entity_id: int) -> None:
    if entity_type == "engagement":
        if entity_id != eid:
            raise HTTPException(422, "Entitas tidak termasuk engagement ini")
        return
    model = {"finding": Finding, "ticket": Ticket, "note": Note, "evidence": Evidence}[entity_type]
    obj = db.get(model, entity_id)
    if not obj or obj.engagement_id != eid:
        raise HTTPException(404, "Entitas tidak ditemukan dalam engagement ini")


def _comment_out(c: Comment) -> dict:
    return {
        "id": c.id, "engagement_id": c.engagement_id, "entity_type": c.entity_type,
        "entity_id": c.entity_id, "parent_id": c.parent_id,
        "author_id": c.author_id, "author": c.author.full_name if c.author else "-",
        "author_username": c.author.username if c.author else None,
        "body": c.body, "pinned": c.pinned, "resolved": c.resolved,
        "resolved_by": c.resolver.username if c.resolver else None,
        "edited": c.edited_at is not None, "created_at": c.created_at, "updated_at": c.updated_at,
    }


def _ticket_out(t: Ticket) -> dict:
    return {
        "id": t.id, "engagement_id": t.engagement_id, "code": f"T-{t.number:03d}",
        "number": t.number, "title": t.title, "description": t.description,
        "type": t.type, "priority": t.priority, "status": t.status,
        "reporter_id": t.reporter_id, "reporter": t.reporter.full_name if t.reporter else None,
        "assignee_id": t.assignee_id, "assignee": t.assignee.full_name if t.assignee else None,
        "finding_id": t.finding_id, "linked_mom_id": t.linked_mom_id,
        "due_date": t.due_date, "labels": t.labels,
        "created_at": t.created_at, "updated_at": t.updated_at, "closed_at": t.closed_at,
        "comment_count": len(t._comments) if hasattr(t, "_comments") else None,
    }


def _assignment_out(a: Assignment) -> dict:
    return {
        "id": a.id, "engagement_id": a.engagement_id,
        "assignable_type": a.assignable_type, "assignable_id": a.assignable_id,
        "assignee_id": a.assignee_id, "assignee": a.assignee.full_name if a.assignee else None,
        "assignee_username": a.assignee.username if a.assignee else None,
        "reviewer_id": a.reviewer_id, "reviewer": a.reviewer.full_name if a.reviewer else None,
        "delegated_by_id": a.delegated_by_id, "delegated_by": a.delegated_by.username if a.delegated_by else None,
        "status": a.status, "capacity_pct": a.capacity_pct, "due_date": a.due_date,
        "handover_note": a.handover_note, "created_at": a.created_at, "updated_at": a.updated_at,
    }


def _link_for(entity_type: str, entity_id: int, eid: int) -> str:
    if entity_type == "finding":
        return f"#/findings/{entity_id}"
    if entity_type == "ticket":
        return f"#/tickets/{entity_id}"
    if entity_type == "engagement":
        return f"#/engagements/{eid}"
    if entity_type == "note":
        return f"#/notes/{entity_id}"
    return f"#/engagements/{eid}"


# ==================== KOMENTAR ====================
@router.get("/engagements/{eid}/comments")
def list_comments(eid: int, db: Session = Depends(get_db), user: User = Depends(current_user),
                  entity_type: str | None = Query(None), entity_id: int | None = Query(None),
                  include_resolved: bool = False):
    load_engagement(db, user, eid)
    q = db.query(Comment).filter(Comment.engagement_id == eid)
    if entity_type:
        q = q.filter(Comment.entity_type == _enum(entity_type, COMMENT_ENTITIES, "Jenis entitas"))
    if entity_id is not None:
        q = q.filter(Comment.entity_id == entity_id)
    if not include_resolved:
        q = q.filter(Comment.resolved.is_(False))
    rows = q.order_by(Comment.pinned.desc(), Comment.created_at.asc()).all()
    return [_comment_out(c) for c in rows]


@router.post("/engagements/{eid}/comments", status_code=201)
def create_comment(eid: int, data: CommentIn, db: Session = Depends(get_db),
                   user: User = Depends(current_user)):
    e = load_engagement(db, user, eid)
    _enum(data.entity_type, COMMENT_ENTITIES, "Jenis entitas")
    _entity_exists(db, eid, data.entity_type, data.entity_id)
    parent = None
    if data.parent_id is not None:
        parent = db.get(Comment, data.parent_id)
        if (not parent or parent.engagement_id != eid
                or parent.entity_type != data.entity_type or parent.entity_id != data.entity_id):
            raise HTTPException(422, "Komentar induk tidak valid")
    c = Comment(engagement_id=eid, entity_type=data.entity_type, entity_id=data.entity_id,
                parent_id=data.parent_id, author_id=user.id, body=data.body.strip())
    db.add(c)
    db.flush()
    link = _link_for(data.entity_type, data.entity_id, eid)
    notify_mentions(db, e, c.body, user, data.entity_type, data.entity_id, link)
    if parent and parent.author_id:
        notify(db, parent.author_id, "comment", f"{user.username} membalas komentar Anda", c.body[:500],
               data.entity_type, data.entity_id, link, user.id)
    elif data.entity_type == "finding":
        f = db.get(Finding, data.entity_id)
        if f and f.created_by_id:
            notify(db, f.created_by_id, "comment", f"{user.username} berkomentar pada {f.title}", c.body[:500],
                   "finding", f.id, link, user.id)
    elif data.entity_type == "ticket":
        t = db.get(Ticket, data.entity_id)
        if t:
            targets = [t.reporter_id, t.assignee_id]
            notify_many(db, targets, "comment", f"{user.username} berkomentar pada {t.title}", c.body[:500],
                        "ticket", t.id, link, user.id)
    audit.log(db, user, "comment_created", "comment", c.id, f"{data.entity_type}#{data.entity_id}")
    db.commit()
    return _comment_out(c)


@router.patch("/comments/{cid}")
def update_comment(cid: int, data: CommentUpdate, db: Session = Depends(get_db),
                   user: User = Depends(current_user)):
    c = db.get(Comment, cid)
    if not c:
        raise HTTPException(404, "Komentar tidak ditemukan")
    load_engagement(db, user, c.engagement_id)
    if c.author_id != user.id and user.role != "lead":
        raise HTTPException(403, "Hanya penulis atau Project Manager yang dapat mengubah komentar")
    c.body, c.edited_at = data.body.strip(), utcnow()
    audit.log(db, user, "comment_updated", "comment", c.id)
    db.commit()
    return _comment_out(c)


@router.delete("/comments/{cid}", status_code=204)
def delete_comment(cid: int, db: Session = Depends(get_db), user: User = Depends(current_user)):
    from fastapi.responses import Response
    c = db.get(Comment, cid)
    if not c:
        raise HTTPException(404, "Komentar tidak ditemukan")
    load_engagement(db, user, c.engagement_id)
    if c.author_id != user.id and user.role != "lead":
        raise HTTPException(403, "Hanya penulis atau Project Manager yang dapat menghapus komentar")
    audit.log(db, user, "comment_deleted", "comment", c.id)
    db.delete(c)
    db.commit()
    return Response(status_code=204)


@router.post("/comments/{cid}/resolve")
def resolve_comment(cid: int, db: Session = Depends(get_db), user: User = Depends(current_user)):
    c = db.get(Comment, cid)
    if not c:
        raise HTTPException(404, "Komentar tidak ditemukan")
    load_engagement(db, user, c.engagement_id)
    c.resolved = not c.resolved
    c.resolved_by_id = user.id if c.resolved else None
    audit.log(db, user, "comment_resolved" if c.resolved else "comment_reopened", "comment", c.id)
    db.commit()
    return _comment_out(c)


@router.post("/comments/{cid}/pin")
def pin_comment(cid: int, db: Session = Depends(get_db), user: User = Depends(current_user)):
    c = db.get(Comment, cid)
    if not c:
        raise HTTPException(404, "Komentar tidak ditemukan")
    load_engagement(db, user, c.engagement_id)
    if user.role not in ("lead", "reviewer"):
        raise HTTPException(403, "Hanya Project Manager atau Engineer-Head yang dapat menyematkan komentar")
    c.pinned = not c.pinned
    audit.log(db, user, "comment_pinned" if c.pinned else "comment_unpinned", "comment", c.id)
    db.commit()
    return _comment_out(c)


# ==================== TIKET ====================
@router.get("/engagements/{eid}/tickets")
def list_tickets(eid: int, db: Session = Depends(get_db), user: User = Depends(current_user),
                 status: str | None = Query(None), priority: str | None = Query(None),
                 type: str | None = Query(None), assignee_id: int | None = Query(None),
                 search: str | None = Query(None, min_length=1, max_length=200),
                 sort_by: str = Query("number", pattern="^(id|number|title|priority|status|due_date|created_at)$"),
                 sort_dir: str = Query("asc", pattern="^(asc|desc)$"),
                 limit: int = Query(100, ge=1, le=1000), offset: int = Query(0, ge=0)):
    load_engagement(db, user, eid)
    sla_sweep(db, [eid], actor=user)
    rows = db.query(Ticket).filter(Ticket.engagement_id == eid).all()
    if status:
        rows = [t for t in rows if t.status == status]
    if priority:
        rows = [t for t in rows if t.priority == priority]
    if type:
        rows = [t for t in rows if t.type == type]
    if assignee_id is not None:
        rows = [t for t in rows if t.assignee_id == assignee_id]
    if search:
        needle = search.lower()
        rows = [t for t in rows if needle in t.title.lower() or needle in t.description.lower()]
    rows.sort(key=lambda t: getattr(t, sort_by), reverse=sort_dir == "desc")
    return [_ticket_out(t) for t in rows[offset:offset + limit]]


@router.get("/tickets")
def list_all_tickets(db: Session = Depends(get_db), user: User = Depends(current_user),
                     engagement_id: int | None = Query(None), status: str | None = Query(None),
                     assignee_id: int | None = Query(None), limit: int = Query(200, ge=1, le=1000)):
    """Tiket lintas engagement yang dapat diakses pengguna."""
    from ..deps import accessible_engagements
    engs = accessible_engagements(db, user)
    ids = {e.id for e in engs}
    if engagement_id is not None:
        ids &= {engagement_id}
    if ids:
        sla_sweep(db, sorted(ids), actor=user)
    rows = db.query(Ticket).filter(Ticket.engagement_id.in_(ids)).order_by(Ticket.id.desc()).all()
    if status:
        rows = [t for t in rows if t.status == status]
    if assignee_id is not None:
        rows = [t for t in rows if t.assignee_id == assignee_id]
    return [_ticket_out(t) for t in rows[:limit]]


@router.get("/tickets/{tid}")
def get_ticket(tid: int, db: Session = Depends(get_db), user: User = Depends(current_user)):
    t = db.get(Ticket, tid)
    if not t:
        raise HTTPException(404, "Tiket tidak ditemukan")
    load_engagement(db, user, t.engagement_id)
    comments = db.query(Comment).filter(Comment.entity_type == "ticket", Comment.entity_id == tid).count()
    out = _ticket_out(t)
    out["comment_count"] = comments
    return out


@router.post("/engagements/{eid}/tickets", status_code=201)
def create_ticket(eid: int, data: TicketIn, db: Session = Depends(get_db),
                  user: User = Depends(require_roles("lead", "tester", "reviewer"))):
    e = load_engagement(db, user, eid)
    _enum(data.type, TICKET_TYPES, "Jenis tiket")
    _enum(data.priority, TICKET_PRIORITY, "Prioritas")
    if data.assignee_id is not None:
        if not db.query(User).filter(User.id == data.assignee_id, User.is_active.is_(True)).first():
            raise HTTPException(422, "Penerima tugas tidak valid")
    if data.finding_id is not None:
        f = db.get(Finding, data.finding_id)
        if not f or f.engagement_id != eid:
            raise HTTPException(422, "Temuan tidak termasuk engagement ini")
    nxt = (db.query(func.max(Ticket.number)).filter(Ticket.engagement_id == eid).scalar() or 0) + 1
    t = Ticket(engagement_id=eid, number=nxt, title=data.title.strip(), description=data.description,
               type=data.type, priority=data.priority, status="todo", reporter_id=user.id,
               assignee_id=data.assignee_id, finding_id=data.finding_id, due_date=data.due_date,
               labels=data.labels)
    db.add(t)
    db.flush()
    link = _link_for("ticket", t.id, eid)
    notify_many(db, engagement_recipients(e), "ticket", f"Tiket baru: {t.title}", t.description[:300],
                "ticket", t.id, link, user.id)
    audit.log(db, user, "ticket_created", "ticket", t.id, f"T-{nxt:03d}: {t.title}")
    db.commit()
    return _ticket_out(t)


@router.patch("/tickets/{tid}")
def update_ticket(tid: int, data: TicketUpdate, db: Session = Depends(get_db),
                  user: User = Depends(current_user)):
    t = db.get(Ticket, tid)
    if not t:
        raise HTTPException(404, "Tiket tidak ditemukan")
    e = load_engagement(db, user, t.engagement_id)
    if user.role not in ("lead", "reviewer") and user.id != t.reporter_id and user.id != t.assignee_id:
        raise HTTPException(403, "Anda tidak dapat mengubah tiket ini")
    changes = {k: v for k, v in data.model_dump(exclude_unset=True).items() if v is not None or k == "due_date"}
    if "type" in changes:
        _enum(changes["type"], TICKET_TYPES, "Jenis tiket")
    if "priority" in changes:
        _enum(changes["priority"], TICKET_PRIORITY, "Prioritas")
    if "assignee_id" in changes and changes["assignee_id"] is not None:
        if not db.query(User).filter(User.id == changes["assignee_id"], User.is_active.is_(True)).first():
            raise HTTPException(422, "Penerima tugas tidak valid")
    if "finding_id" in changes and changes["finding_id"] is not None:
        f = db.get(Finding, changes["finding_id"])
        if not f or f.engagement_id != t.engagement_id:
            raise HTTPException(422, "Temuan tidak termasuk engagement ini")
    for k, v in changes.items():
        setattr(t, k, v)
    if "assignee_id" in changes and changes["assignee_id"]:
        notify(db, changes["assignee_id"], "assignment", f"Anda ditugaskan: {t.title}", t.description[:300],
               "ticket", t.id, _link_for("ticket", t.id, e.id), user.id)
    audit.log(db, user, "ticket_updated", "ticket", t.id, ", ".join(changes))
    db.commit()
    return _ticket_out(t)


@router.post("/tickets/{tid}/status")
def set_ticket_status(tid: int, data: TicketStatusIn, db: Session = Depends(get_db),
                      user: User = Depends(current_user)):
    t = db.get(Ticket, tid)
    if not t:
        raise HTTPException(404, "Tiket tidak ditemukan")
    e = load_engagement(db, user, t.engagement_id)
    _enum(data.status, TICKET_STATUS, "Status tiket")
    old = t.status
    if data.status != old:
        _check_wip_limit(db, e.id, data.status, exclude_ticket_id=t.id)
    t.status = data.status
    t.closed_at = utcnow() if data.status in ("done", "cancelled") else None
    record_ticket_status_change(db, t, data.status)
    targets = [t.reporter_id, t.assignee_id]
    notify_many(db, targets, "ticket", f"Status tiket T-{t.number:03d}: {old} → {t.status}", t.title,
                "ticket", t.id, _link_for("ticket", t.id, e.id), user.id)
    audit.log(db, user, "ticket_status", "ticket", t.id, f"{old}->{data.status}")
    db.commit()
    return _ticket_out(t)


@router.delete("/tickets/{tid}", status_code=204)
def delete_ticket(tid: int, db: Session = Depends(get_db), user: User = Depends(current_user)):
    from fastapi.responses import Response
    t = db.get(Ticket, tid)
    if not t:
        raise HTTPException(404, "Tiket tidak ditemukan")
    load_engagement(db, user, t.engagement_id)
    if user.role != "lead" and user.id != t.reporter_id:
        raise HTTPException(403, "Hanya Project Manager atau pembuat tiket yang dapat menghapus")
    audit.log(db, user, "ticket_deleted", "ticket", t.id, t.title)
    db.delete(t)
    db.commit()
    return Response(status_code=204)


# ==================== PENUGASAN ====================
@router.get("/engagements/{eid}/assignments")
def list_assignments(eid: int, db: Session = Depends(get_db), user: User = Depends(current_user),
                     assignee_id: int | None = Query(None), status: str | None = Query(None),
                     assignable_type: str | None = Query(None)):
    load_engagement(db, user, eid)
    rows = db.query(Assignment).filter(Assignment.engagement_id == eid).order_by(Assignment.id.desc()).all()
    if assignee_id is not None:
        rows = [a for a in rows if a.assignee_id == assignee_id]
    if status:
        rows = [a for a in rows if a.status == status]
    if assignable_type:
        rows = [a for a in rows if a.assignable_type == assignable_type]
    return [_assignment_out(a) for a in rows]


@router.get("/assignments")
def list_my_assignments(db: Session = Depends(get_db), user: User = Depends(current_user),
                        mine_only: bool = False, status: str | None = Query(None)):
    from ..deps import accessible_engagements
    ids = {e.id for e in accessible_engagements(db, user)}
    rows = db.query(Assignment).filter(Assignment.engagement_id.in_(ids)).order_by(Assignment.id.desc()).all()
    if mine_only:
        rows = [a for a in rows if a.assignee_id == user.id]
    if status:
        rows = [a for a in rows if a.status == status]
    return [_assignment_out(a) for a in rows]


def _record_assignment_history(db: Session, a: Assignment, action: str, actor: User,
                               from_assignee_id: int | None = None,
                               to_assignee_id: int | None = None) -> None:
    db.add(AssignmentHistory(
        engagement_id=a.engagement_id,
        assignment_id=a.id,
        assignable_type=a.assignable_type,
        assignable_id=a.assignable_id,
        action=action,
        from_assignee_id=from_assignee_id,
        to_assignee_id=to_assignee_id,
        actor_id=actor.id,
        handover_note=a.handover_note or "",
    ))


def _check_wip_limit(db: Session, eid: int, status: str, exclude_ticket_id: int | None = None) -> None:
    col = db.query(BoardColumn).filter(
        BoardColumn.engagement_id == eid, BoardColumn.status == status, BoardColumn.wip_limit > 0
    ).first()
    if not col:
        return
    q = db.query(func.count(Ticket.id)).filter(Ticket.engagement_id == eid, Ticket.status == status)
    if exclude_ticket_id is not None:
        q = q.filter(Ticket.id != exclude_ticket_id)
    if q.scalar() >= col.wip_limit:
        raise HTTPException(409, f"Batas WIP kolom {col.name} ({col.wip_limit}) tercapai")


@router.get("/engagements/{eid}/assignments/history", response_model=list[AssignmentHistoryOut])
def list_assignment_history(
    eid: int,
    db: Session = Depends(get_db),
    user: User = Depends(current_user),
    assignment_id: int | None = Query(None),
    assignable_type: str | None = Query(None),
    assignable_id: int | None = Query(None),
):
    load_engagement(db, user, eid)
    q = db.query(AssignmentHistory).filter(AssignmentHistory.engagement_id == eid)
    if assignment_id is not None:
        q = q.filter(AssignmentHistory.assignment_id == assignment_id)
    if assignable_type:
        q = q.filter(AssignmentHistory.assignable_type == assignable_type)
    if assignable_id is not None:
        q = q.filter(AssignmentHistory.assignable_id == assignable_id)
    out = []
    for h in q.order_by(AssignmentHistory.created_at.desc(), AssignmentHistory.id.desc()).all():
        out.append(AssignmentHistoryOut(
            id=h.id, engagement_id=h.engagement_id, assignment_id=h.assignment_id,
            assignable_type=h.assignable_type, assignable_id=h.assignable_id, action=h.action,
            from_assignee_id=h.from_assignee_id,
            from_assignee=h.from_assignee.username if h.from_assignee else None,
            to_assignee_id=h.to_assignee_id,
            to_assignee=h.to_assignee.username if h.to_assignee else None,
            actor_id=h.actor_id,
            actor=h.actor.username if h.actor else None,
            handover_note=h.handover_note,
            created_at=h.created_at,
        ))
    return out


@router.post("/engagements/{eid}/assignments", status_code=201)
def create_assignment(eid: int, data: AssignmentIn, db: Session = Depends(get_db),
                      user: User = Depends(require_roles("lead", "reviewer", "tester"))):
    load_engagement(db, user, eid)
    _enum(data.assignable_type, ASSIGNMENT_ENTITIES, "Jenis objek")
    if data.assignable_type == "ticket":
        obj = db.get(Ticket, data.assignable_id)
        if not obj or obj.engagement_id != eid:
            raise HTTPException(404, "Tiket tidak ditemukan dalam engagement ini")
    elif data.assignable_type == "finding":
        obj = db.get(Finding, data.assignable_id)
        if not obj or obj.engagement_id != eid:
            raise HTTPException(404, "Temuan tidak ditemukan dalam engagement ini")
    assignee = db.query(User).filter(User.id == data.assignee_id, User.is_active.is_(True)).first()
    if not assignee:
        raise HTTPException(422, "Penerima tugas tidak valid")
    a = Assignment(engagement_id=eid, assignable_type=data.assignable_type,
                   assignable_id=data.assignable_id, assignee_id=data.assignee_id,
                   reviewer_id=data.reviewer_id, delegated_by_id=user.id,
                   status="assigned", capacity_pct=data.capacity_pct, due_date=data.due_date)
    db.add(a)
    db.flush()
    _record_assignment_history(db, a, "created", user, to_assignee_id=a.assignee_id)
    notify(db, a.assignee_id, "assignment", f"Penugasan baru: {data.assignable_type}#{data.assignable_id}",
           f"Ditugaskan oleh {user.username}", data.assignable_type, data.assignable_id,
           _link_for(data.assignable_type, data.assignable_id, eid), user.id)
    audit.log(db, user, "assignment_created", "assignment", a.id,
              f"{data.assignable_type}#{data.assignable_id} -> {assignee.username}")
    db.commit()
    return _assignment_out(a)


@router.patch("/assignments/{aid}")
def update_assignment(aid: int, data: AssignmentUpdate, db: Session = Depends(get_db),
                      user: User = Depends(current_user)):
    a = db.get(Assignment, aid)
    if not a:
        raise HTTPException(404, "Penugasan tidak ditemukan")
    e = load_engagement(db, user, a.engagement_id)
    if user.role not in ("lead", "reviewer") and user.id not in (a.assignee_id, a.delegated_by_id):
        raise HTTPException(403, "Anda tidak dapat mengubah penugasan ini")
    changes = {k: v for k, v in data.model_dump(exclude_unset=True).items()
               if v is not None or k in ("due_date", "handover_note")}
    if "status" in changes:
        _enum(changes["status"], ASSIGNMENT_STATUS, "Status penugasan")
    old_assignee = a.assignee_id
    for k, v in changes.items():
        setattr(a, k, v)
    if "assignee_id" in changes and changes["assignee_id"] != old_assignee:
        if changes["assignee_id"] and not a.handover_note:
            a.assignee_id, a.status = old_assignee, "assigned"
            raise HTTPException(422, "Catatan serah terima wajib diisi saat mengganti penerima tugas")
        if changes["assignee_id"]:
            notify(db, changes["assignee_id"], "assignment", "Penugasan dialihkan kepada Anda",
                   a.handover_note or "", a.assignable_type, a.assignable_id,
                   _link_for(a.assignable_type, a.assignable_id, e.id), user.id)
    elif "status" in changes and changes["status"] in ("submitted", "completed"):
        notify(db, a.reviewer_id or a.delegated_by_id, "review",
               f"Penugasan {a.status}: {a.assignable_type}#{a.assignable_id}",
               a.handover_note or "", a.assignable_type, a.assignable_id,
               _link_for(a.assignable_type, a.assignable_id, e.id), user.id)
    if changes:
        reassigned = "assignee_id" in changes and changes["assignee_id"] != old_assignee
        _record_assignment_history(
            db, a, "reassigned" if reassigned else "updated", user,
            from_assignee_id=old_assignee if reassigned else None,
            to_assignee_id=a.assignee_id if reassigned else None,
        )
    audit.log(db, user, "assignment_updated", "assignment", a.id, ", ".join(changes))
    db.commit()
    return _assignment_out(a)


@router.delete("/assignments/{aid}", status_code=204)
def delete_assignment(aid: int, db: Session = Depends(get_db), user: User = Depends(current_user)):
    from fastapi.responses import Response
    a = db.get(Assignment, aid)
    if not a:
        raise HTTPException(404, "Penugasan tidak ditemukan")
    load_engagement(db, user, a.engagement_id)
    if user.role != "lead" and user.id != a.delegated_by_id:
        raise HTTPException(403, "Hanya Project Manager atau pendelegasi yang dapat menghapus penugasan")
    _record_assignment_history(db, a, "deleted", user, from_assignee_id=a.assignee_id)
    audit.log(db, user, "assignment_deleted", "assignment", a.id)
    db.delete(a)
    db.commit()
    return Response(status_code=204)


