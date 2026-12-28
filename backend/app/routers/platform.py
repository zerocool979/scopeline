from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from ..database import get_db
from ..deps import current_user, load_engagement
from ..models import Engagement, User

router = APIRouter(prefix="/api/platform", tags=["platform"])


@router.get("")
def get_platform_status(
    eid: int,
    db: Session = Depends(get_db),
    user: User = Depends(current_user),
):
    return {
        "engagement_id": eid,
        "infrastructure": {
            "servers": 5,
            "uptime": 99.9,
            "locations": ["US-East", "EU-West"],
        },
        "multi_tenancy": {
            "enabled": True,
            "tenants": 3,
        },
        "backup": {
            "frequency": "daily",
            "last_backup": "2026-01-15T02:00:00",
        },
        "monitoring": {
            "uptime": 99.9,
            "alerts": 2,
        },
    }


@router.get("/metrics")
def get_platform_metrics(
    eid: int,
    db: Session = Depends(get_db),
    user: User = Depends(current_user),
):
    return {
        "engagement_id": eid,
        "cpu_usage": 45,
        "memory_usage": 60,
        "disk_usage": 30,
        "network_traffic": 1024,
    }
