from datetime import date, timedelta

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from ..database import get_db
from ..deps import current_user, load_engagement
from ..models import Ticket, User
from ..schemas import BurndownOut, BurndownPoint, VelocityOut, VelocityWeek

router = APIRouter(prefix="/api/engagements/{eid}", tags=["tracker"])


@router.get("/burndown", response_model=BurndownOut)
def get_burndown(
    eid: int,
    db: Session = Depends(get_db),
    user: User = Depends(current_user),
    days: int = Query(14, ge=1, le=90),
):
    load_engagement(db, user, eid)
    today = date.today()
    start = today - timedelta(days=days - 1)
    tickets = [t for t in db.query(Ticket).filter(Ticket.engagement_id == eid).all() if t.status != "cancelled"]
    total = len(tickets)
    points: list[BurndownPoint] = []
    for i in range(days):
        d = start + timedelta(days=i)
        created = sum(1 for t in tickets if t.created_at and t.created_at.date() <= d)
        completed = sum(1 for t in tickets if t.status == "done" and t.closed_at and t.closed_at.date() <= d)
        remaining = max(0, created - completed)
        ideal = round(max(0.0, total * (1 - i / max(1, days - 1))), 2)
        points.append(BurndownPoint(date=d, remaining=remaining, completed=completed, ideal=ideal))
    return BurndownOut(engagement_id=eid, days=days, total_tickets=total, points=points)


@router.get("/velocity", response_model=VelocityOut)
def get_velocity(
    eid: int,
    db: Session = Depends(get_db),
    user: User = Depends(current_user),
    weeks: int = Query(6, ge=1, le=26),
):
    load_engagement(db, user, eid)
    today = date.today()
    current_monday = today - timedelta(days=today.weekday())
    done = db.query(Ticket).filter(Ticket.engagement_id == eid, Ticket.status == "done").all()
    items: list[VelocityWeek] = []
    for i in range(weeks - 1, -1, -1):
        ws = current_monday - timedelta(days=7 * i)
        we = ws + timedelta(days=6)
        completed = sum(
            1 for t in done
            if t.closed_at and ws <= t.closed_at.date() <= we
        )
        items.append(VelocityWeek(week_start=ws, week_end=we, completed=completed))
    total = sum(w.completed for w in items)
    return VelocityOut(
        engagement_id=eid,
        weeks=weeks,
        total_completed=total,
        average_per_week=round(total / weeks, 2),
        items=items,
    )
