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
    KickoffItem,
    User,
    utcnow,
)
from ..schemas import (
    KickoffItemIn,
    KickoffItemOut,
    KickoffItemUpdate,
)

router = APIRouter(prefix="/api/engagements/{eid}/kickoff", tags=["kickoff"])


def _kickoff_out(k: KickoffItem) -> KickoffItemOut:
    return KickoffItemOut.model_validate(k)


@router.get("", response_model=list[KickoffItemOut])
def list_kickoff_items(
    eid: int,
    db: Session = Depends(get_db),
    user: User = Depends(current_user),
    status: str | None = Query(None),
):
    load_engagement(db, user, eid)
    q = db.query(KickoffItem).filter(KickoffItem.engagement_id == eid)
    if status:
        q = q.filter(KickoffItem.status == status)
    return [_kickoff_out(k) for k in q.order_by(KickoffItem.id.asc()).all()]


@router.post("", response_model=KickoffItemOut, status_code=201)
def create_kickoff_item(
    eid: int,
    data: KickoffItemIn,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles(*STAFF)),
):
    e = load_engagement(db, user, eid)
    k = KickoffItem(
        engagement_id=e.id,
        item=data.item,
        owner_id=data.owner_id,
        due_date=data.due_date,
        status=data.status,
        evidence_file=data.evidence_file,
    )
    db.add(k)
    db.flush()
    audit.log(db, user, "kickoff_item_created", "kickoff_item", k.id, data.item)
    db.commit()
    return _kickoff_out(k)


@router.patch("/{kid}", response_model=KickoffItemOut)
def update_kickoff_item(
    eid: int,
    kid: int,
    data: KickoffItemUpdate,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles(*STAFF)),
):
    load_engagement(db, user, eid)
    k = db.get(KickoffItem, kid)
    if not k or k.engagement_id != eid:
        raise HTTPException(404, "Item kickoff tidak ditemukan")
    changes = data.model_dump(exclude_unset=True)
    for field, value in changes.items():
        if value is not None:
            setattr(k, field, value)
    k.version += 1
    audit.log(db, user, "kickoff_item_updated", "kickoff_item", k.id, ", ".join(changes))
    db.commit()
    return _kickoff_out(k)


@router.delete("/{kid}", status_code=204)
def delete_kickoff_item(
    eid: int,
    kid: int,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles(*STAFF)),
):
    load_engagement(db, user, eid)
    k = db.get(KickoffItem, kid)
    if not k or k.engagement_id != eid:
        raise HTTPException(404, "Item kickoff tidak ditemukan")
    db.delete(k)
    audit.log(db, user, "kickoff_item_deleted", "kickoff_item", kid, "")
    db.commit()
    return None
