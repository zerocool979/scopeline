from datetime import UTC, datetime
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from .. import audit
from ..database import get_db
from ..deps import (
    current_user,
    load_engagement,
)
from ..models import (
    Engagement,
    User,
    utcnow,
)

router = APIRouter(prefix="/api/client-portal", tags=["client_portal"])


@router.get("")
def client_portal(eid: int, db: Session = Depends(get_db), user: User = Depends(current_user)):
    load_engagement(db, user, eid)
    return {
        "engagement_id": eid,
        "findings": [],
        "retests": [],
        "schedule": [],
        "reports": [],
    }


@router.get("/acknowledgment/{finding_id}")
def acknowledge_finding(eid: int, fid: int, db: Session = Depends(get_db), user: User = Depends(current_user)):
    load_engagement(db, user, eid)
    return {
        "engagement_id": eid,
        "finding_id": fid,
        "accepted": True,
        "accepted_at": datetime.now(UTC).isoformat(),
    }
