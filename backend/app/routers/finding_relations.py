from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from .. import audit
from ..database import get_db
from ..deps import (
    current_user,
    load_engagement,
    require_roles,
)
from ..models import (
    Finding,
    FindingRelation,
    User,
)
from ..schemas import (
    FindingRelationIn,
    FindingRelationOut,
    FindingRelationUpdate,
)

router = APIRouter(prefix="/api/engagements/{eid}/finding-relations", tags=["finding_relations"])


def _finding_code(f: Finding) -> str:
    return f"F-{f.number:03d}"


def _depends_cycle(db: Session, eid: int, source_id: int, target_id: int,
                   exclude_id: int | None = None) -> bool:
    q = db.query(FindingRelation).filter(
        FindingRelation.engagement_id == eid,
        FindingRelation.relation_type == "depends_on",
    )
    if exclude_id is not None:
        q = q.filter(FindingRelation.id != exclude_id)
    adjacency: dict[int, list[int]] = {}
    for rel in q.all():
        adjacency.setdefault(rel.source_finding_id, []).append(rel.target_finding_id)
    stack = [target_id]
    seen = {target_id}
    while stack:
        node = stack.pop()
        if node == source_id:
            return True
        for nxt in adjacency.get(node, []):
            if nxt not in seen:
                seen.add(nxt)
                stack.append(nxt)
    return False


def _load_finding(db: Session, eid: int, fid: int, message: str) -> Finding:
    f = db.get(Finding, fid)
    if not f or f.engagement_id != eid:
        raise HTTPException(404, message)
    return f


def _validate_relation(db: Session, eid: int, source_id: int, target_id: int,
                       relation_type: str, exclude_id: int | None = None) -> None:
    _load_finding(db, eid, source_id, "Source finding tidak ditemukan")
    _load_finding(db, eid, target_id, "Target finding tidak ditemukan")
    if source_id == target_id:
        raise HTTPException(422, "Temuan tidak dapat berelasi dengan dirinya sendiri")
    if not relation_type.strip():
        raise HTTPException(422, "Tipe relasi wajib diisi")
    dup_q = db.query(FindingRelation).filter(
        FindingRelation.engagement_id == eid,
        FindingRelation.source_finding_id == source_id,
        FindingRelation.target_finding_id == target_id,
        FindingRelation.relation_type == relation_type,
    )
    if exclude_id is not None:
        dup_q = dup_q.filter(FindingRelation.id != exclude_id)
    if dup_q.first():
        raise HTTPException(409, "Relasi sudah ada")
    if relation_type == "depends_on" and _depends_cycle(db, eid, source_id, target_id, exclude_id):
        raise HTTPException(422, "Relasi depends_on membentuk siklus")


@router.get("", response_model=list[FindingRelationOut])
def list_finding_relations(
    eid: int,
    db: Session = Depends(get_db),
    user: User = Depends(current_user),
    source_finding_id: int | None = Query(None),
    target_finding_id: int | None = Query(None),
    relation_type: str | None = Query(None),
):
    load_engagement(db, user, eid)
    q = db.query(FindingRelation).filter(FindingRelation.engagement_id == eid)
    if source_finding_id is not None:
        q = q.filter(FindingRelation.source_finding_id == source_finding_id)
    if target_finding_id is not None:
        q = q.filter(FindingRelation.target_finding_id == target_finding_id)
    if relation_type:
        q = q.filter(FindingRelation.relation_type == relation_type)
    return [FindingRelationOut.model_validate(r) for r in q.order_by(FindingRelation.created_at.desc()).all()]


@router.get("/graph")
def finding_relation_graph(
    eid: int,
    db: Session = Depends(get_db),
    user: User = Depends(current_user),
):
    load_engagement(db, user, eid)
    findings = db.query(Finding).filter(Finding.engagement_id == eid).order_by(Finding.number.asc()).all()
    rows = (db.query(FindingRelation).filter(FindingRelation.engagement_id == eid)
            .order_by(FindingRelation.id.asc()).all())
    return {
        "nodes": [
            {"id": f.id, "code": _finding_code(f), "title": f.title,
             "severity": f.severity, "status": f.status}
            for f in findings
        ],
        "edges": [
            {"id": r.id, "source_finding_id": r.source_finding_id,
             "target_finding_id": r.target_finding_id,
             "relation_type": r.relation_type, "description": r.description}
            for r in rows
        ],
    }


@router.post("", response_model=FindingRelationOut, status_code=201)
def create_finding_relation(
    eid: int,
    data: FindingRelationIn,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles("lead", "reviewer")),
):
    e = load_engagement(db, user, eid)
    _validate_relation(db, eid, data.source_finding_id, data.target_finding_id, data.relation_type)
    r = FindingRelation(
        engagement_id=e.id,
        source_finding_id=data.source_finding_id,
        target_finding_id=data.target_finding_id,
        relation_type=data.relation_type,
        description=data.description,
    )
    db.add(r)
    db.flush()
    audit.log(db, user, "finding_relation_created", "finding_relation", r.id,
              f"{data.source_finding_id}->{data.target_finding_id}")
    db.commit()
    return FindingRelationOut.model_validate(r)


@router.patch("/{rid}", response_model=FindingRelationOut)
def update_finding_relation(
    eid: int,
    rid: int,
    data: FindingRelationUpdate,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles("lead", "reviewer")),
):
    load_engagement(db, user, eid)
    r = db.get(FindingRelation, rid)
    if not r or r.engagement_id != eid:
        raise HTTPException(404, "Finding relation tidak ditemukan")
    changes = data.model_dump(exclude_unset=True)
    effective_source = changes.get("source_finding_id") if changes.get("source_finding_id") is not None else r.source_finding_id
    effective_target = changes.get("target_finding_id") if changes.get("target_finding_id") is not None else r.target_finding_id
    effective_type = changes.get("relation_type") if changes.get("relation_type") is not None else r.relation_type
    _validate_relation(db, eid, effective_source, effective_target, effective_type, exclude_id=r.id)
    for field, value in changes.items():
        if value is not None:
            setattr(r, field, value)
    audit.log(db, user, "finding_relation_updated", "finding_relation", rid, ", ".join(changes))
    db.commit()
    return FindingRelationOut.model_validate(r)


@router.delete("/{rid}", status_code=204)
def delete_finding_relation(
    eid: int,
    rid: int,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles("lead", "reviewer")),
):
    load_engagement(db, user, eid)
    r = db.get(FindingRelation, rid)
    if not r or r.engagement_id != eid:
        raise HTTPException(404, "Finding relation tidak ditemukan")
    db.delete(r)
    audit.log(db, user, "finding_relation_deleted", "finding_relation", rid, "")
    db.commit()
    return None
