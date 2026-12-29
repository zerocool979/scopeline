"""Layanan otomasi alur kerja SCOPELINE.

Modul ini menyatukan aturan lintas-router agar alur otomatis konsisten:
- MoM -> ActionItem -> Ticket
- Remediation ticket otomatis saat finding disetujui
- Regression check otomatis setelah retest passed
- SLA breach dan escalation
"""
from __future__ import annotations

import hashlib
import json
import re
from datetime import date, datetime, timedelta

from sqlalchemy import func
from sqlalchemy.orm import Session

from . import audit
from .models import (
    ACTION_ITEM_STATUS,
    TICKET_PRIORITY,
    ActionItem,
    Engagement,
    Finding,
    MoM,
    MeetingSchedule,
    NotificationEscalation,
    RegressionCheck,
    RemediationTicket,
    Retest,
    SLAPolicy,
    Ticket,
    TicketSLA,
    User,
    utcnow,
)
from .notifications import engagement_recipients, notify, notify_many

_LINE_PREFIX = re.compile(r"^\s*(?:[-*]|\d+\.)\s+")


def _parse_date(value) -> date | None:
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    if not value:
        return None
    try:
        return date.fromisoformat(str(value)[:10])
    except ValueError:
        return None


def _normalise_action_item(raw, index: int) -> dict | None:
    if isinstance(raw, str):
        title = raw.strip()
        if not title:
            return None
        return {
            "title": title[:200],
            "description": "",
            "assignee_id": None,
            "due": None,
            "priority": "medium",
            "status": "open",
        }
    if not isinstance(raw, dict):
        return None
    title = raw.get("title") or raw.get("item") or raw.get("action") or raw.get("description")
    if not title:
        return None
    assignee = raw.get("assignee_id")
    try:
        assignee_id = int(assignee) if assignee not in (None, "") else None
    except (TypeError, ValueError):
        assignee_id = None
    priority = str(raw.get("priority") or "medium").lower()
    if priority not in TICKET_PRIORITY:
        priority = "medium"
    status = str(raw.get("status") or "open").lower()
    if status not in ACTION_ITEM_STATUS:
        status = "open"
    return {
        "title": str(title).strip()[:200],
        "description": str(raw.get("description") or "")[:10000],
        "assignee_id": assignee_id,
        "due": _parse_date(raw.get("due") or raw.get("due_date")),
        "priority": priority,
        "status": status,
    }


def parse_action_items(raw: str) -> list[dict]:
    """Terima JSON array/object atau teks baris-per-baris sebagai action item."""
    text = (raw or "").strip()
    if not text:
        return []
    data = None
    try:
        data = json.loads(text)
    except (TypeError, ValueError):
        data = None
    if data is None:
        items = [_LINE_PREFIX.sub("", line).strip() for line in text.splitlines()]
        data = [line for line in items if line]
    elif isinstance(data, dict):
        data = data.get("items", [data])
    elif not isinstance(data, list):
        data = [data]
    result = []
    for index, raw_item in enumerate(data):
        item = _normalise_action_item(raw_item, index)
        if item:
            result.append(item)
    return result


def next_ticket_number(db: Session, eid: int) -> int:
    last = db.query(func.max(Ticket.number)).filter(Ticket.engagement_id == eid).scalar() or 0
    return int(last) + 1


def _active_assignee_id(db: Session, assignee_id: int | None) -> int | None:
    if not assignee_id:
        return None
    exists = db.query(User.id).filter(User.id == assignee_id, User.is_active.is_(True)).first()
    return assignee_id if exists else None


def create_ticket_for_action_item(db: Session, action: ActionItem, actor: User, mom_id: int | None = None) -> Ticket:
    """Buat tiket operasional untuk satu action item dan tautkan keduanya."""
    ticket = Ticket(
        engagement_id=action.engagement_id,
        number=next_ticket_number(db, action.engagement_id),
        title=action.title[:200],
        description=action.description,
        type="task",
        priority=action.priority if action.priority in TICKET_PRIORITY else "medium",
        status="todo",
        reporter_id=actor.id if actor else action.created_by_id,
        assignee_id=_active_assignee_id(db, action.assignee_id),
        due_date=action.due,
        labels=f"action_item:{action.id}",
        linked_mom_id=mom_id if mom_id is not None else action.mom_id,
    )
    db.add(ticket)
    db.flush()
    action.ticket_id = ticket.id
    audit.log(db, actor, "action_item_auto_ticket", "action_item", action.id, f"ticket:{ticket.id}")
    return ticket


def sync_mom_action_items(db: Session, mom: MoM, actor: User, raw: str | None = None) -> list[ActionItem]:
    """Buat ActionItem dan Ticket untuk action_items MoM yang belum ada.

    Item yang sudah ada (berdasarkan mom_id + judul) tidak diduplikasi; item yang
    dihapus dari teks MoM tidak dihapus otomatis agar riwayat tetap aman.
    """
    existing = db.query(ActionItem).filter(ActionItem.mom_id == mom.id).all()
    seen = {item.title.strip().lower() for item in existing}
    created: list[ActionItem] = []
    for parsed in parse_action_items(raw if raw is not None else mom.action_items):
        key = parsed["title"].strip().lower()
        if not key or key in seen:
            continue
        assignee_id = _active_assignee_id(db, parsed["assignee_id"])
        action = ActionItem(
            engagement_id=mom.engagement_id,
            mom_id=mom.id,
            title=parsed["title"],
            description=parsed["description"],
            assignee_id=assignee_id,
            due=parsed["due"],
            priority=parsed["priority"],
            status=parsed["status"],
            created_by_id=actor.id,
        )
        db.add(action)
        db.flush()
        audit.log(db, actor, "action_item_created", "action_item", action.id, action.title)
        create_ticket_for_action_item(db, action, actor, mom_id=mom.id)
        created.append(action)
        seen.add(key)
    return created


def ensure_remediation_ticket(db: Session, finding: Finding, actor: User) -> tuple[RemediationTicket, bool]:
    """Pastikan finding approved memiliki remediation ticket (idempoten)."""
    existing = db.query(RemediationTicket).filter(RemediationTicket.finding_id == finding.id).first()
    if existing:
        return existing, False
    linked = (
        db.query(Ticket)
        .filter(Ticket.finding_id == finding.id)
        .order_by(Ticket.id.desc())
        .first()
    )
    description = ""
    if finding.impact:
        description += f"Dampak: {finding.impact}\n\n"
    if finding.recommendation:
        description += f"Rekomendasi: {finding.recommendation}"
    if not description.strip():
        description = finding.description or ""
    ticket = RemediationTicket(
        engagement_id=finding.engagement_id,
        finding_id=finding.id,
        ticket_id=linked.id if linked else None,
        title=f"Perbaiki: {finding.title}"[:200],
        description=description.strip(),
        status="open",
        due_date=finding.due_date,
    )
    db.add(ticket)
    db.flush()
    audit.log(db, actor, "remediation_ticket_auto_created", "remediation_ticket", ticket.id, f"finding:{finding.id}")
    return ticket, True


def ensure_regression_check(
    db: Session, finding: Finding, retest: Retest, actor: User | None
) -> tuple[RegressionCheck, bool]:
    """Buat regression check pending untuk finding yang baru retest_passed."""
    existing = (
        db.query(RegressionCheck)
        .filter(
            RegressionCheck.finding_id == finding.id,
            RegressionCheck.retest_round_id == retest.id,
        )
        .first()
    )
    if existing:
        return existing, False
    check = RegressionCheck(
        finding_id=finding.id,
        retest_round_id=retest.id,
        round_no=retest.round_no + 1,
        status="pending",
        tested_at=utcnow(),
        tester_id=retest.tester_id or (actor.id if actor else None),
        notes="Dibuat otomatis setelah retest passed; menunggu verifikasi regresi.",
    )
    db.add(check)
    db.flush()
    audit.log(db, actor, "regression_check_auto_created", "regression_check", check.id,
              f"finding:{finding.id}; retest:{retest.id}")
    return check, True


def upsert_fix_verification(
    db: Session, finding: Finding, retest: Retest, actor: User | None, reason: str = ""
) -> tuple["FixVerificationMatrix", bool]:
    """Sinkronkan baris matriks verifikasi perbaikan untuk (temuan, ronde) ini.

    Dipanggil otomatis setiap ronde retest dicatat sehingga matriks selalu
    memuat verdict, alasan, dan status per ronde (open -> fixed -> verified/regression).
    """
    from .models import FixVerificationMatrix  # impor lokal menghindari siklus

    status_map = {"passed": "verified", "failed": "open", "partial": "fixed"}
    row = (
        db.query(FixVerificationMatrix)
        .filter(
            FixVerificationMatrix.finding_id == finding.id,
            FixVerificationMatrix.round_no == retest.round_no,
        )
        .first()
    )
    created = row is None
    if created:
        row = FixVerificationMatrix(
            engagement_id=finding.engagement_id,
            finding_id=finding.id,
            round_no=retest.round_no,
            status=status_map[retest.result],
        )
        db.add(row)
    row.verdict = retest.result
    row.status = "regression" if (retest.result != "passed" and finding.status == "retest_passed") \
        else status_map[retest.result]
    row.reason = (reason or retest.notes or "")[:10000]
    row.verified_by_id = actor.id if actor else row.verified_by_id
    row.verified_at = utcnow()
    row.notes = f"ronde {retest.round_no}: {retest.result}"
    db.flush()
    audit.log(db, actor, "fix_verification_synced" if not created else "fix_verification_created",
              "fix_verification_matrix", row.id,
              f"finding:{finding.id} r{retest.round_no} verdict:{retest.result}")
    return row, created


def ensure_regression_sweep(
    db: Session, engagement: Engagement, retest: Retest, actor: User | None
) -> list[RegressionCheck]:
    """Ronde (akhir): temuan lain yang sudah retest_passed ikut diverifikasi ulang.

    Membuat regression check pending untuk setiap temuan lain berstatus
    retest_passed pada engagement yang sama, terkait ronde pemicu ini.
    """
    created: list[RegressionCheck] = []
    passed = (
        db.query(Finding)
        .filter(Finding.engagement_id == engagement.id, Finding.status == "retest_passed")
        .all()
    )
    for other in passed:
        if other.id == retest.finding_id:
            continue
        existing = (
            db.query(RegressionCheck)
            .filter(
                RegressionCheck.finding_id == other.id,
                RegressionCheck.retest_round_id == retest.id,
            )
            .first()
        )
        if existing:
            continue
        check, was_created = ensure_regression_check(db, other, retest, actor)
        if was_created:
            check.round_no = retest.round_no
            check.notes = (f"Ikut diverifikasi ulang pada ronde {retest.round_no} "
                           f"(regression check ronde akhir).")
            created.append(check)
    if created:
        db.flush()
        audit.log(db, actor, "regression_sweep_created", "engagement", engagement.id,
                  f"retest:{retest.id} temuan_diverifikasi_ulang:{len(created)}")
    return created


def record_ticket_status_change(db: Session, ticket: Ticket, new_status: str) -> None:
    """Perbarui timestamp respons/penyelesaian SLA saat status tiket berubah."""
    sla = db.query(TicketSLA).filter(TicketSLA.ticket_id == ticket.id).first()
    if not sla:
        return
    now = utcnow()
    if new_status not in ("backlog", "todo") and sla.first_responded_at is None:
        sla.first_responded_at = now
    if new_status in ("done", "cancelled"):
        if sla.resolved_at is None:
            sla.resolved_at = now
    else:
        sla.resolved_at = None


def sla_sweep(
    db: Session,
    engagement_ids: list[int] | None = None,
    *,
    actor: User | None = None,
    now: datetime | None = None,
) -> dict:
    """Periksa SLA tiket, tandai breach, buat notifikasi, dan eskalasi.

    Idempoten: flag response_breached/resolve_breached mencegah notifikasi ganda.
    """
    now = now or utcnow()
    if engagement_ids is not None and not engagement_ids:
        return {"checked": 0, "response_breached": 0, "resolve_breached": 0, "escalated": 0, "notifications": 0}
    query = db.query(TicketSLA).join(Ticket, TicketSLA.ticket_id == Ticket.id)
    if engagement_ids is not None:
        query = query.filter(Ticket.engagement_id.in_(engagement_ids))
    rows = query.all()
    checked = 0
    response_breached = 0
    resolve_breached = 0
    escalated = 0
    notifications = 0
    for sla in rows:
        ticket = db.get(Ticket, sla.ticket_id)
        if not ticket or ticket.status in ("done", "cancelled"):
            continue
        checked += 1
        policy = (
            db.query(SLAPolicy)
            .filter(
                SLAPolicy.engagement_id == ticket.engagement_id,
                SLAPolicy.ticket_type == ticket.type,
                SLAPolicy.priority == ticket.priority,
                SLAPolicy.is_active.is_(True),
            )
            .first()
        )
        events: list[tuple[str, datetime]] = []
        if (
            not sla.response_breached
            and sla.response_due_at
            and sla.first_responded_at is None
            and now > sla.response_due_at
        ):
            events.append(("response", sla.response_due_at))
        if (
            not sla.resolve_breached
            and sla.resolve_due_at
            and sla.resolved_at is None
            and now > sla.resolve_due_at
        ):
            events.append(("resolve", sla.resolve_due_at))
        for event, due in events:
            if event == "response":
                sla.response_breached = True
                response_breached += 1
            else:
                sla.resolve_breached = True
                resolve_breached += 1
            action = policy.breach_action if policy else "notify"
            escalate = action == "escalate"
            if escalate:
                sla.escalation_count = (sla.escalation_count or 0) + 1
                sla.escalated_at = now
                escalated += 1
            recipients: set[int] = {uid for uid in (ticket.assignee_id, ticket.reporter_id) if uid}
            role = policy.escalate_to_role if policy else "lead"
            if role:
                recipients.update(
                    uid for (uid,) in db.query(User.id).filter(
                        User.role == role, User.is_active.is_(True)
                    ).all()
                )
            title = f"SLA {event} breach: T-{ticket.number:03d} — {ticket.title}"
            body = (
                f"Tiket {ticket.title} melewati batas {event} ({due.isoformat(timespec='seconds')}). "
                f"Aksi: {action}."
            )
            created = []
            for uid in sorted(recipients):
                row = notify(db, uid, "sla", title[:200], body[:500], "ticket", ticket.id,
                             f"#/tickets/{ticket.id}", actor_id=None)
                if row:
                    created.append(row)
                    notifications += 1
            db.flush()
            if escalate:
                for row in created:
                    db.add(NotificationEscalation(
                        notification_id=row.id,
                        escalation_level=sla.escalation_count,
                        escalated_at=now,
                    ))
            audit.log(
                db, actor, f"sla_{event}_breached", "ticket_sla", sla.id,
                f"ticket:{ticket.id}; action:{action}; escalation:{sla.escalation_count}"
            )
    if checked or response_breached or resolve_breached:
        db.commit()
    return {
        "checked": checked,
        "response_breached": response_breached,
        "resolve_breached": resolve_breached,
        "escalated": escalated,
        "notifications": notifications,
    }


def review_entity_hash(entity_type: str, entity) -> str:
    """Hash konten entity untuk mendeteksi approval drift."""
    if entity_type == "finding":
        data = {
            "title": entity.title,
            "description": entity.description,
            "impact": entity.impact,
            "recommendation": entity.recommendation,
            "cvss_vector": entity.cvss_vector,
            "cvss_version": entity.cvss_version,
            "status": entity.status,
            "review_status": entity.review_status,
            "due_date": entity.due_date,
        }
    elif entity_type == "ticket":
        data = {
            "title": entity.title,
            "description": entity.description,
            "type": entity.type,
            "priority": entity.priority,
            "status": entity.status,
            "assignee_id": entity.assignee_id,
            "finding_id": entity.finding_id,
            "due_date": entity.due_date,
            "labels": entity.labels,
        }
    elif entity_type == "report_section":
        data = {
            "section": entity.section,
            "body": entity.body,
            "version": entity.version,
            "status": entity.status,
            "watermark": entity.watermark,
            "approved": entity.approved,
        }
    else:
        data = {"type": entity_type, "id": getattr(entity, "id", None)}
    payload = json.dumps(data, sort_keys=True, default=str, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(payload).hexdigest()


def run_due_meetings(db: Session, engagement_ids: list[int] | None = None, actor: User | None = None) -> dict:
    """Buat MoM draft otomatis untuk jadwal rapat yang sudah jatuh tempo."""
    today = date.today()
    if engagement_ids is not None and not engagement_ids:
        return {"checked": 0, "created": 0}
    query = db.query(MeetingSchedule).filter(
        MeetingSchedule.is_active.is_(True),
        MeetingSchedule.next_meeting_date.is_not(None),
        MeetingSchedule.next_meeting_date <= today,
    )
    if engagement_ids is not None:
        query = query.filter(MeetingSchedule.engagement_id.in_(engagement_ids))
    schedules = query.all()
    created = 0
    for schedule in schedules:
        engagement = db.get(Engagement, schedule.engagement_id)
        tickets = (
            db.query(Ticket)
            .filter(Ticket.engagement_id == schedule.engagement_id, Ticket.status.notin_(("done", "cancelled")))
            .order_by(Ticket.id.desc())
            .limit(10)
            .all()
        )
        findings = (
            db.query(Finding)
            .filter(
                Finding.engagement_id == schedule.engagement_id,
                Finding.status == "open",
                Finding.severity.in_(("critical", "high")),
            )
            .order_by(Finding.cvss_score.desc())
            .limit(10)
            .all()
        )
        agenda_lines = [f"Agenda otomatis untuk {schedule.meeting_type}:"]
        if tickets:
            agenda_lines.append("Open ticket: " + "; ".join(f"T-{t.number:03d} {t.title}" for t in tickets))
        if findings:
            agenda_lines.append(
                "Temuan kritis/tinggi terbuka: " + "; ".join(f"F-{f.number:03d} {f.title}" for f in findings)
            )
        if len(agenda_lines) == 1:
            agenda_lines.append("Tidak ada open ticket atau temuan kritis terbuka.")
        agenda = "\n".join(agenda_lines)
        mom = MoM(
            engagement_id=schedule.engagement_id,
            title=schedule.title[:200],
            date=today,
            attendees="",
            agenda=agenda,
            decisions="",
            action_items="",
            attachments="",
            status="draft",
            created_by_id=actor.id if actor else schedule.created_by_id,
        )
        db.add(mom)
        db.flush()
        days = 1 if schedule.meeting_type == "daily_standup" else 7
        schedule.next_meeting_date = (schedule.next_meeting_date or today) + timedelta(days=days)
        audit.log(db, actor, "meeting_schedule_run", "meeting_schedule", schedule.id,
                  f"mom:{mom.id}; next:{schedule.next_meeting_date}")
        if engagement:
            notify_many(
                db, engagement_recipients(engagement), "mom", f"MoM otomatis: {schedule.title}",
                agenda[:300], "mom", mom.id, f"#/engagements/{engagement.id}/governance",
                actor.id if actor else None,
            )
        created += 1
    if created:
        db.commit()
    return {"checked": len(schedules), "created": created}
