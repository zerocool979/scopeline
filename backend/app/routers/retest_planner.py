"""Tahap 8 (Fase 4): Retest Round Planner dan Delta Report tren/SLA.

- GET /api/engagements/{eid}/retest-plan  — rencana ronde per temuan:
  status, ronde terakhir, verdict, assignee, jadwal rencana, checklist.
- GET /api/engagements/{eid}/retest-delta  — tren per ronde dari matriks
  verifikasi dan SLA penutupan temuan (hari sampai lulus retest).
"""
from datetime import date
from statistics import median

from fastapi import APIRouter, Depends
from sqlalchemy import func
from sqlalchemy.orm import Session

from ..database import get_db
from ..deps import accessible_engagements, current_user
from ..models import Engagement, Finding, FixVerificationMatrix, RegressionCheck, Retest, User

router = APIRouter(prefix="/api/engagements/{eid}", tags=["retest_planner"])

VERDICT_LABELS = ("passed", "failed", "partial", "regression")
OPEN_STATUSES = ("open", "fixed", "retest_passed", "false_positive", "accepted_risk", "duplicate")


def _load_engagement(db: Session, user: User, eid: int) -> Engagement:
    engs = accessible_engagements(db, user)
    for e in engs:
        if e.id == eid:
            return e
    from fastapi import HTTPException

    raise HTTPException(404, "Engagement tidak ditemukan")


def _checklist(r: Retest) -> list[dict]:
    import json

    try:
        data = json.loads(r.checklist) if r.checklist else []
    except (TypeError, ValueError):
        data = []
    return data if isinstance(data, list) else []


@router.get("/retest-plan")
def retest_plan(eid: int, db: Session = Depends(get_db), user: User = Depends(current_user)):
    _load_engagement(db, user, eid)
    findings = (db.query(Finding).filter(Finding.engagement_id == eid)
                .order_by(Finding.number.asc()).all())
    pending_by_finding: dict[int, int] = {}
    for cid, cnt in (
        db.query(RegressionCheck.finding_id, func.count(RegressionCheck.id))
        .join(Finding, RegressionCheck.finding_id == Finding.id)
        .filter(Finding.engagement_id == eid, RegressionCheck.status == "pending")
        .group_by(RegressionCheck.finding_id).all()
    ):
        pending_by_finding[cid] = cnt
    rows = []
    for f in findings:
        retests = sorted(f.retests, key=lambda r: r.round_no)
        last = retests[-1] if retests else None
        rows.append({
            "finding_id": f.id, "code": f"F-{f.number:03d}", "title": f.title,
            "severity": f.severity, "status": f.status,
            "rounds": len(retests),
            "last_verdict": last.result if last else None,
            "last_tested_at": last.tested_at if last else None,
            "planned_at": last.planned_at if last else None,
            "assignee_id": last.tester_id if last else f.created_by_id,
            "checklist": _checklist(last) if last else [],
            "checklist_done": sum(1 for c in _checklist(last) if c.get("done")) if last else 0,
            "pending_regression_checks": pending_by_finding.get(f.id, 0),
            "needs_retest": f.status in ("open", "fixed"),
        })
    return {"engagement_id": eid, "items": rows,
            "summary": {
                "total": len(rows),
                "needs_retest": sum(1 for r in rows if r["needs_retest"]),
                "passed": sum(1 for r in rows if r["status"] == "retest_passed"),
                "planned": sum(1 for r in rows if r["planned_at"]),
            }}


@router.get("/retest-delta")
def retest_delta(eid: int, db: Session = Depends(get_db), user: User = Depends(current_user)):
    _load_engagement(db, user, eid)
    findings = db.query(Finding).filter(Finding.engagement_id == eid).all()
    fids = [f.id for f in findings]
    by_id = {f.id: f for f in findings}

    matrix = (db.query(FixVerificationMatrix)
              .filter(FixVerificationMatrix.engagement_id == eid)
              .order_by(FixVerificationMatrix.round_no.asc()).all()) if fids else []
    max_round = max((m.round_no for m in matrix), default=0)
    trend = []
    for rno in range(1, max_round + 1):
        rows = [m for m in matrix if m.round_no == rno]
        verdicts = {v: sum(1 for m in rows if m.verdict == v) for v in VERDICT_LABELS}
        trend.append({"round_no": rno, **verdicts, "total": len(rows)})

    # SLA penutupan: hari dari temuan dibuat sampai ronde retest terakhir yang lulus.
    closed = []
    for f in findings:
        passed = [r for r in f.retests if r.result == "passed"]
        if not passed or f.created_at is None:
            continue
        last_pass = max(passed, key=lambda r: (r.round_no, r.tested_at))
        days = (last_pass.tested_at - f.created_at.date()).days
        closed.append({
            "finding_id": f.id, "code": f"F-{f.number:03d}", "title": f.title,
            "severity": f.severity, "rounds": len(f.retests), "days_to_close": max(days, 0),
        })
    days_list = sorted(c["days_to_close"] for c in closed)
    today = date.today()
    overdue = [
        {"finding_id": f.id, "code": f"F-{f.number:03d}", "title": f.title,
         "due_date": f.due_date.isoformat() if f.due_date else None}
        for f in findings
        if f.status in ("open", "fixed") and f.due_date and f.due_date < today
    ]
    by_id_map = {f.id: f for f in findings}
    unresolved = [f for f in findings if f.status in ("open", "fixed")]
    return {
        "engagement_id": eid,
        "trend": trend,
        "sla": {
            "closed_count": len(closed),
            "avg_days_to_close": round(sum(days_list) / len(days_list), 1) if days_list else None,
            "median_days_to_close": median(days_list) if days_list else None,
            "open_count": len(unresolved),
            "overdue_count": len(overdue),
            "overdue": overdue,
        },
        "closed": closed,
    }
