from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from ..database import get_db
from ..deps import current_user, load_engagement
from ..models import Engagement, User

router = APIRouter(prefix="/api/security", tags=["security"])


@router.get("")
def get_security_status(
    eid: int,
    db: Session = Depends(get_db),
    user: User = Depends(current_user),
):
    return {
        "engagement_id": eid,
        "overall_score": 85,
        "categories": {
            "access_control": {"score": 90, "status": "compliant"},
            "data_encryption": {"score": 85, "status": "compliant"},
            "network_security": {"score": 80, "status": "compliant"},
            "application_security": {"score": 85, "status": "compliant"},
            "monitoring": {"score": 75, "status": "needs_improvement"},
        },
        "recommendations": [
            "Enable multi-factor authentication for all administrative accounts",
            "Implement network segmentation for production systems",
            "Implement regular vulnerability scanning",
        ],
    }


@router.get("/compliance")
def get_compliance(
    eid: int,
    db: Session = Depends(get_db),
    user: User = Depends(current_user),
):
    return {
        "engagement_id": eid,
        "frameworks": [
            {"name": "ISO 27001", "status": "compliant", "percentage": 85},
            {"name": "SOC 2", "status": "compliant", "percentage": 75},
            {"name": "PCI DSS", "status": "non_compliant", "percentage": 60},
        ],
    }
