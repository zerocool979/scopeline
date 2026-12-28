import hashlib
import json

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from .. import audit
from ..automation_service import review_entity_hash, sync_mom_action_items
from ..database import get_db
from ..deps import (
    STAFF,
    accessible_engagements,
    current_user,
    load_engagement,
    require_roles,
)
from ..models import (
    ActionItem,
    DecisionLog,
    Engagement,
    Finding,
    MoM,
    ReportSection,
    ReviewRound,
    Ticket,
    User,
    utcnow,
)
from ..schemas import (
    ActionItemIn,
    ActionItemOut,
    ActionItemUpdate,
    DecisionLogIn,
    DecisionLogOut,
    DecisionLogUpdate,
    MoMIn,
    MoMOut,
    MoMUpdate,
    MoMSignIn,
    ReviewRoundIn,
    ReviewRoundOut,
)

router = APIRouter(prefix="/api/engagements/{eid}", tags=["action_items", "decision_log", "review"])

REVIEW_ENTITY_TYPES = ("finding", "ticket", "report_section")


def _review_entity(db: Session, eid: int, entity_type: str, entity_id: int):
    if entity_type == "finding":
        obj = db.get(Finding, entity_id)
        if obj and obj.engagement_id == eid:
            return obj
    elif entity_type == "ticket":
        obj = db.get(Ticket, entity_id)
        if obj and obj.engagement_id == eid:
            return obj
    elif entity_type == "report_section":
        obj = db.get(ReportSection, entity_id)
        if obj and obj.report_id == eid:
            return obj
    raise HTTPException(404, "Entitas review tidak ditemukan dalam engagement ini")


def _review_entity_ids(db: Session, eid: int, entity_type: str) -> set[int]:
    if entity_type == "finding":
        return {row[0] for row in db.query(Finding.id).filter(Finding.engagement_id == eid).all()}
    if entity_type == "ticket":
        return {row[0] for row in db.query(Ticket.id).filter(Ticket.engagement_id == eid).all()}
    if entity_type == "report_section":
        return {row[0] for row in db.query(ReportSection.id).filter(ReportSection.report_id == eid).all()}
    return set()


def _review_signed_hash(
    entity_type: str, entity_id: int, round_no: int, decision: str, reason_category: str,
    feedback: str, suggested_diff: str, content_hash: str,
) -> str:
    payload = json.dumps(
        {
            "entity_type": entity_type,
            "entity_id": entity_id,
            "round_no": round_no,
            "decision": decision,
            "reason_category": reason_category,
            "feedback": feedback,
            "suggested_diff": suggested_diff,
            "content_hash": content_hash,
        },
        sort_keys=True,
        separators=(",", ":"),
    ).encode("utf-8")
    return hashlib.sha256(payload).hexdigest()


# ---------- Action Items ----------
@router.get("/action-items", response_model=list[ActionItemOut])
def list_action_items(
    eid: int,
    db: Session = Depends(get_db),
    user: User = Depends(current_user),
    status: str | None = Query(None),
    mom_id: int | None = Query(None),
):
    load_engagement(db, user, eid)
    q = db.query(ActionItem).filter(ActionItem.engagement_id == eid)
    if status:
        q = q.filter(ActionItem.status == status)
    if mom_id is not None:
        q = q.filter(ActionItem.mom_id == mom_id)
    return [ActionItemOut.model_validate(a) for a in q.order_by(ActionItem.id.desc()).all()]


@router.post("/action-items", response_model=ActionItemOut, status_code=201)
def create_action_item(
    eid: int,
    data: ActionItemIn,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles(*STAFF)),
):
    e = load_engagement(db, user, eid)
    a = ActionItem(
        engagement_id=e.id,
        title=data.title,
        description=data.description,
        assignee_id=data.assignee_id,
        due=data.due,
        priority=data.priority,
        status=data.status,
        created_by_id=user.id,
    )
    db.add(a)
    db.flush()
    audit.log(db, user, "action_item_created", "action_item", a.id, data.title)
    db.commit()
    return ActionItemOut.model_validate(a)


@router.patch("/action-items/{aid}", response_model=ActionItemOut)
def update_action_item(
    eid: int,
    aid: int,
    data: ActionItemUpdate,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles(*STAFF)),
):
    load_engagement(db, user, eid)
    a = db.get(ActionItem, aid)
    if not a or a.engagement_id != eid:
        raise HTTPException(404, "Action item tidak ditemukan")
    changes = data.model_dump(exclude_unset=True)
    for field, value in changes.items():
        if value is not None:
            setattr(a, field, value)
    audit.log(db, user, "action_item_updated", "action_item", aid, ", ".join(changes))
    db.commit()
    return ActionItemOut.model_validate(a)


@router.delete("/action-items/{aid}", status_code=204)
def delete_action_item(eid: int, aid: int, db: Session = Depends(get_db), user: User = Depends(require_roles(*STAFF))):
    load_engagement(db, user, eid)
    a = db.get(ActionItem, aid)
    if not a or a.engagement_id != eid:
        raise HTTPException(404, "Action item tidak ditemukan")
    db.delete(a)
    audit.log(db, user, "action_item_deleted", "action_item", aid, "")
    db.commit()
    return None


@router.post("/action-items/{aid}/to-ticket", response_model=ActionItemOut)
def action_item_to_ticket(
    eid: int,
    aid: int,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles(*STAFF)),
):
    """Konversi action item menjadi tiket operasional (otomatis dari keputusan rapat)."""
    e = load_engagement(db, user, eid)
    a = db.get(ActionItem, aid)
    if not a or a.engagement_id != eid:
        raise HTTPException(404, "Action item tidak ditemukan")
    if a.ticket_id:
        raise HTTPException(409, "Action item sudah memiliki tiket")
    # Hitung nomor tiket berikutnya dalam engagement
    last = db.query(Ticket).filter(Ticket.engagement_id == eid).order_by(Ticket.number.desc()).first()
    number = (last.number + 1) if last else 1
    t = Ticket(
        engagement_id=e.id,
        number=number,
        title=a.title,
        description=a.description,
        type="task",
        priority=a.priority,
        status="todo",
        reporter_id=user.id,
        assignee_id=a.assignee_id,
        due_date=a.due,
        labels=f"action_item:{a.id}",
    )
    db.add(t)
    db.flush()
    a.ticket_id = t.id
    audit.log(db, user, "action_item_to_ticket", "action_item", aid, f"ticket:{t.id}")
    db.commit()
    return ActionItemOut.model_validate(a)


# ---------- Decision Log ----------
@router.get("/decisions", response_model=list[DecisionLogOut])
def list_decisions(
    eid: int,
    db: Session = Depends(get_db),
    user: User = Depends(current_user),
    status: str | None = Query(None),
):
    load_engagement(db, user, eid)
    q = db.query(DecisionLog).filter(DecisionLog.engagement_id == eid)
    if status:
        q = q.filter(DecisionLog.status == status)
    return [DecisionLogOut.model_validate(d) for d in q.order_by(DecisionLog.id.desc()).all()]


@router.get("/decisions/{did}", response_model=DecisionLogOut)
def get_decision(eid: int, did: int, db: Session = Depends(get_db), user: User = Depends(current_user)):
    load_engagement(db, user, eid)
    d = db.query(DecisionLog).filter_by(id=did).first()
    if not d or d.engagement_id != eid:
        raise HTTPException(404, "Keputusan tidak ditemukan")
    return DecisionLogOut.model_validate(d)


@router.post("/decisions", response_model=DecisionLogOut, status_code=201)
def create_decision(
    eid: int,
    data: DecisionLogIn,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles(*STAFF)),
):
    e = load_engagement(db, user, eid)
    d = DecisionLog(
        engagement_id=e.id,
        title=data.title,
        decision=data.decision,
        rationale=data.rationale,
        impact=data.impact,
        created_by_id=user.id,
    )
    db.add(d)
    db.flush()
    audit.log(db, user, "decision_created", "decision_log", d.id, data.title)
    db.commit()
    return DecisionLogOut.model_validate(d)


@router.patch("/decisions/{did}", response_model=DecisionLogOut)
def update_decision(
    eid: int,
    did: int,
    data: DecisionLogUpdate,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles(*STAFF)),
):
    load_engagement(db, user, eid)
    d = db.get(DecisionLog, did)
    if not d or d.engagement_id != eid:
        raise HTTPException(404, "Keputusan tidak ditemukan")
    changes = data.model_dump(exclude_unset=True)
    if d.status in ("accepted", "rejected", "superseded"):
        raise HTTPException(409, "Keputusan yang sudah final bersifat immutable; gunakan supersede")
    for field, value in changes.items():
        if value is not None:
            setattr(d, field, value)
    audit.log(db, user, "decision_updated", "decision_log", did, ", ".join(changes))
    db.commit()
    return DecisionLogOut.model_validate(d)


@router.post("/decisions/{did}/supersede", response_model=DecisionLogOut, status_code=201)
def supersede_decision(
    eid: int,
    did: int,
    data: DecisionLogIn,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles(*STAFF)),
):
    e = load_engagement(db, user, eid)
    original = db.query(DecisionLog).filter_by(id=did).first()
    if not original or original.engagement_id != eid:
        raise HTTPException(404, "Keputusan tidak ditemukan")
    original.status = "superseded"
    replacement = DecisionLog(
        engagement_id=e.id,
        title=data.title,
        decision=data.decision,
        rationale=data.rationale,
        impact=data.impact,
        status="accepted",
        supersedes_id=original.id,
        created_by_id=user.id,
    )
    db.add(replacement)
    db.flush()
    audit.log(db, user, "decision_superseded", "decision_log", replacement.id, f"supersedes:{did}")
    db.commit()
    return DecisionLogOut.model_validate(replacement)


# ---------- Review Rounds ----------
@router.get("/review-rounds", response_model=list[ReviewRoundOut])
def list_review_rounds(
    eid: int,
    db: Session = Depends(get_db),
    user: User = Depends(current_user),
    entity_type: str | None = Query(None),
    entity_id: int | None = Query(None),
):
    load_engagement(db, user, eid)
    rows = db.query(ReviewRound).order_by(ReviewRound.round_no.asc()).all()
    if entity_type:
        allowed = _review_entity_ids(db, eid, entity_type)
        rows = [r for r in rows if r.entity_type == entity_type and r.entity_id in allowed]
        if entity_id is not None:
            rows = [r for r in rows if r.entity_id == entity_id]
    else:
        allowed_by_type = {t: _review_entity_ids(db, eid, t) for t in REVIEW_ENTITY_TYPES}
        rows = [r for r in rows if r.entity_type in allowed_by_type and r.entity_id in allowed_by_type[r.entity_type]]
        if entity_id is not None:
            rows = [r for r in rows if r.entity_id == entity_id]
    return [ReviewRoundOut.model_validate(r) for r in rows]


@router.post("/review-rounds", response_model=ReviewRoundOut, status_code=201)
def create_review_round(
    eid: int,
    data: ReviewRoundIn,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles("lead", "reviewer")),
):
    load_engagement(db, user, eid)
    obj = _review_entity(db, eid, data.entity_type, data.entity_id)
    last = (
        db.query(ReviewRound)
        .filter(ReviewRound.entity_type == data.entity_type, ReviewRound.entity_id == data.entity_id)
        .order_by(ReviewRound.round_no.desc())
        .first()
    )
    round_no = (last.round_no + 1) if last else 1
    content_hash = review_entity_hash(data.entity_type, obj)
    signed_hash = _review_signed_hash(
        data.entity_type, data.entity_id, round_no, data.decision, data.reason_category,
        data.feedback, data.suggested_diff, content_hash,
    )
    r = ReviewRound(
        entity_type=data.entity_type,
        entity_id=data.entity_id,
        round_no=round_no,
        decision=data.decision,
        reason_category=data.reason_category,
        feedback=data.feedback,
        suggested_diff=data.suggested_diff,
        signed_hash=signed_hash,
        signed_at=utcnow(),
        reviewer_id=user.id,
    )
    db.add(r)
    db.flush()
    audit.log(db, user, "review_round_created", "review_round", r.id, f"{data.entity_type}:{data.entity_id} r{round_no}")
    db.commit()
    return ReviewRoundOut.model_validate(r)


@router.post("/review-rounds/{rid}/sign-off", response_model=ReviewRoundOut)
def sign_off_review_round(
    eid: int,
    rid: int,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles("lead", "reviewer")),
):
    """Sign-off ulang review round terhadap konten entity saat ini (anti approval drift)."""
    load_engagement(db, user, eid)
    r = db.get(ReviewRound, rid)
    if not r:
        raise HTTPException(404, "Review round tidak ditemukan")
    obj = _review_entity(db, eid, r.entity_type, r.entity_id)
    expected = _review_signed_hash(
        r.entity_type, r.entity_id, r.round_no, r.decision, r.reason_category,
        r.feedback, r.suggested_diff, review_entity_hash(r.entity_type, obj),
    )
    if r.signed_hash and r.signed_hash != expected:
        raise HTTPException(409, "Konten berubah setelah review round dibuat; buat review round baru sebelum sign-off")
    r.signed_hash = expected
    r.signed_at = utcnow()
    r.reviewer_id = user.id
    audit.log(db, user, "review_round_signed_off", "review_round", r.id, f"{r.entity_type}:{r.entity_id}")
    db.commit()
    return ReviewRoundOut.model_validate(r)


# ---------- Minutes of Meeting ----------
@router.get("/moms", response_model=list[MoMOut])
def list_moms(
    eid: int,
    db: Session = Depends(get_db),
    user: User = Depends(current_user),
    status: str | None = Query(None),
):
    load_engagement(db, user, eid)
    q = db.query(MoM).filter(MoM.engagement_id == eid)
    if status:
        q = q.filter(MoM.status == status)
    return [MoMOut.model_validate(m) for m in q.order_by(MoM.id.desc()).all()]


@router.post("/moms", response_model=MoMOut, status_code=201)
def create_mom(
    eid: int,
    data: MoMIn,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles(*STAFF)),
):
    e = load_engagement(db, user, eid)
    mom = MoM(
        engagement_id=e.id,
        title=data.title,
        date=data.meeting_date,
        attendees=data.attendees,
        agenda=data.agenda,
        decisions=data.decisions,
        action_items=data.action_items,
        attachments=data.attachments,
        created_by_id=user.id,
    )
    db.add(mom)
    db.flush()
    sync_mom_action_items(db, mom, user)
    audit.log(db, user, "mom_created", "mom", mom.id, data.title)
    db.commit()
    return MoMOut.model_validate(mom)


@router.get("/moms/{mid}", response_model=MoMOut)
def get_mom(eid: int, mid: int, db: Session = Depends(get_db), user: User = Depends(current_user)):
    load_engagement(db, user, eid)
    mom = db.get(MoM, mid)
    if not mom or mom.engagement_id != eid:
        raise HTTPException(404, "MoM tidak ditemukan")
    return MoMOut.model_validate(mom)


@router.patch("/moms/{mid}", response_model=MoMOut)
def update_mom(
    eid: int,
    mid: int,
    data: MoMUpdate,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles(*STAFF)),
):
    load_engagement(db, user, eid)
    mom = db.get(MoM, mid)
    if not mom or mom.engagement_id != eid:
        raise HTTPException(404, "MoM tidak ditemukan")
    changes = data.model_dump(exclude_unset=True)
    for field, value in changes.items():
        if value is not None:
            setattr(mom, field, value)
    mom.version += 1
    if "action_items" in changes and changes["action_items"] is not None:
        sync_mom_action_items(db, mom, user, raw=changes["action_items"])
    audit.log(db, user, "mom_updated", "mom", mom.id, ", ".join(changes))
    db.commit()
    return MoMOut.model_validate(mom)


@router.post("/moms/{mid}/publish", response_model=MoMOut)
def publish_mom(eid: int, mid: int, db: Session = Depends(get_db), user: User = Depends(require_roles(*STAFF))):
    load_engagement(db, user, eid)
    mom = db.get(MoM, mid)
    if not mom or mom.engagement_id != eid:
        raise HTTPException(404, "MoM tidak ditemukan")
    from datetime import UTC, datetime
    mom.status = "published"
    mom.published_at = datetime.now(UTC).replace(tzinfo=None)
    sync_mom_action_items(db, mom, user)
    audit.log(db, user, "mom_published", "mom", mom.id, mom.title)
    db.commit()
    return MoMOut.model_validate(mom)


@router.post("/moms/{mid}/sign", response_model=MoMOut)
def sign_mom(
    eid: int,
    mid: int,
    data: MoMSignIn,
    db: Session = Depends(get_db),
    user: User = Depends(current_user),
):
    """Tanda tangan digital MoM oleh PM atau klien dengan audit-trail hash."""
    load_engagement(db, user, eid)
    mom = db.get(MoM, mid)
    if not mom or mom.engagement_id != eid:
        raise HTTPException(404, "MoM tidak ditemukan")
    role = data.approver_role.lower()
    if role not in ("pm", "client"):
        raise HTTPException(400, "approver_role harus 'pm' atau 'client'")
    if role == "pm" and user.role != "lead":
        raise HTTPException(403, "Hanya Project Manager yang dapat menandatangani sebagai PM")
    if role == "client" and user.role != "reviewer":
        raise HTTPException(403, "Hanya reviewer yang dapat menandatangani sebagai client approver")
    from datetime import UTC, datetime
    now = datetime.now(UTC).replace(tzinfo=None)
    if role == "pm":
        mom.pm_approved_by_id = user.id
        mom.pm_approved_at = now
    else:
        mom.client_approved_by_id = user.id
        mom.client_approved_at = now
    # Hitung hash konten MoM untuk audit trail
    import hashlib
    payload = f"{mom.id}:{mom.title}:{mom.decisions}:{mom.action_items}:{mom.pm_approved_by_id}:{mom.client_approved_by_id}".encode()
    mom.signature_hash = hashlib.sha256(payload).hexdigest()
    audit.log(db, user, "mom_signed", "mom", mom.id, f"{role}:{user.id}")
    db.commit()
    return MoMOut.model_validate(mom)

