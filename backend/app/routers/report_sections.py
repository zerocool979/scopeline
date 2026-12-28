from datetime import UTC, datetime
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
    Engagement,
    ReportSection,
    User,
    utcnow,
)
from ..schemas import (
    ReportSectionIn,
    ReportSectionOut,
    ReportSectionUpdate,
)

router = APIRouter(prefix="/api/engagements/{eid}/report-sections", tags=["report_sections"])


@router.get("", response_model=list[ReportSectionOut])
def list_report_sections(
    eid: int,
    db: Session = Depends(get_db),
    user: User = Depends(current_user),
    status: str | None = Query(None),
):
    load_engagement(db, user, eid)
    q = db.query(ReportSection).filter(ReportSection.report_id == eid)
    if status:
        q = q.filter(ReportSection.status == status)
    return [ReportSectionOut.model_validate(s) for s in q.order_by(ReportSection.section.asc()).all()]


@router.post("", response_model=ReportSectionOut, status_code=201)
def create_report_section(
    eid: int,
    data: ReportSectionIn,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles("lead", "tester", "reviewer")),
):
    e = load_engagement(db, user, eid)
    existing = db.query(ReportSection).filter(
        ReportSection.report_id == eid,
        ReportSection.section == data.section,
    ).first()
    if existing:
        raise HTTPException(409, "Bagian laporan sudah ada")
    s = ReportSection(
        report_id=e.id,
        section=data.section,
        body=data.body,
        status=data.status,
        watermark=data.watermark,
        created_by_id=user.id,
        updated_by_id=user.id,
    )
    db.add(s)
    db.flush()
    audit.log(db, user, "report_section_created", "report_section", s.id, data.section)
    db.commit()
    return ReportSectionOut.model_validate(s)


@router.get("/{section}", response_model=ReportSectionOut)
def get_report_section(eid: int, section: str, db: Session = Depends(get_db), user: User = Depends(current_user)):
    load_engagement(db, user, eid)
    s = db.query(ReportSection).filter(ReportSection.report_id == eid, ReportSection.section == section).first()
    if not s:
        raise HTTPException(404, "Bagian laporan tidak ditemukan")
    return ReportSectionOut.model_validate(s)


@router.patch("/{section}", response_model=ReportSectionOut)
def update_report_section(
    eid: int,
    section: str,
    data: ReportSectionUpdate,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles("lead", "tester", "reviewer")),
):
    load_engagement(db, user, eid)
    s = db.query(ReportSection).filter(ReportSection.report_id == eid, ReportSection.section == section).first()
    if not s:
        raise HTTPException(404, "Bagian laporan tidak ditemukan")
    changes = data.model_dump(exclude_unset=True)
    for field, value in changes.items():
        if value is not None:
            setattr(s, field, value)
    s.version += 1
    s.updated_by_id = user.id
    s.updated_at = utcnow()
    audit.log(db, user, "report_section_updated", "report_section", s.id, ", ".join(changes))
    db.commit()
    return ReportSectionOut.model_validate(s)


@router.post("/{section}/approve", response_model=ReportSectionOut)
def approve_report_section(
    eid: int,
    section: str,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles("lead", "reviewer")),
):
    load_engagement(db, user, eid)
    s = db.query(ReportSection).filter(ReportSection.report_id == eid, ReportSection.section == section).first()
    if not s:
        raise HTTPException(404, "Bagian laporan tidak ditemukan")
    s.approved = True
    s.status = "approved"
    s.updated_by_id = user.id
    s.updated_at = utcnow()
    s.published_at = datetime.now(UTC).replace(tzinfo=None)
    audit.log(db, user, "report_section_approved", "report_section", s.id, section)
    db.commit()
    return ReportSectionOut.model_validate(s)
