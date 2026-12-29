import json
from datetime import date

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import delete, insert, select
from sqlalchemy.orm import Session

from .. import audit
from ..assignment_service import find_member_conflicts
from ..database import get_db
from ..deps import (
    STAFF,
    accessible_engagements,
    current_user,
    load_engagement,
    require_roles,
)
from ..models import Engagement, KickoffItem, User, engagement_members, utcnow
from ..notes_service import ensure_personal_note, ensure_team_note
from ..schemas import EngagementIn, EngagementStatusIn, EngagementUpdate, MembersIn

router = APIRouter(prefix="/api/engagements", tags=["engagements"])


def eng_out(e: Engagement) -> dict:
    today = date.today()
    findings = list(e.findings)
    total = len(findings)
    approved = sum(1 for f in findings if f.review_status == "approved")
    score = round((approved / total) * 100) if total else 0
    return {
        "id": e.id, "name": e.name, "client": e.client, "scope": e.scope,
        "start_date": e.start_date, "end_date": e.end_date, "roe_text": e.roe_text,
        "roe_approved": e.roe_approved,
        "roe_approved_by": e.roe_approved_by.username if e.roe_approved_by else None,
        "roe_approved_at": e.roe_approved_at,
        "roe_approvals": {
            "project_manager": {
                "approved": bool(e.roe_project_manager_approved_by_id),
                "approved_at": e.roe_project_manager_approved_at,
            },
            "engineer_head_offensive_security": {
                "approved": bool(e.roe_head_approved_by_id),
                "approved_at": e.roe_head_approved_at,
            },
        },         "status": e.status,
        "brand_name": e.brand_name, "brand_color": e.brand_color, "brand_logo": e.brand_logo,
        "classification": e.classification,
        "in_window": e.start_date <= today <= e.end_date,
        "members": [{"id": m.id, "username": m.username, "full_name": m.full_name} for m in e.members],
        "finding_count": total,
        "readiness_score": score,
        "readiness_approved": approved,
        "readiness_total": total,
    }


@router.get("")
def list_engagements(db: Session = Depends(get_db), user: User = Depends(current_user),
                     search: str | None = Query(None, min_length=1, max_length=200),
                     status: str | None = Query(None),
                     sort_by: str = Query("id", pattern="^(id|name|client|status|created_at)$"),
                     sort_dir: str = Query("desc", pattern="^(asc|desc)$"),
                     limit: int = Query(100, ge=1, le=1000),
                     offset: int = Query(0, ge=0)):
    rows = accessible_engagements(db, user)
    if search:
        needle = search.lower()
        rows = [e for e in rows if needle in e.name.lower() or needle in e.client.lower()]
    if status:
        rows = [e for e in rows if e.status == status]
    reverse = sort_dir == "desc"
    rows.sort(key=lambda e: getattr(e, sort_by), reverse=reverse)
    return [eng_out(e) for e in rows[offset:offset + limit]]


@router.post("", status_code=201)
def create_engagement(data: EngagementIn, db: Session = Depends(get_db),
                      user: User = Depends(require_roles(*STAFF))):
    e = Engagement(**data.model_dump(), created_by_id=user.id)
    db.add(e)
    db.flush()
    ensure_team_note(db, e, user)  # catatan tim dari templat catatan default
    audit.log(db, user, "engagement_created", "engagement", e.id, e.name)
    db.commit()
    return eng_out(e)


@router.get("/{eid}")
def get_engagement(eid: int, db: Session = Depends(get_db), user: User = Depends(current_user)):
    return eng_out(load_engagement(db, user, eid))


@router.patch("/{eid}")
def update_engagement(eid: int, data: EngagementUpdate, db: Session = Depends(get_db),
                      user: User = Depends(require_roles(*STAFF))):
    e = load_engagement(db, user, eid)
    changes = data.model_dump(exclude_unset=True)
    changes = {k: v for k, v in changes.items() if v is not None}
    sensitive = [k for k in ("scope", "roe_text") if k in changes and changes[k] != getattr(e, k)]
    if sensitive and e.status == "completed":
        raise HTTPException(409, "Ruang lingkup/RoE tidak dapat diubah pada engagement yang selesai")
    for k, v in changes.items():
        setattr(e, k, v)
    if e.end_date < e.start_date:
        db.rollback()
        raise HTTPException(422, "Tanggal selesai tidak boleh sebelum tanggal mulai")
    if sensitive and (e.roe_approved or e.roe_project_manager_approved_by_id or e.roe_head_approved_by_id):
        e.roe_approved, e.roe_approved_by_id, e.roe_approved_at = False, None, None
        e.roe_project_manager_approved_by_id = e.roe_head_approved_by_id = None
        e.roe_project_manager_approved_at = e.roe_head_approved_at = None
        if e.status == "active":
            e.status = "draft"  # pengujian dijeda hingga RoE disetujui ulang
        audit.log(db, user, "roe_approval_reset", "engagement", e.id, "scope/RoE berubah")
    audit.log(db, user, "engagement_updated", "engagement", e.id, ", ".join(changes))
    db.commit()
    return eng_out(e)


@router.put("/{eid}/members")
def set_members(eid: int, data: MembersIn, db: Session = Depends(get_db),
                user: User = Depends(require_roles("lead", "reviewer"))):
    e = load_engagement(db, user, eid)
    users = db.query(User).filter(User.id.in_(data.user_ids), User.is_active.is_(True)).all()
    desired_ids = {u.id for u in users}
    existing_ids = set(db.execute(
        select(engagement_members.c.user_id).where(engagement_members.c.engagement_id == e.id)
    ).scalars().all())
    new_ids = desired_ids - existing_ids
    conflicts = {uid: find_member_conflicts(db, e, uid) for uid in sorted(new_ids)}
    conflict_ids = [uid for uid, items in conflicts.items() if items]
    if conflict_ids and not data.force:
        names = ", ".join(u.username for u in users if u.id in conflict_ids)
        raise HTTPException(
            409,
            f"Bentrok jadwal untuk anggota baru: {names}. Gunakan force=true dan override_reason untuk memaksa.",
        )
    if conflict_ids and data.force and not data.override_reason.strip():
        raise HTTPException(422, "override_reason wajib diisi saat memaksa penugasan yang bentrok")

    remove_ids = existing_ids - desired_ids
    if remove_ids:
        db.execute(delete(engagement_members).where(
            engagement_members.c.engagement_id == e.id,
            engagement_members.c.user_id.in_(remove_ids),
        ))
    for uid in sorted(new_ids):
        user_conflicts = conflicts.get(uid) or []
        db.execute(insert(engagement_members).values(
            engagement_id=e.id,
            user_id=uid,
            conflict_warning=bool(user_conflicts),
            conflict_override_reason=data.override_reason.strip() if data.force and user_conflicts else "",
            conflict_details=json.dumps(user_conflicts, separators=(",", ":")) if user_conflicts else "",
            added_by_id=user.id,
            added_at=utcnow(),
        ))
    for member in users:
        if member.role == "tester":  # tiap penguji otomatis mendapat catatan pribadi dari templat default
            ensure_personal_note(db, e, member, user)
    for uid in conflict_ids:
        audit.log(db, user, "member_conflict_override", "engagement", e.id,
                  f"user:{uid}; reason:{data.override_reason.strip()}; "
                  f"conflicts:{','.join(c['type'] for c in conflicts[uid])}")
    audit.log(db, user, "members_set", "engagement", e.id, ",".join(u.username for u in users))
    db.commit()
    db.expire(e, ["members"])
    return eng_out(e)


@router.post("/{eid}/roe/approve")
def approve_roe(eid: int, db: Session = Depends(get_db),
                user: User = Depends(require_roles("lead", "reviewer"))):
    e = load_engagement(db, user, eid)
    if not e.scope.strip() or not e.roe_text.strip():
        raise HTTPException(409, "Ruang lingkup dan RoE harus diisi sebelum disetujui")
    now = utcnow()
    if user.role == "lead":
        e.roe_project_manager_approved_by_id, e.roe_project_manager_approved_at = user.id, now
        role_label = "project_manager"
    else:
        e.roe_head_approved_by_id, e.roe_head_approved_at = user.id, now
        role_label = "engineer_head_offensive_security"
    e.roe_approved = bool(e.roe_project_manager_approved_by_id and e.roe_head_approved_by_id)
    e.roe_approved_by_id, e.roe_approved_at = user.id, now
    audit.log(db, user, "roe_approved", "engagement", e.id, role_label)
    db.commit()
    return eng_out(e)


@router.post("/{eid}/status")
def set_status(eid: int, data: EngagementStatusIn, db: Session = Depends(get_db),
               user: User = Depends(require_roles(*STAFF))):
    e = load_engagement(db, user, eid)
    allowed = {"draft": ("active",), "active": ("completed", "draft"), "completed": ("active",)}
    if data.status == e.status:
        return eng_out(e)
    if data.status not in allowed[e.status]:
        raise HTTPException(409, f"Transisi {e.status} -> {data.status} tidak diizinkan")
    if data.status == "active" and not e.roe_approved:
        raise HTTPException(409, "Pengujian hanya dapat dimulai setelah RoE disetujui")
    if data.status == "active":
        pending_kickoff = db.query(KickoffItem).filter(
            KickoffItem.engagement_id == e.id,
            KickoffItem.status.notin_(("done", "n_a")),
        ).count()
        if pending_kickoff:
            raise HTTPException(409, "Kickoff checklist masih memiliki item yang belum selesai")
    audit.log(db, user, "engagement_status", "engagement", e.id, f"{e.status}->{data.status}")
    e.status = data.status
    db.commit()
    return eng_out(e)
