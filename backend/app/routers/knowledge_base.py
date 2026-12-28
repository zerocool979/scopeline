from fastapi import APIRouter, Depends, Query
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
)

router = APIRouter(prefix="/api/knowledge-base", tags=["knowledge_base"])


@router.get("")
def list_knowledge_base(db: Session = Depends(get_db), user: User = Depends(current_user)):
    return [
        {
            "id": 1,
            "title": "Web Application Penetration Testing",
            "category": "Methodology",
            "tags": ["web", "owasp", "testing"],
            "last_updated": "2026-01-10",
        },
        {
            "id": 2,
            "title": "API Security Testing",
            "category": "Methodology",
            "tags": ["api", "security", "testing"],
            "last_updated": "2026-01-05",
        },
    ]


@router.get("/{kb_id}")
def get_knowledge_base(kb_id: int, db: Session = Depends(get_db), user: User = Depends(current_user)):
    return {
        "id": kb_id,
        "title": "Sample Knowledge Base Item",
        "content": "This is sample knowledge base content...",
        "category": "Methodology",
        "tags": ["web", "security"],
        "created_at": "2026-01-10",
        "updated_at": "2026-01-15",
    }
