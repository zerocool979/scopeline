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
    Asset,
    Engagement,
    User,
    utcnow,
)
from ..schemas import (
    AssetIn,
    AssetOut,
    AssetUpdate,
)

router = APIRouter(prefix="/api/engagements/{eid}/assets", tags=["assets"])


@router.get("", response_model=list[AssetOut])
def list_assets(
    eid: int,
    db: Session = Depends(get_db),
    user: User = Depends(current_user),
    in_scope: bool | None = Query(None),
    asset_type: str | None = Query(None),
):
    load_engagement(db, user, eid)
    q = db.query(Asset).filter(Asset.engagement_id == eid)
    if in_scope is not None:
        q = q.filter(Asset.in_scope == in_scope)
    if asset_type:
        q = q.filter(Asset.asset_type == asset_type)
    return [AssetOut.model_validate(a) for a in q.order_by(Asset.id.asc()).all()]


@router.post("", response_model=AssetOut, status_code=201)
def create_asset(
    eid: int,
    data: AssetIn,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles(*STAFF)),
):
    e = load_engagement(db, user, eid)
    a = Asset(
        engagement_id=e.id,
        name=data.name,
        asset_type=data.asset_type,
        value=data.value,
        in_scope=data.in_scope,
        owner_id=data.owner_id,
        environment=data.environment,
        criticality=data.criticality,
        last_tested=data.last_tested,
        linked_finding_id=data.linked_finding_id,
    )
    db.add(a)
    db.flush()
    audit.log(db, user, "asset_created", "asset", a.id, data.name)
    db.commit()
    return AssetOut.model_validate(a)


@router.patch("/{aid}", response_model=AssetOut)
def update_asset(
    eid: int,
    aid: int,
    data: AssetUpdate,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles(*STAFF)),
):
    load_engagement(db, user, eid)
    a = db.get(Asset, aid)
    if not a or a.engagement_id != eid:
        raise HTTPException(404, "Asset tidak ditemukan")
    changes = data.model_dump(exclude_unset=True)
    for field, value in changes.items():
        if value is not None:
            setattr(a, field, value)
    audit.log(db, user, "asset_updated", "asset", aid, ", ".join(changes))
    db.commit()
    return AssetOut.model_validate(a)


@router.delete("/{aid}", status_code=204)
def delete_asset(eid: int, aid: int, db: Session = Depends(get_db), user: User = Depends(require_roles(*STAFF))):
    load_engagement(db, user, eid)
    a = db.get(Asset, aid)
    if not a or a.engagement_id != eid:
        raise HTTPException(404, "Asset tidak ditemukan")
    db.delete(a)
    audit.log(db, user, "asset_deleted", "asset", aid, "")
    db.commit()
    return None
