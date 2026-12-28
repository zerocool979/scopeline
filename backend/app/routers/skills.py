from datetime import UTC, datetime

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
    ApprovalDelegation,
    Engagement,
    Skill,
    Substitution,
    User,
    UserSkill,
    utcnow,
)
from ..schemas import (
    ApprovalDelegationIn,
    ApprovalDelegationOut,
    ApprovalDelegationUpdate,
    SkillIn,
    SkillOut,
    SkillUpdate,
    SubstitutionIn,
    SubstitutionOut,
    SubstitutionUpdate,
    UserSkillIn,
    UserSkillOut,
    UserSkillUpdate,
    UserSkillWithSkill,
)

router = APIRouter(prefix="/api/skills", tags=["skills"])


# ---------- Skills ----------
@router.get("", response_model=list[SkillOut])
def list_skills(
    db: Session = Depends(get_db),
    user: User = Depends(current_user),
    category: str | None = Query(None),
):
    q = db.query(Skill)
    if category:
        q = q.filter(Skill.category == category)
    return [SkillOut.model_validate(s) for s in q.order_by(Skill.name.asc()).all()]


@router.post("", response_model=SkillOut, status_code=201)
def create_skill(
    data: SkillIn,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles(*STAFF)),
):
    existing = db.query(Skill).filter(Skill.name == data.name).first()
    if existing:
        raise HTTPException(409, "Skill sudah ada")
    s = Skill(
        name=data.name,
        category=data.category,
        description=data.description,
    )
    db.add(s)
    db.flush()
    audit.log(db, user, "skill_created", "skill", s.id, data.name)
    db.commit()
    return SkillOut.model_validate(s)


# ---------- User Skills ----------
@router.get("/users", response_model=list[UserSkillWithSkill])
def list_user_skills(
    db: Session = Depends(get_db),
    user: User = Depends(current_user),
    user_id: int | None = Query(None),
    skill_id: int | None = Query(None),
):
    q = db.query(UserSkill)
    if user_id is not None:
        q = q.filter(UserSkill.user_id == user_id)
    if skill_id is not None:
        q = q.filter(UserSkill.skill_id == skill_id)
    rows = q.all()
    result = []
    for us in rows:
        out = UserSkillWithSkill.model_validate(us)
        out.skill = SkillOut.model_validate(us.skill)
        result.append(out)
    return result


@router.post("/users", response_model=UserSkillOut, status_code=201)
def create_user_skill(
    data: UserSkillIn,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles(*STAFF)),
):
    existing = (
        db.query(UserSkill)
        .filter(UserSkill.user_id == data.user_id, UserSkill.skill_id == data.skill_id)
        .first()
    )
    if existing:
        raise HTTPException(409, "User sudah memiliki skill ini")
    us = UserSkill(
        user_id=data.user_id,
        skill_id=data.skill_id,
        proficiency=data.proficiency,
    )
    db.add(us)
    db.flush()
    audit.log(db, user, "user_skill_created", "user_skill", us.id, f"user:{data.user_id} skill:{data.skill_id}")
    db.commit()
    return UserSkillOut.model_validate(us)


@router.get("/users/{us_id}", response_model=UserSkillOut)
def get_user_skill(us_id: int, db: Session = Depends(get_db), user: User = Depends(current_user)):
    us = db.get(UserSkill, us_id)
    if not us:
        raise HTTPException(404, "User skill tidak ditemukan")
    out = UserSkillOut.model_validate(us)
    out.skill = SkillOut.model_validate(us.skill)
    return out


@router.patch("/users/{us_id}", response_model=UserSkillOut)
def update_user_skill(
    us_id: int,
    data: UserSkillUpdate,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles(*STAFF)),
):
    us = db.get(UserSkill, us_id)
    if not us:
        raise HTTPException(404, "User skill tidak ditemukan")
    changes = data.model_dump(exclude_unset=True)
    for field, value in changes.items():
        if value is not None:
            setattr(us, field, value)
    audit.log(db, user, "user_skill_updated", "user_skill", us_id, ", ".join(changes))
    db.commit()
    return UserSkillOut.model_validate(us)


@router.delete("/users/{us_id}", status_code=204)
def delete_user_skill(us_id: int, db: Session = Depends(get_db), user: User = Depends(require_roles(*STAFF))):
    us = db.get(UserSkill, us_id)
    if not us:
        raise HTTPException(404, "User skill tidak ditemukan")
    db.delete(us)
    audit.log(db, user, "user_skill_deleted", "user_skill", us_id, "")
    db.commit()
    return None


@router.get("/{sid}", response_model=SkillOut)
def get_skill(sid: int, db: Session = Depends(get_db), user: User = Depends(current_user)):
    s = db.get(Skill, sid)
    if not s:
        raise HTTPException(404, "Skill tidak ditemukan")
    return SkillOut.model_validate(s)


@router.patch("/{sid}", response_model=SkillOut)
def update_skill(
    sid: int,
    data: SkillUpdate,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles(*STAFF)),
):
    s = db.get(Skill, sid)
    if not s:
        raise HTTPException(404, "Skill tidak ditemukan")
    changes = data.model_dump(exclude_unset=True)
    for field, value in changes.items():
        if value is not None:
            setattr(s, field, value)
    audit.log(db, user, "skill_updated", "skill", sid, ", ".join(changes))
    db.commit()
    return SkillOut.model_validate(s)


@router.delete("/{sid}", status_code=204)
def delete_skill(sid: int, db: Session = Depends(get_db), user: User = Depends(require_roles(*STAFF))):
    s = db.get(Skill, sid)
    if not s:
        raise HTTPException(404, "Skill tidak ditemukan")
    db.delete(s)
    audit.log(db, user, "skill_deleted", "skill", sid, "")
    db.commit()
    return None
