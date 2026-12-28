from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from .. import audit
from ..database import get_db
from ..deps import (
    accessible_engagements,
    current_user,
    load_engagement,
)
from ..models import (
    DirectMessage,
    Engagement,
    User,
    utcnow,
)
from ..schemas import (
    DirectMessageIn,
    DirectMessageOut,
)

router = APIRouter(prefix="/api/direct-messages", tags=["direct_message"])


def _conversation_id(uid1: int, uid2: int) -> str:
    a, b = sorted([uid1, uid2])
    return f"{a}_{b}"


def _conversation_participants(conversation_id: str) -> set[int] | None:
    parts = conversation_id.split("_")
    if len(parts) != 2:
        return None
    try:
        return {int(parts[0]), int(parts[1])}
    except ValueError:
        return None


@router.get("", response_model=list[DirectMessageOut])
def list_direct_messages(
    db: Session = Depends(get_db),
    user: User = Depends(current_user),
    conversation_id: str | None = Query(None),
    with_user: int | None = Query(None),
    limit: int = Query(100, ge=1, le=1000),
    offset: int = Query(0, ge=0),
):
    q = db.query(DirectMessage)
    if conversation_id:
        participants = _conversation_participants(conversation_id)
        if participants is None or user.id not in participants:
            raise HTTPException(403, "Anda bukan peserta percakapan ini")
        q = q.filter(DirectMessage.conversation_id == conversation_id)
    elif with_user is not None:
        cid = _conversation_id(user.id, with_user)
        q = q.filter(DirectMessage.conversation_id == cid)
    else:
        # Return messages where user is sender or recipient
        q = q.filter((DirectMessage.sender_id == user.id) | (DirectMessage.recipient_id == user.id))
    q = q.order_by(DirectMessage.created_at.desc()).offset(offset).limit(limit)
    return [DirectMessageOut.model_validate(m) for m in q.all()]


@router.post("", response_model=DirectMessageOut, status_code=201)
def send_direct_message(
    data: DirectMessageIn,
    db: Session = Depends(get_db),
    user: User = Depends(current_user),
):
    recipient = db.query(User).filter(User.id == data.recipient_id, User.is_active.is_(True)).first()
    if not recipient:
        raise HTTPException(404, "Penerima tidak ditemukan")
    cid = _conversation_id(user.id, data.recipient_id)
    m = DirectMessage(
        conversation_id=cid,
        sender_id=user.id,
        recipient_id=data.recipient_id,
        body=data.body,
    )
    db.add(m)
    db.flush()
    audit.log(db, user, "direct_message_sent", "direct_message", m.id, f"to:{data.recipient_id}")
    db.commit()
    return DirectMessageOut.model_validate(m)


@router.get("/{mid}", response_model=DirectMessageOut)
def get_direct_message(mid: int, db: Session = Depends(get_db), user: User = Depends(current_user)):
    m = db.get(DirectMessage, mid)
    if not m:
        raise HTTPException(404, "Pesan tidak ditemukan")
    if m.sender_id != user.id and m.recipient_id != user.id:
        raise HTTPException(403, "Anda bukan pengirim atau penerima pesan ini")
    return DirectMessageOut.model_validate(m)


@router.patch("/{mid}/read", response_model=DirectMessageOut)
def mark_as_read(mid: int, db: Session = Depends(get_db), user: User = Depends(current_user)):
    m = db.get(DirectMessage, mid)
    if not m:
        raise HTTPException(404, "Pesan tidak ditemukan")
    if m.recipient_id != user.id:
        raise HTTPException(403, "Hanya penerima yang dapat menandai sebagai telah dibaca")
    m.read_at = utcnow()
    audit.log(db, user, "direct_message_read", "direct_message", mid, "")
    db.commit()
    return DirectMessageOut.model_validate(m)


@router.delete("/{mid}", status_code=204)
def delete_direct_message(mid: int, db: Session = Depends(get_db), user: User = Depends(current_user)):
    m = db.get(DirectMessage, mid)
    if not m:
        raise HTTPException(404, "Pesan tidak ditemukan")
    if m.sender_id != user.id and m.recipient_id != user.id:
        raise HTTPException(403, "Anda bukan pengirim atau penerima pesan ini")
    db.delete(m)
    audit.log(db, user, "direct_message_deleted", "direct_message", mid, "")
    db.commit()
    return None
