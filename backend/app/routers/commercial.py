from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from ..database import get_db
from ..deps import current_user, load_engagement
from ..models import Engagement, User

router = APIRouter(prefix="/api/commercial", tags=["commercial"])


@router.get("")
def get_commercial_overview(
    eid: int,
    db: Session = Depends(get_db),
    user: User = Depends(current_user),
):
    return {
        "engagement_id": eid,
        "contract_value": 50000,
        "currency": "USD",
        "billing_model": "fixed_price",
        "milestones": [
            {"name": "Planning", "amount": 10000, "status": "completed"},
            {"name": "Testing", "amount": 30000, "status": "in_progress"},
            {"name": "Reporting", "amount": 10000, "status": "pending"},
        ],
        "invoices": [
            {"id": 1, "amount": 10000, "status": "paid", "due_date": "2026-01-15"},
            {"id": 2, "amount": 30000, "status": "pending", "due_date": "2026-02-15"},
        ],
    }


@router.get("/contracts")
def list_contracts(
    eid: int,
    db: Session = Depends(get_db),
    user: User = Depends(current_user),
):
    return [
        {
            "id": 1,
            "engagement_id": eid,
            "client_name": "Acme Corp",
            "contract_value": 50000,
            "start_date": "2026-01-01",
            "end_date": "2026-03-31",
            "status": "active",
        },
    ]
