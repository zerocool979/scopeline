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
    Channel,
    ChatMessage,
    Engagement,
    User,
    utcnow,
)
from ..schemas import (
    ChannelIn,
    ChannelOut,
    ChatMessageIn,
    ChatMessageOut,
)

router = APIRouter(prefix="/api/engagements/{eid}/chat", tags=["chat"])


@router.get("/channels", response_model=list[ChannelOut])
def list_channels(eid: int, db: Session = Depends(get_db), user: User = Depends(current_user)):
    load_engagement(db, user, eid)
    return [ChannelOut.model_validate(c) for c in db.query(Channel).filter(Channel.engagement_id == eid).order_by(Channel.id.asc()).all()]


@router.post("/channels", response_model=ChannelOut, status_code=201)
def create_channel(
    eid: int,
    data: ChannelIn,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles(*STAFF)),
):
    e = load_engagement(db, user, eid)
    c = Channel(engagement_id=e.id, name=data.name, type=data.type, created_by_id=user.id)
    db.add(c)
    db.flush()
    audit.log(db, user, "channel_created", "channel", c.id, data.name)
    db.commit()
    return ChannelOut.model_validate(c)


@router.get("/channels/{cid}/messages", response_model=list[ChatMessageOut])
def list_messages(
    eid: int,
    cid: int,
    db: Session = Depends(get_db),
    user: User = Depends(current_user),
    limit: int = Query(100, ge=1, le=1000),
    offset: int = Query(0, ge=0),
):
    load_engagement(db, user, eid)
    channel = db.get(Channel, cid)
    if not channel or channel.engagement_id != eid:
        raise HTTPException(404, "Channel tidak ditemukan")
    q = db.query(ChatMessage).filter(ChatMessage.channel_id == cid).order_by(ChatMessage.created_at.desc())
    return [ChatMessageOut.model_validate(m) for m in q.offset(offset).limit(limit).all()]


@router.post("/channels/{cid}/messages", response_model=ChatMessageOut, status_code=201)
def post_message(
    eid: int,
    cid: int,
    data: ChatMessageIn,
    db: Session = Depends(get_db),
    user: User = Depends(current_user),
):
    load_engagement(db, user, eid)
    channel = db.get(Channel, cid)
    if not channel or channel.engagement_id != eid:
        raise HTTPException(404, "Channel tidak ditemukan")
    m = ChatMessage(
        channel_id=cid,
        author_id=user.id,
        body=data.body,
        entity_type=data.entity_type or "",
        entity_id=data.entity_id,
    )
    db.add(m)
    db.flush()
    audit.log(db, user, "chat_message_posted", "chat_message", m.id, channel.name)
    db.commit()
    return ChatMessageOut.model_validate(m)


@router.patch("/messages/{mid}", response_model=ChatMessageOut)
def edit_message(
    eid: int,
    mid: int,
    data: ChatMessageIn,
    db: Session = Depends(get_db),
    user: User = Depends(current_user),
):
    load_engagement(db, user, eid)
    m = db.get(ChatMessage, mid)
    if not m:
        raise HTTPException(404, "Pesan tidak ditemukan")
    channel = db.get(Channel, m.channel_id)
    if not channel or channel.engagement_id != eid:
        raise HTTPException(403, "Pesan bukan milik engagement ini")
    if m.author_id != user.id and user.role not in ("lead", "admin"):
        raise HTTPException(403, "Hanya pengirim atau lead/admin yang dapat mengedit")
    from datetime import UTC, datetime
    m.body = data.body
    m.entity_type = data.entity_type or ""
    m.entity_id = data.entity_id
    m.edited_at = datetime.now(UTC).replace(tzinfo=None)
    audit.log(db, user, "chat_message_edited", "chat_message", mid, "")
    db.commit()
    return ChatMessageOut.model_validate(m)


@router.delete("/messages/{mid}", status_code=204)
def delete_message(eid: int, mid: int, db: Session = Depends(get_db), user: User = Depends(current_user)):
    load_engagement(db, user, eid)
    m = db.get(ChatMessage, mid)
    if not m:
        raise HTTPException(404, "Pesan tidak ditemukan")
    channel = db.get(Channel, m.channel_id)
    if not channel or channel.engagement_id != eid:
        raise HTTPException(403, "Pesan bukan milik engagement ini")
    if m.author_id != user.id and user.role not in ("lead", "admin"):
        raise HTTPException(403, "Hanya pengirim atau lead/admin yang dapat menghapus")
    db.delete(m)
    audit.log(db, user, "chat_message_deleted", "chat_message", mid, "")
    db.commit()
    return None
