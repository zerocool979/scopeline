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
    BoardColumn,
    Engagement,
    Ticket,
    User,
    utcnow,
)
from ..schemas import (
    BoardColumnIn,
    BoardColumnOut,
    BoardColumnUpdate,
)

router = APIRouter(prefix="/api/engagements/{eid}/board-columns", tags=["board_columns"])


def _init_default_columns(db: Session, eid: int, user: User):
    """Buat kolom default jika belum ada."""
    existing = db.query(BoardColumn).filter(BoardColumn.engagement_id == eid).count()
    if existing > 0:
        return
    defaults = [
        ("Backlog", "backlog", 0, 0, "", ""),
        ("To Do", "todo", 1, 0, "", ""),
        ("In Progress", "in_progress", 2, 3, "", ""),
        ("Review", "review", 3, 2, "", ""),
        ("Done", "done", 4, 0, "", ""),
    ]
    for name, status, pos, wip, role, asset in defaults:
        c = BoardColumn(
            engagement_id=eid,
            name=name,
            status=status,
            wip_limit=wip,
            position=pos,
            swimlane_role=role,
            swimlane_asset=asset,
        )
        db.add(c)
    db.commit()


@router.get("", response_model=list[BoardColumnOut])
def list_board_columns(
    eid: int,
    db: Session = Depends(get_db),
    user: User = Depends(current_user),
):
    load_engagement(db, user, eid)
    _init_default_columns(db, eid, user)
    return [
        BoardColumnOut.model_validate(c)
        for c in db.query(BoardColumn)
        .filter(BoardColumn.engagement_id == eid)
        .order_by(BoardColumn.position.asc())
        .all()
    ]


@router.post("", response_model=BoardColumnOut, status_code=201)
def create_board_column(
    eid: int,
    data: BoardColumnIn,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles(*STAFF)),
):
    load_engagement(db, user, eid)
    c = BoardColumn(
        engagement_id=eid,
        name=data.name,
        status=data.status,
        wip_limit=data.wip_limit,
        position=data.position,
        swimlane_role=data.swimlane_role,
        swimlane_asset=data.swimlane_asset,
    )
    db.add(c)
    db.flush()
    audit.log(db, user, "board_column_created", "board_column", c.id, data.name)
    db.commit()
    return BoardColumnOut.model_validate(c)


@router.patch("/{cid}", response_model=BoardColumnOut)
def update_board_column(
    eid: int,
    cid: int,
    data: BoardColumnUpdate,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles(*STAFF)),
):
    load_engagement(db, user, eid)
    c = db.get(BoardColumn, cid)
    if not c or c.engagement_id != eid:
        raise HTTPException(404, "Kolom board tidak ditemukan")
    changes = data.model_dump(exclude_unset=True)
    for field, value in changes.items():
        if value is not None:
            setattr(c, field, value)
    audit.log(db, user, "board_column_updated", "board_column", cid, ", ".join(changes))
    db.commit()
    return BoardColumnOut.model_validate(c)


@router.delete("/{cid}", status_code=204)
def delete_board_column(eid: int, cid: int, db: Session = Depends(get_db), user: User = Depends(require_roles(*STAFF))):
    load_engagement(db, user, eid)
    c = db.get(BoardColumn, cid)
    if not c or c.engagement_id != eid:
        raise HTTPException(404, "Kolom board tidak ditemukan")
    db.delete(c)
    audit.log(db, user, "board_column_deleted", "board_column", cid, "")
    db.commit()
    return None


@router.get("/{cid}/tickets")
def get_column_tickets(
    eid: int,
    cid: int,
    db: Session = Depends(get_db),
    user: User = Depends(current_user),
):
    """Dapatkan tiket dalam kolom board tertentu (berdasarkan status)."""
    load_engagement(db, user, eid)
    c = db.get(BoardColumn, cid)
    if not c or c.engagement_id != eid:
        raise HTTPException(404, "Kolom board tidak ditemukan")
    tickets = (
        db.query(Ticket)
        .filter(Ticket.engagement_id == eid, Ticket.status == c.status)
        .order_by(Ticket.number.asc())
        .all()
    )
    return [
        {
            "id": t.id,
            "number": t.number,
            "title": t.title,
            "type": t.type,
            "priority": t.priority,
            "status": t.status,
            "assignee_id": t.assignee_id,
            "due_date": t.due_date,
            "finding_id": t.finding_id,
        }
        for t in tickets
    ]
