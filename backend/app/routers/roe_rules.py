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
    RoERule,
    User,
    utcnow,
)
from ..schemas import (
    RoERuleIn,
    RoERuleOut,
    RoERuleUpdate,
)

router = APIRouter(prefix="/api/engagements/{eid}/roe-rules", tags=["roe_rules"])


@router.get("", response_model=RoERuleOut)
def get_roe_rule(eid: int, db: Session = Depends(get_db), user: User = Depends(current_user)):
    load_engagement(db, user, eid)
    rule = db.query(RoERule).filter(RoERule.engagement_id == eid).first()
    if not rule:
        raise HTTPException(404, "Aturan RoE belum ada")
    return RoERuleOut.model_validate(rule)


@router.post("", response_model=RoERuleOut, status_code=201)
def create_roe_rule(
    eid: int,
    data: RoERuleIn,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles(*STAFF)),
):
    e = load_engagement(db, user, eid)
    existing = db.query(RoERule).filter(RoERule.engagement_id == eid).first()
    if existing:
        raise HTTPException(409, "Aturan RoE sudah ada")
    rule = RoERule(
        engagement_id=e.id,
        active_hours=data.active_hours,
        ip_allowlist=data.ip_allowlist,
        prohibited_targets=data.prohibited_targets,
        auto_enforcement=data.auto_enforcement,
        created_by_id=user.id,
    )
    db.add(rule)
    db.flush()
    audit.log(db, user, "roe_rule_created", "roe_rule", rule.id, "")
    db.commit()
    return RoERuleOut.model_validate(rule)


@router.patch("", response_model=RoERuleOut)
def update_roe_rule(
    eid: int,
    data: RoERuleUpdate,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles(*STAFF)),
):
    e = load_engagement(db, user, eid)
    rule = db.query(RoERule).filter(RoERule.engagement_id == eid).first()
    if not rule:
        raise HTTPException(404, "Aturan RoE belum ada")
    changes = data.model_dump(exclude_unset=True)
    for field, value in changes.items():
        if value is not None:
            setattr(rule, field, value)
    rule.version += 1
    audit.log(db, user, "roe_rule_updated", "roe_rule", rule.id, ", ".join(changes))
    db.commit()
    return RoERuleOut.model_validate(rule)
