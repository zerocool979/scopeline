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
    Program,
    User,
    utcnow,
)
from ..schemas import (
    ProgramIn,
    ProgramOut,
    ProgramUpdate,
)

router = APIRouter(prefix="/api/programs", tags=["programs"])


@router.get("", response_model=list[ProgramOut])
def list_programs(
    db: Session = Depends(get_db),
    user: User = Depends(current_user),
    client: str | None = Query(None),
    status: str | None = Query(None),
):
    q = db.query(Program)
    # non-lead can only see programs of engagements they are member of
    if user.role != "lead":
        engagement_ids = [e.id for e in accessible_engagements(db, user)]
        q = q.filter(Program.id.in_(db.query(Engagement.program_id).filter(Engagement.id.in_(engagement_ids)).distinct()))
    if client:
        q = q.filter(Program.client.ilike(f"%{client}%"))
    if status:
        q = q.filter(Program.status == status)
    return [ProgramOut.model_validate(p) for p in q.order_by(Program.id.desc()).all()]


@router.post("", response_model=ProgramOut, status_code=201)
def create_program(
    data: ProgramIn,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles(*STAFF)),
):
    p = Program(
        name=data.name,
        client=data.client,
        okr=data.okr,
        budget=data.budget,
        start_date=data.start_date,
        end_date=data.end_date,
        status=data.status,
        created_by_id=user.id,
    )
    db.add(p)
    db.flush()
    audit.log(db, user, "program_created", "program", p.id, data.name)
    db.commit()
    return ProgramOut.model_validate(p)


@router.get("/{pid}", response_model=ProgramOut)
def get_program(pid: int, db: Session = Depends(get_db), user: User = Depends(current_user)):
    p = db.get(Program, pid)
    if not p:
        raise HTTPException(404, "Program tidak ditemukan")
    if user.role != "lead":
        engagement_ids = [e.id for e in accessible_engagements(db, user)]
        has_access = (
            db.query(Engagement)
            .filter(Engagement.program_id == pid, Engagement.id.in_(engagement_ids))
            .first()
        )
        if not has_access:
            raise HTTPException(403, "Tidak memiliki akses ke program ini")
    return ProgramOut.model_validate(p)


@router.patch("/{pid}", response_model=ProgramOut)
def update_program(
    pid: int,
    data: ProgramUpdate,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles(*STAFF)),
):
    p = db.get(Program, pid)
    if not p:
        raise HTTPException(404, "Program tidak ditemukan")
    changes = data.model_dump(exclude_unset=True)
    for field, value in changes.items():
        if value is not None:
            setattr(p, field, value)
    audit.log(db, user, "program_updated", "program", pid, ", ".join(changes))
    db.commit()
    return ProgramOut.model_validate(p)


@router.delete("/{pid}", status_code=204)
def delete_program(pid: int, db: Session = Depends(get_db), user: User = Depends(require_roles(*STAFF))):
    p = db.get(Program, pid)
    if not p:
        raise HTTPException(404, "Program tidak ditemukan")
    db.delete(p)
    audit.log(db, user, "program_deleted", "program", pid, "")
    db.commit()
    return None
