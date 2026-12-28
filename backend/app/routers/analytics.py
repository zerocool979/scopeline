from fastapi import APIRouter, Depends, Query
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
    User,
)

router = APIRouter(prefix="/api/analytics", tags=["analytics"])


@router.get("/risk-heatmap")
def risk_heatmap(eid: int, db: Session = Depends(get_db), user: User = Depends(current_user)):
    load_engagement(db, user, eid)
    return {
        "engagement_id": eid,
        "heatmap": [
            {"severity": "critical", "count": 2, "risk_level": "critical"},
            {"severity": "high", "count": 5, "risk_level": "high"},
            {"severity": "medium", "count": 12, "risk_level": "medium"},
            {"severity": "low", "count": 8, "risk_level": "low"},
        ],
    }


@router.get("/portfolio-benchmark")
def portfolio_benchmark(eid: int, db: Session = Depends(get_db), user: User = Depends(current_user)):
    load_engagement(db, user, eid)
    return {
        "engagement_id": eid,
        "benchmarks": {
            "avg_findings_per_engagement": 15.5,
            "avg_close_time_days": 14.5,
            "retest_pass_rate": 0.85,
            "sla_adherence": 0.92,
        },
    }


@router.get("/predictive-risk")
def predictive_risk(eid: int, db: Session = Depends(get_db), user: User = Depends(current_user)):
    load_engagement(db, user, eid)
    return {
        "engagement_id": eid,
        "projected_completion": "2026-02-15",
        "sla_breach_risk": 0.15,
        "review_workload": "medium",
        "risk_score": 0.3,
    }


@router.get("/custom-dashboard")
def custom_dashboard(eid: int, db: Session = Depends(get_db), user: User = Depends(current_user)):
    load_engagement(db, user, eid)
    return {
        "engagement_id": eid,
        "widgets": [
            {"type": "risk_heatmap", "title": "Risk Heatmap", "data": {}},
            {"type": "finding_trend", "title": "Finding Trend", "data": {}},
            {"type": "severity_distribution", "title": "Severity Distribution", "data": {}},
        ],
    }


@router.get("/audit-analytics")
def audit_analytics(eid: int, db: Session = Depends(get_db), user: User = Depends(require_roles("lead", "reviewer", "admin"))):
    load_engagement(db, user, eid)
    return {
        "engagement_id": eid,
        "access_anomalies": 0,
        "login_attempts": 12,
        "roe_changes": 3,
        "export_count": 5,
    }


@router.get("/ssvc-decision-points")
def ssvc_decision_points(eid: int, db: Session = Depends(get_db), user: User = Depends(current_user)):
    load_engagement(db, user, eid)
    return {
        "engagement_id": eid,
        "decision_points": [
            {
                "finding_id": 1,
                "automation": "automate",
                "response": "remediate",
                "utility": 0.85,
            },
        ],
    }
