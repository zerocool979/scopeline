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
    Assignment,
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
    SkillMatchEntry,
    SkillMatchOut,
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


@router.get("/match", response_model=SkillMatchOut)
def match_skills(
    engagement_id: int | None = Query(None),
    skill_ids: str | None = Query(None),
    limit: int = Query(10, ge=1, le=50),
    db: Session = Depends(get_db),
    user: User = Depends(current_user),
):
    wanted: list[int] = []
    if skill_ids:
        try:
            wanted = [int(x) for x in skill_ids.split(",") if x.strip()]
        except ValueError:
            raise HTTPException(422, "skill_ids harus berupa daftar angka dipisah koma")
    if engagement_id is not None:
        load_engagement(db, user, engagement_id)
    weight = {"beginner": 1, "intermediate": 2, "expert": 3}
    skill_names = {s.id: s.name for s in db.query(Skill).all()}
    users = (
        db.query(User)
        .filter(User.is_active.is_(True), User.role.in_(("tester", "lead", "reviewer")))
        .all()
    )
    user_skills = db.query(UserSkill).all()
    by_user: dict[int, list[UserSkill]] = {}
    for us in user_skills:
        by_user.setdefault(us.user_id, []).append(us)
    load_q = db.query(Assignment)
    if engagement_id is not None:
        load_q = load_q.filter(Assignment.engagement_id == engagement_id)
    loads: dict[int, int] = {}
    for a in load_q.all():
        loads[a.assignee_id] = loads.get(a.assignee_id, 0) + a.capacity_pct

    entries: list[SkillMatchEntry] = []
    for u in users:
        mine = by_user.get(u.id, [])
        if wanted:
            relevant = [us for us in mine if us.skill_id in wanted]
            score = sum(weight.get(us.proficiency, 1) for us in relevant)
        else:
            relevant = mine
            score = sum(weight.get(us.proficiency, 1) for us in mine)
        matched = [skill_names.get(us.skill_id, f"skill#{us.skill_id}") for us in relevant]
        pct = loads.get(u.id, 0)
        entries.append(SkillMatchEntry(
            user_id=u.id,
            user_name=u.username,
            user_role=u.role,
            score=score,
            matched_skills=matched,
            current_load_pct=pct,
            available=pct <= 100,
        ))
    entries.sort(key=lambda e: (-e.score, e.current_load_pct, e.user_name))
    return SkillMatchOut(
        engagement_id=engagement_id,
        skill_ids=wanted,
        entries=entries[:limit],
    )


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
