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
    FindingRelation,
    User,
    utcnow,
)
from ..schemas import (
    FindingRelationIn,
    FindingRelationOut,
    FindingRelationUpdate,
)

router = APIRouter(prefix="/api/engagements/{eid}/finding-relations", tags=["finding_relations"])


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


@router.post("", response_model=FindingRelationOut, status_code=201)
def create_finding_relation(
    eid: int,
    data: FindingRelationIn,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles("lead", "reviewer")),
):
    e = load_engagement(db, user, eid)
    source = db.get(Finding, data.source_finding_id)
    target = db.get(Finding, data.target_finding_id)
    if not source or source.engagement_id != eid:
        raise HTTPException(404, "Source finding tidak ditemukan")
    if not target or target.engagement_id != eid:
        raise HTTPException(404, "Target finding tidak ditemukan")
    r = FindingRelation(
        engagement_id=e.id,
        source_finding_id=data.source_finding_id,
        target_finding_id=data.target_finding_id,
        relation_type=data.relation_type,
        description=data.description,
    )
    db.add(r)
    db.flush()
    audit.log(db, user, "finding_relation_created", "finding_relation", r.id, f"{data.source_finding_id}->{data.target_finding_id}")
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
