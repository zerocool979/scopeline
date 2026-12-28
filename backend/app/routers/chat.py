import json
from datetime import UTC, datetime

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session

from .. import audit
from ..database import SessionLocal, get_db
from ..deps import (
    STAFF,
    accessible_engagements,
    current_user,
    load_engagement,
    realtime_user,
    require_roles,
)
from ..models import (
    Channel,
    ChatMessage,
    Engagement,
    User,
    utcnow,
)
from ..realtime import clamp_timeout, presence, stream_chat_messages, with_ready
from ..schemas import (
    ChannelIn,
    ChannelOut,
    ChatMessageIn,
    ChatMessageOut,
    TypingIn,
)

SSE_HEADERS = {"Cache-Control": "no-cache", "X-Accel-Buffering": "no", "Connection": "keep-alive"}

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


def _mark_read(raw: str, user_id: int) -> str:
    try:
        data = json.loads(raw or "{}")
        if not isinstance(data, dict):
            data = {}
    except (ValueError, TypeError):
        data = {}
    data[str(user_id)] = datetime.now(UTC).replace(tzinfo=None).isoformat()
    return json.dumps(data)


@router.post("/messages/{mid}/read", response_model=ChatMessageOut)
def mark_message_read(
    eid: int,
    mid: int,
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
    m.read_receipt = _mark_read(m.read_receipt, user.id)
    db.flush()
    db.commit()
    return ChatMessageOut.model_validate(m)


@router.post("/channels/{cid}/typing", response_model=dict)
def set_typing(
    eid: int,
    cid: int,
    data: TypingIn | None = None,
    db: Session = Depends(get_db),
    user: User = Depends(current_user),
):
    load_engagement(db, user, eid)
    channel = db.get(Channel, cid)
    if not channel or channel.engagement_id != eid:
        raise HTTPException(404, "Channel tidak ditemukan")
    typing = bool(data is None or data.typing)
    if typing:
        presence.mark_typing(cid, user.id)
    else:
        presence.clear_typing(cid, user.id)
    return {"typing": typing, "presence": presence.snapshot(cid)}


@router.get("/channels/{cid}/presence", response_model=dict)
def get_presence(
    eid: int,
    cid: int,
    db: Session = Depends(get_db),
    user: User = Depends(current_user),
):
    load_engagement(db, user, eid)
    channel = db.get(Channel, cid)
    if not channel or channel.engagement_id != eid:
        raise HTTPException(404, "Channel tidak ditemukan")
    return presence.snapshot(cid)


@router.get("/channels/{cid}/stream")
def stream_messages(
    eid: int,
    cid: int,
    request: Request,
    after_id: int | None = Query(None, ge=0),
    timeout: float = Query(25.0, ge=0, le=60),
    user: User = Depends(realtime_user),
):
    with SessionLocal() as db:
        load_engagement(db, user, eid)
        channel = db.get(Channel, cid)
        if not channel or channel.engagement_id != eid:
            raise HTTPException(404, "Channel tidak ditemukan")
        if after_id is None:
            last = (
                db.query(ChatMessage.id)
                .filter(ChatMessage.channel_id == cid)
                .order_by(ChatMessage.id.desc())
                .first()
            )
            after_id = last[0] if last else 0
    presence.touch(cid, user.id)
    return StreamingResponse(
        with_ready(stream_chat_messages(cid, after_id, clamp_timeout(timeout), request),
                   {"channel_id": cid, "after_id": after_id}),
        media_type="text/event-stream",
        headers=SSE_HEADERS,
    )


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
