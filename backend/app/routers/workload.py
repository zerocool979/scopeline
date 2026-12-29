from datetime import date, timedelta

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
    Assignment,
    Engagement,
    Skill,
    TesterUnavailability,
    User,
    UserSkill,
    utcnow,
)
from ..schemas import (
    WeeklyWorkloadOut,
    WeeklyWorkloadUser,
    WeeklyWorkloadWeek,
    WorkloadEntry,
    WorkloadMatrixOut,
)

router = APIRouter(prefix="/api/engagements/{eid}/workload", tags=["workload"])


@router.get("", response_model=WorkloadMatrixOut)
def get_workload_matrix(
    eid: int,
    db: Session = Depends(get_db),
    user: User = Depends(current_user),
    assignee_id: int | None = Query(None),
):
    load_engagement(db, user, eid)

    # Ambil semua assignment aktif per engagement
    q = db.query(Assignment).filter(Assignment.engagement_id == eid)
    if assignee_id is not None:
        q = q.filter(Assignment.assignee_id == assignee_id)
    assignments = q.all()

    # Grup per assignee
    user_assignments: dict[int, list[Assignment]] = {}
    for a in assignments:
        user_assignments.setdefault(a.assignee_id, []).append(a)

    # Ambil semua user yang terlibat
    user_ids = list(user_assignments.keys())
    users = db.query(User).filter(User.id.in_(user_ids)).all() if user_ids else []
    user_map = {u.id: u for u in users}

    # Ambil skills per user
    user_skills_q = db.query(UserSkill).filter(UserSkill.user_id.in_(user_ids)).all() if user_ids else []
    user_skill_map: dict[int, list[str]] = {}
    if user_skills_q:
        skill_ids = list({us.skill_id for us in user_skills_q})
        skills = db.query(Skill).filter(Skill.id.in_(skill_ids)).all() if skill_ids else []
        skill_map = {s.id: s.name for s in skills}
        for us in user_skills_q:
            user_skill_map.setdefault(us.user_id, []).append(skill_map.get(us.skill_id, "unknown"))

    entries: list[WorkloadEntry] = []
    for uid, assns in user_assignments.items():
        u = user_map.get(uid)
        if not u:
            continue
        total_capacity = sum(a.capacity_pct for a in assns)
        assigned = len(assns)
        available = max(0, 100 - total_capacity)
        over_allocated = total_capacity > 100
        entries.append(
            WorkloadEntry(
                user_id=uid,
                user_name=u.username,
                user_role=u.role,
                total_capacity_pct=total_capacity,
                assigned_capacity_pct=assigned,
                available_capacity_pct=available,
                over_allocated=over_allocated,
                assignment_count=assigned,
                skills=user_skill_map.get(uid, []),
            )
        )

    entries.sort(key=lambda e: e.user_name)
    return WorkloadMatrixOut(engagement_id=eid, entries=entries)


@router.get("/weekly", response_model=WeeklyWorkloadOut)
def get_weekly_workload(
    eid: int,
    db: Session = Depends(get_db),
    user: User = Depends(current_user),
    weeks: int = Query(4, ge=1, le=12),
    start: date | None = Query(None),
):
    load_engagement(db, user, eid)
    today = date.today()
    anchor = start or today
    first_monday = anchor - timedelta(days=anchor.weekday())
    week_starts = [first_monday + timedelta(days=7 * i) for i in range(weeks)]
    last_end = week_starts[-1] + timedelta(days=6)

    assignments = db.query(Assignment).filter(
        Assignment.engagement_id == eid,
        Assignment.due_date.isnot(None),
        Assignment.due_date >= first_monday,
        Assignment.due_date <= last_end,
    ).all()

    user_ids = sorted({a.assignee_id for a in assignments})
    users = db.query(User).filter(User.id.in_(user_ids)).all() if user_ids else []
    user_map = {u.id: u for u in users}
    unavail = db.query(TesterUnavailability).filter(
        TesterUnavailability.user_id.in_(user_ids),
        TesterUnavailability.end_date >= first_monday,
        TesterUnavailability.start_date <= last_end,
    ).all() if user_ids else []
    unavail_days: dict[int, set[date]] = {}
    for u in unavail:
        d = max(u.start_date, first_monday)
        end = min(u.end_date, last_end)
        while d <= end:
            unavail_days.setdefault(u.user_id, set()).add(d)
            d += timedelta(days=1)

    entries: list[WeeklyWorkloadUser] = []
    for uid in user_ids:
        u = user_map.get(uid)
        if not u:
            continue
        mine = [a for a in assignments if a.assignee_id == uid]
        buckets: list[WeeklyWorkloadWeek] = []
        for ws in week_starts:
            we = ws + timedelta(days=6)
            in_week = [a for a in mine if ws <= a.due_date <= we]
            allocated = sum(a.capacity_pct for a in in_week)
            buckets.append(WeeklyWorkloadWeek(
                week_start=ws,
                week_end=we,
                allocated_pct=allocated,
                assignments=len(in_week),
                over_allocated=allocated > 100,
            ))
        days = unavail_days.get(uid, set())
        entries.append(WeeklyWorkloadUser(
            user_id=uid,
            user_name=u.username,
            user_role=u.role,
            max_allocated_pct=max(b.allocated_pct for b in buckets),
            unavailability_days=len(days),
            weeks=buckets,
        ))
    entries.sort(key=lambda e: (-e.max_allocated_pct, e.user_name))
    return WeeklyWorkloadOut(engagement_id=eid, weeks=weeks, entries=entries)
