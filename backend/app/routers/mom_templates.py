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
    MoMTemplate,
    User,
    utcnow,
)
from ..schemas import (
    MoMTemplateIn,
    MoMTemplateOut,
    MoMTemplateRenderIn,
    MoMTemplateRenderOut,
    MoMTemplateUpdate,
)

router = APIRouter(prefix="/api/engagements/{eid}/mom-templates", tags=["mom_templates"])


@router.get("", response_model=list[MoMTemplateOut])
def list_mom_templates(
    eid: int,
    db: Session = Depends(get_db),
    user: User = Depends(current_user),
    status: str | None = Query(None),
    include_global: bool = Query(True),
):
    load_engagement(db, user, eid)
    q = db.query(MoMTemplate).filter(
        (MoMTemplate.engagement_id == eid) | (MoMTemplate.engagement_id.is_(None) if include_global else False)
    )
    if status:
        q = q.filter(MoMTemplate.status == status)
    return [MoMTemplateOut.model_validate(t) for t in q.order_by(MoMTemplate.name.asc(), MoMTemplate.version.desc()).all()]


@router.post("", response_model=MoMTemplateOut, status_code=201)
def create_mom_template(
    eid: int,
    data: MoMTemplateIn,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles(*STAFF)),
):
    load_engagement(db, user, eid)
    # Tentukan engagement_id: None untuk global template
    engagement_id = eid if data.version >= 1 else None
    t = MoMTemplate(
        engagement_id=engagement_id,
        name=data.name,
        content=data.content,
        placeholders=data.placeholders,
        version=data.version,
        status=data.status,
        created_by_id=user.id,
    )
    db.add(t)
    db.flush()
    audit.log(db, user, "mom_template_created", "mom_template", t.id, data.name)
    db.commit()
    return MoMTemplateOut.model_validate(t)


@router.get("/{tid}", response_model=MoMTemplateOut)
def get_mom_template(eid: int, tid: int, db: Session = Depends(get_db), user: User = Depends(current_user)):
    load_engagement(db, user, eid)
    t = db.get(MoMTemplate, tid)
    if not t or (t.engagement_id not in (eid, None)):
        raise HTTPException(404, "Templat MoM tidak ditemukan")
    return MoMTemplateOut.model_validate(t)


@router.post("/{tid}/render", response_model=MoMTemplateRenderOut)
def render_mom_template(
    eid: int,
    tid: int,
    data: MoMTemplateRenderIn,
    db: Session = Depends(get_db),
    user: User = Depends(current_user),
):
    load_engagement(db, user, eid)
    t = db.get(MoMTemplate, tid)
    if not t or (t.engagement_id not in (eid, None)):
        raise HTTPException(404, "Templat MoM tidak ditemukan")
    rendered = t.content
    for key, value in {
        "engagement": data.engagement,
        "attendees": data.attendees,
        "decisions": data.decisions,
    }.items():
        rendered = rendered.replace("{{" + key + "}}", value)
        rendered = rendered.replace("{{ " + key + " }}", value)
    return MoMTemplateRenderOut(template_id=t.id, version=t.version, content=rendered)


@router.patch("/{tid}", response_model=MoMTemplateOut)
def update_mom_template(
    eid: int,
    tid: int,
    data: MoMTemplateUpdate,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles(*STAFF)),
):
    load_engagement(db, user, eid)
    t = db.get(MoMTemplate, tid)
    if not t or (t.engagement_id not in (eid, None)):
        raise HTTPException(404, "Templat MoM tidak ditemukan")
    changes = data.model_dump(exclude_unset=True)
    for field, value in changes.items():
        if value is not None:
            setattr(t, field, value)
    audit.log(db, user, "mom_template_updated", "mom_template", tid, ", ".join(changes))
    db.commit()
    return MoMTemplateOut.model_validate(t)


@router.delete("/{tid}", status_code=204)
def delete_mom_template(eid: int, tid: int, db: Session = Depends(get_db), user: User = Depends(require_roles(*STAFF))):
    load_engagement(db, user, eid)
    t = db.get(MoMTemplate, tid)
    if not t or (t.engagement_id not in (eid, None)):
        raise HTTPException(404, "Templat MoM tidak ditemukan")
    db.delete(t)
    audit.log(db, user, "mom_template_deleted", "mom_template", tid, "")
    db.commit()
    return None
