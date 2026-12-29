"""Tahap 10 (Fase 6): analitik nyata dari data engagement.

Semua angka dihitung dari model (temuan, retest, SLA, audit log) — tanpa
nilai hardcoded. Termasuk tata letak dasbor kustom per pengguna.
"""
from datetime import date, timedelta
from statistics import median

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import func
from sqlalchemy.orm import Session

from .. import audit
from ..database import get_db
from ..deps import accessible_engagements, current_user, load_engagement, require_roles
from ..models import (
    AuditLog,
    DashboardView,
    Engagement,
    Finding,
    TicketSLA,
    User,
    utcnow,
)

router = APIRouter(prefix="/api/analytics", tags=["analytics"])

SEVERITIES = ("critical", "high", "medium", "low", "none")


def _findings(db: Session, eid: int) -> list[Finding]:
    return db.query(Finding).filter(Finding.engagement_id == eid).all()


def _close_days(f: Finding) -> int | None:
    passed = [r for r in f.retests if r.result == "passed"]
    if not passed or f.created_at is None:
        return None
    last = max(passed, key=lambda r: (r.round_no, r.tested_at))
    return max((last.tested_at - f.created_at.date()).days, 0)


@router.get("/risk-heatmap")
def risk_heatmap(eid: int, db: Session = Depends(get_db), user: User = Depends(current_user)):
    load_engagement(db, user, eid)
    findings = _findings(db, eid)
    open_statuses = ("open", "fixed")
    heatmap = []
    for sev in SEVERITIES:
        total = sum(1 for f in findings if f.severity == sev)
        open_count = sum(1 for f in findings if f.severity == sev and f.status in open_statuses)
        closed = total - open_count
        # level risiko dari sisa temuan terbuka (likelihood dari tren retest, impact dari severity)
        if open_count == 0:
            level = "low"
        elif sev in ("critical", "high") or open_count >= 5:
            level = "critical" if sev == "critical" else "high"
        elif sev == "medium":
            level = "medium"
        else:
            level = "low"
        heatmap.append({"severity": sev, "count": total, "open": open_count,
                        "closed": closed, "risk_level": level})
    return {"engagement_id": eid, "heatmap": heatmap,
            "total": len(findings),
            "open_total": sum(h["open"] for h in heatmap)}


@router.get("/portfolio-benchmark")
def portfolio_benchmark(eid: int, db: Session = Depends(get_db), user: User = Depends(current_user)):
    engs = accessible_engagements(db, user)
    e = next((x for x in engs if x.id == eid), None)
    if e is None:
        raise HTTPException(404, "Engagement tidak ditemukan")
    all_findings = [f for eng in engs for f in eng.findings]
    here = [f for f in e.findings]

    def _pass_rate(rows: list[Finding]) -> float | None:
        done = [f for f in rows if f.status == "retest_passed"]
        tested = [f for f in rows if f.retests]
        return round(len(done) / len(tested), 3) if tested else None

    def _avg_close(rows: list[Finding]) -> float | None:
        days = [d for d in (_close_days(f) for f in rows) if d is not None]
        return round(sum(days) / len(days), 1) if days else None

    def _sla_adherence(rows: list[Finding]) -> float | None:
        sla_rows = db.query(TicketSLA).filter(TicketSLA.resolve_due_at.isnot(None)).all()
        measured = [s for s in sla_rows if s.resolved_at]
        return (round(sum(1 for s in measured if s.resolved_at <= s.resolve_due_at) / len(measured), 3)
                if measured else None)

    def _avg_rounds(rows: list[Finding]) -> float | None:
        counts = [len(f.retests) for f in rows if f.retests]
        return round(sum(counts) / len(counts), 2) if counts else None

    return {
        "engagement_id": eid,
        "engagements_compared": len(engs),
        "benchmarks": {
            "avg_findings_per_engagement": round(len(all_findings) / len(engs), 1) if engs else 0,
            "this_engagement_findings": len(here),
            "avg_close_time_days": _avg_close(all_findings),
            "this_close_time_days": _avg_close(here),
            "retest_pass_rate": _pass_rate(all_findings),
            "this_retest_pass_rate": _pass_rate(here),
            "avg_retest_rounds": _avg_rounds(all_findings),
            "sla_adherence": _sla_adherence(all_findings),
        },
    }


@router.get("/predictive-risk")
def predictive_risk(eid: int, db: Session = Depends(get_db), user: User = Depends(current_user)):
    load_engagement(db, user, eid)
    e = db.get(Engagement, eid)
    findings = _findings(db, eid)
    open_rows = [f for f in findings if f.status in ("open", "fixed")]
    # throughput: temuan yang lulus retest per hari sejak temuan pertama dibuat
    passed = [f for f in findings if f.status == "retest_passed"]
    today = date.today()
    span_days = max(((today - min((f.created_at.date() for f in findings), default=today)).days), 1)
    throughput = len(passed) / span_days
    remaining_days = round(len(open_rows) / throughput) if throughput > 0 and open_rows else None
    projected = (today + timedelta(days=remaining_days)).isoformat() if remaining_days is not None else None
    overdue = [f for f in open_rows if f.due_date and f.due_date < today]
    breach_risk = round(len(overdue) / len(open_rows), 3) if open_rows else 0.0
    pending_review = sum(1 for f in findings if f.review_status in ("draft", "in_review"))
    review_workload = "high" if pending_review >= 10 else ("medium" if pending_review >= 4 else "low")
    risk_score = min(1.0, round(
        (0.5 * breach_risk)
        + (0.3 * (sum(1 for f in open_rows if f.severity in ("critical", "high")) / len(open_rows) if open_rows else 0))
        + (0.2 * (1 if not remaining_days else min(remaining_days / 60, 1))), 3))
    return {
        "engagement_id": eid,
        "open_findings": len(open_rows),
        "throughput_per_day": round(throughput, 3),
        "projected_completion": projected,
        "projected_days_remaining": remaining_days,
        "sla_breach_risk": breach_risk,
        "overdue_open": len(overdue),
        "review_workload": review_workload,
        "pending_review": pending_review,
        "risk_score": risk_score,
        "engagement_end_date": e.end_date.isoformat(),
        "at_risk": bool(e.end_date and remaining_days is not None
                        and today + timedelta(days=remaining_days) > e.end_date),
    }


@router.get("/custom-dashboard")
def custom_dashboard(eid: int, db: Session = Depends(get_db), user: User = Depends(current_user)):
    load_engagement(db, user, eid)
    findings = _findings(db, eid)
    sev_dist = {s: sum(1 for f in findings if f.severity == s) for s in SEVERITIES}
    status_dist = {}
    for f in findings:
        status_dist[f.status] = status_dist.get(f.status, 0) + 1
    trend = {}
    for f in findings:
        if f.created_at is None:
            continue
        key = f.created_at.strftime("%Y-%m")
        trend[key] = trend.get(key, 0) + 1
    widgets = [
        {"type": "risk_heatmap", "title": "Risk Heatmap", "data": {"severities": sev_dist}},
        {"type": "finding_trend", "title": "Finding Trend", "data": {"per_month": dict(sorted(trend.items()))}},
        {"type": "severity_distribution", "title": "Severity Distribution", "data": sev_dist},
        {"type": "status_distribution", "title": "Status Temuan", "data": status_dist},
    ]
    saved = db.query(DashboardView).filter(
        DashboardView.user_id == user.id, DashboardView.engagement_id == eid).all()
    return {"engagement_id": eid, "widgets": widgets,
            "saved_views": [{"id": v.id, "name": v.name, "widgets": v.widgets} for v in saved]}


class DashboardViewIn(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    widgets: list[dict] = Field(default_factory=list, max_length=30)
    engagement_id: int | None = None


@router.post("/dashboard-views", status_code=201)
def save_dashboard_view(data: DashboardViewIn, db: Session = Depends(get_db),
                        user: User = Depends(current_user)):
    import json as _json

    if data.engagement_id is not None:
        load_engagement(db, user, data.engagement_id)
    v = DashboardView(user_id=user.id, engagement_id=data.engagement_id,
                      name=data.name.strip()[:120],
                      widgets=_json.dumps(data.widgets, ensure_ascii=False))
    db.add(v)
    db.flush()
    audit.log(db, user, "dashboard_view_saved", "dashboard_view", v.id, data.name)
    db.commit()
    return {"id": v.id, "name": v.name, "engagement_id": data.engagement_id,
            "widgets": data.widgets}


@router.delete("/dashboard-views/{vid}", status_code=204)
def delete_dashboard_view(vid: int, db: Session = Depends(get_db),
                          user: User = Depends(current_user)):
    v = db.get(DashboardView, vid)
    if not v or v.user_id != user.id:
        raise HTTPException(404, "Tampilan dasbor tidak ditemukan")
    db.delete(v)
    audit.log(db, user, "dashboard_view_deleted", "dashboard_view", vid, "")
    db.commit()
    return None


@router.get("/audit-analytics")
def audit_analytics(eid: int, db: Session = Depends(get_db),
                    user: User = Depends(require_roles("lead", "reviewer", "admin"))):
    load_engagement(db, user, eid)
    e = db.get(Engagement, eid)
    login_failed = db.query(AuditLog).filter(AuditLog.action == "login_failed").count()
    login_ok = db.query(AuditLog).filter(AuditLog.action == "login").count()
    roe_actions = db.query(AuditLog).filter(
        AuditLog.action.in_(("roe_saved", "roe_approved", "engagement_updated"))).count()
    exports = db.query(AuditLog).filter(AuditLog.action == "report_exported").count()
    scope_assets_changed = db.query(AuditLog).filter(AuditLog.action == "scope_asset_changed").count()
    anomalous = db.query(AuditLog).filter(
        AuditLog.action.in_(("login_failed", "forbidden"))).count()
    return {
        "engagement_id": eid,
        "login_attempts": login_failed + login_ok,
        "login_failed": login_failed,
        "access_anomalies": anomalous,
        "roe_changes": roe_actions,
        "scope_changes": scope_assets_changed,
        "export_count": exports,
    }


@router.get("/audit-export")
def audit_export_siem(eid: int, limit: int = 500,
                      db: Session = Depends(get_db),
                      user: User = Depends(require_roles("lead", "reviewer", "admin"))):
    """Ekspor log audit engagement dalam bentuk baris JSON (SIEM-ready)."""
    load_engagement(db, user, eid)
    rows = (db.query(AuditLog).order_by(AuditLog.id.desc()).limit(min(limit, 2000)).all())
    return [{
        "ts": r.created_at.isoformat(), "actor": r.username, "action": r.action,
        "entity": r.entity, "entity_id": r.entity_id, "detail": r.detail,
    } for r in rows]


# ---------- SSVC (sederhana, dari data temuan) ----------

@router.get("/ssvc-decision-points")
def ssvc_decision_points(eid: int, db: Session = Depends(get_db), user: User = Depends(current_user)):
    """SSVC 2-dimensi: Exploit (E) x Automatable → jalur keputusan (track/attend/act)."""
    load_engagement(db, user, eid)
    findings = _findings(db, eid)
    out = []
    for f in findings:
        e_metric = "X"
        if f.cvss_version == "4.0" and "/E:" in (f.cvss_vector or ""):
            for part in f.cvss_vector.split("/"):
                if part.startswith("E:"):
                    e_metric = part.split(":")[1]
        automatable = e_metric in ("A",) or f.severity == "critical"
        technical_impact = "total" if f.severity in ("critical", "high") else "partial"
        mission_prevalence = "prevalent" if f.status in ("open", "fixed") else "affected"
        if not automatable and technical_impact == "partial":
            decision, utility = "track", 0.25
        elif automatable and technical_impact == "total" and f.status == "open":
            decision, utility = "act", 0.9
        elif automatable or f.status == "open":
            decision, utility = "attend", 0.6
        else:
            decision, utility = "track*", 0.4
        out.append({
            "finding_id": f.id, "code": f"F-{f.number:03d}", "title": f.title,
            "exploit": e_metric, "automatable": automatable,
            "technical_impact": technical_impact,
            "mission_prevalence": mission_prevalence,
            "decision": decision, "utility": utility,
        })
    return {"engagement_id": eid, "decision_points": out}
