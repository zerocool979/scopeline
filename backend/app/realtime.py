"""Utilitas Server-Sent Events (SSE) berbasis polling database dan registry presence in-memory.

SSE memakai polling DB (bukan pub/sub in-memory) agar event yang dibuat dari threadpool
endpoint sinkron maupun proses lain tetap terkirim. Registry presence/typing bersifat
in-memory dan hanya akurat untuk satu worker; batasan ini didokumentasikan di README.
"""
import asyncio
import json
import time

from starlette.concurrency import run_in_threadpool

from .database import SessionLocal
from .models import ChatMessage, Notification

DEFAULT_TIMEOUT = 25.0
MAX_TIMEOUT = 60.0
POLL_INTERVAL = 0.25
HEARTBEAT_INTERVAL = 10.0
ONLINE_TTL = 30.0
TYPING_TTL = 5.0
BATCH_LIMIT = 200


def sse_event(event: str, data: dict) -> str:
    return f"event: {event}\ndata: {json.dumps(data, default=str)}\n\n"


def clamp_timeout(timeout: float | None) -> float:
    if timeout is None:
        return DEFAULT_TIMEOUT
    return max(0.0, min(float(timeout), MAX_TIMEOUT))


def fetch_chat_messages(channel_id: int, after_id: int, limit: int = BATCH_LIMIT) -> list[tuple[int, dict]]:
    from .schemas import ChatMessageOut

    with SessionLocal() as db:
        rows = (
            db.query(ChatMessage)
            .filter(ChatMessage.channel_id == channel_id, ChatMessage.id > after_id)
            .order_by(ChatMessage.id.asc())
            .limit(limit)
            .all()
        )
        return [(m.id, ChatMessageOut.model_validate(m).model_dump(mode="json")) for m in rows]


def fetch_user_notifications(user_id: int, after_id: int, limit: int = BATCH_LIMIT) -> list[tuple[int, dict]]:
    from .schemas import NotificationOut

    with SessionLocal() as db:
        rows = (
            db.query(Notification)
            .filter(Notification.user_id == user_id, Notification.id > after_id)
            .order_by(Notification.id.asc())
            .limit(limit)
            .all()
        )
        return [(n.id, NotificationOut.model_validate(n).model_dump(mode="json")) for n in rows]


async def _poll_stream(fetch, event_name: str, after_id: int, timeout: float, request=None):
    after = after_id
    deadline = time.monotonic() + timeout
    last_beat = time.monotonic()
    while True:
        if request is not None and await request.is_disconnected():
            return
        rows = await run_in_threadpool(fetch, after)
        for row_id, payload in rows:
            if row_id > after:
                after = row_id
            yield sse_event(event_name, payload)
        now = time.monotonic()
        if now >= deadline:
            yield sse_event("timeout", {"after_id": after})
            return
        if now - last_beat >= HEARTBEAT_INTERVAL:
            yield ": keepalive\n\n"
            last_beat = now
        if rows:
            continue
        await asyncio.sleep(POLL_INTERVAL)


async def with_ready(gen, payload: dict) -> None:
    yield sse_event("ready", payload)
    async for chunk in gen:
        yield chunk


def stream_chat_messages(channel_id: int, after_id: int, timeout: float = DEFAULT_TIMEOUT, request=None):
    return _poll_stream(lambda after: fetch_chat_messages(channel_id, after), "message", after_id, timeout, request)


def stream_user_notifications(user_id: int, after_id: int, timeout: float = DEFAULT_TIMEOUT, request=None):
    return _poll_stream(lambda after: fetch_user_notifications(user_id, after), "notification", after_id, timeout, request)


class _PresenceRegistry:
    def __init__(self) -> None:
        self._online: dict[tuple[int, int], float] = {}
        self._typing: dict[tuple[int, int], float] = {}

    def _prune(self, now: float) -> None:
        self._online = {k: v for k, v in self._online.items() if v > now}
        self._typing = {k: v for k, v in self._typing.items() if v > now}

    def touch(self, channel_id: int, user_id: int) -> None:
        self._online[(channel_id, user_id)] = time.monotonic() + ONLINE_TTL

    def mark_typing(self, channel_id: int, user_id: int) -> None:
        now = time.monotonic()
        self._online[(channel_id, user_id)] = now + ONLINE_TTL
        self._typing[(channel_id, user_id)] = now + TYPING_TTL

    def clear_typing(self, channel_id: int, user_id: int) -> None:
        self._typing.pop((channel_id, user_id), None)
        self.touch(channel_id, user_id)

    def snapshot(self, channel_id: int) -> dict:
        self._prune(time.monotonic())
        return {
            "online": sorted(uid for (cid, uid) in self._online if cid == channel_id),
            "typing": sorted(uid for (cid, uid) in self._typing if cid == channel_id),
        }

    def reset(self) -> None:
        self._online.clear()
        self._typing.clear()


presence = _PresenceRegistry()
