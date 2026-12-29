from datetime import UTC, datetime

import sqlalchemy as sa
from sqlalchemy import (
    Boolean,
    Column,
    Date,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    LargeBinary,
    String,
    Table,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import deferred, relationship

from .database import Base

ROLES = ("admin", "lead", "tester", "reviewer", "writer")
ENGAGEMENT_STATUS = ("draft", "active", "completed")
FINDING_STATUS = ("open", "fixed", "retest_passed", "false_positive", "accepted_risk", "duplicate")
REVIEW_STATUS = ("draft", "in_review", "approved", "changes_requested")
RETEST_RESULT = ("passed", "failed", "partial")
REPORT_KINDS = ("pretest", "retest", "executive_brief", "technical_appendix", "remediation_plan", "attestation")
TEMPLATE_STATUS = ("draft", "active", "archived")
TICKET_TYPES = ("task", "blocker", "change_request", "evidence_request", "infra", "client_query")
TICKET_PRIORITY = ("low", "medium", "high", "urgent")
TICKET_STATUS = ("backlog", "todo", "in_progress", "review", "done", "blocked", "cancelled")
ASSIGNMENT_STATUS = ("assigned", "accepted", "in_progress", "submitted", "completed", "rejected")
NOTIFICATION_KINDS = ("comment", "mention", "assignment", "ticket", "review", "approval", "retest", "system", "kickoff", "mom", "gate")
COMMENT_ENTITIES = ("finding", "ticket", "note", "evidence", "engagement", "mom", "report_section")
ASSIGNMENT_ENTITIES = ("ticket", "finding", "action_item", "milestone")
KICKOFF_ITEM_STATUS = ("todo", "in_progress", "done", "n_a")
MOMS_STATUS = ("draft", "reviewed", "published")
ACTION_ITEM_STATUS = ("open", "in_progress", "done", "blocked", "cancelled")
DECISION_STATUS = ("proposed", "accepted", "rejected", "superseded")
REVIEW_ROUND_STATUS = ("pending", "approved", "changes_requested", "blocked")
REPORT_SECTION_STATUS = ("draft", "in_review", "approved", "published")
CHANNEL_TYPE = ("general", "critical", "report", "client", "direct")
CHANGE_REQUEST_STATUS = ("proposed", "approved", "rejected", "cancelled", "implemented")
ASSET_TYPE = ("domain", "ip", "application", "api", "credential")
ASSET_ENVIRONMENT = ("production", "staging", "development", "testing")
ASSET_CRITICALITY = ("low", "medium", "high", "critical")
ROLE_RACI = ("R", "A", "C", "I")
STAKEHOLDER_ROLE = ("PM", "Head Offensive", "Tester", "Writer", "Client PIC", "Client Approver")
MOM_STATUS = ("draft", "reviewed", "published")
MOM_MEETING_TYPE = ("weekly_sync", "daily_standup", "pre_report_review", "retest_review")
PROGRAM_STATUS = ("planning", "active", "completed", "on_hold", "cancelled")
MILESTONE_STATUS = ("pending", "in_progress", "completed", "blocked", "cancelled")
BOARD_COLUMN_STATUS = ("backlog", "todo", "in_progress", "review", "done")
RAG_STATUS = ("red", "amber", "green")
ENGAGEMENT_PHASE = ("kickoff", "recon", "exploitation", "draft_report", "roe_final", "retest", "handover")
MILESTONE_GATE_STATUS = ("open", "approved", "blocked")
WORKFLOW_STATUS = ("active", "archived")
WORKLOG_ACTIVITY = ("investigation", "testing", "reporting", "review", "meeting", "other")
SLA_BREACH_ACTION = ("none", "escalate", "reassign", "notify")
SKILL_PROFICIENCY = ("beginner", "intermediate", "expert")
SUBSTITUTION_STATUS = ("active", "expired", "cancelled")
DELEGATION_TYPE = ("approval", "review", "all")


def utcnow() -> datetime:
    return datetime.now(UTC).replace(tzinfo=None)


engagement_members = Table(
    "engagement_members", Base.metadata,
    Column("engagement_id", ForeignKey("engagements.id", ondelete="CASCADE"), primary_key=True),
    Column("user_id", ForeignKey("users.id", ondelete="CASCADE"), primary_key=True),
    Column("conflict_warning", Boolean, default=False, nullable=False),
    Column("conflict_override_reason", Text, default="", nullable=False),
    Column("conflict_details", Text, default="", nullable=False),
    Column("added_by_id", Integer, ForeignKey("users.id", name="fk_engagement_members_added_by"), nullable=True),
    Column("added_at", DateTime, default=utcnow, nullable=True),
)


class User(Base):
    __tablename__ = "users"
    id = Column(Integer, primary_key=True)
    username = Column(String(64), unique=True, nullable=False, index=True)
    full_name = Column(String(120), nullable=False)
    password_hash = Column(String(255), nullable=False)
    role = Column(String(16), nullable=False)
    is_active = Column(Boolean, default=True, nullable=False)
    failed_attempts = Column(Integer, default=0, nullable=False)
    locked_until = Column(DateTime, nullable=True)
    totp_secret = Column(String(255), nullable=True)
    totp_enabled = Column(Boolean, default=False, nullable=False)
    token_version = Column(Integer, default=0, nullable=False)
    created_at = Column(DateTime, default=utcnow, nullable=False)


class Engagement(Base):
    __tablename__ = "engagements"
    id = Column(Integer, primary_key=True)
    name = Column(String(200), nullable=False)
    client = Column(String(200), nullable=False)
    scope = Column(Text, default="", nullable=False)
    start_date = Column(Date, nullable=False)
    end_date = Column(Date, nullable=False)
    roe_text = Column(Text, default="", nullable=False)
    roe_approved = Column(Boolean, default=False, nullable=False)
    roe_approved_by_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    roe_approved_at = Column(DateTime, nullable=True)
    roe_project_manager_approved_by_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    roe_project_manager_approved_at = Column(DateTime, nullable=True)
    roe_head_approved_by_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    roe_head_approved_at = Column(DateTime, nullable=True)
    program_id = Column(Integer, nullable=True, index=True)
    tenant_id = Column(Integer, ForeignKey("tenants.id", ondelete="SET NULL"), nullable=True, index=True)
    status = Column(String(16), default="draft", nullable=False, index=True)
    brand_name = Column(String(120), default="", nullable=False)
    brand_color = Column(String(16), default="", nullable=False)
    brand_logo = Column(String(500), default="", nullable=False)
    classification = Column(String(16), default="confidential", nullable=False)
    created_by_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    created_at = Column(DateTime, default=utcnow, nullable=False)

    members = relationship(
        "User", secondary=engagement_members,
        primaryjoin=(id == engagement_members.c.engagement_id),
        secondaryjoin=(User.id == engagement_members.c.user_id),
        foreign_keys=[engagement_members.c.engagement_id, engagement_members.c.user_id],
    )
    roe_approved_by = relationship("User", foreign_keys=[roe_approved_by_id])
    findings = relationship("Finding", cascade="all, delete-orphan", order_by="Finding.number")


class TesterUnavailability(Base):
    """Periode penguji tidak tersedia untuk penjadwalan engagement."""
    __tablename__ = "tester_unavailability"
    __table_args__ = (
        Index("ix_tester_unavailability_user_range", "user_id", "start_date", "end_date"),
    )
    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    start_date = Column(Date, nullable=False)
    end_date = Column(Date, nullable=False)
    period_type = Column(String(24), default="other", nullable=False)  # leave, training, other_assignment, other
    reason = Column(Text, default="", nullable=False)
    created_by_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    created_at = Column(DateTime, default=utcnow, nullable=False)
    updated_at = Column(DateTime, default=utcnow, onupdate=utcnow, nullable=False)

    user = relationship("User", foreign_keys=[user_id])
    created_by = relationship("User", foreign_keys=[created_by_id])


class Finding(Base):
    __tablename__ = "findings"
    __table_args__ = (UniqueConstraint("engagement_id", "number"),)
    id = Column(Integer, primary_key=True)
    engagement_id = Column(Integer, ForeignKey("engagements.id", ondelete="CASCADE"), nullable=False, index=True)
    number = Column(Integer, nullable=False)
    title = Column(String(200), nullable=False)
    description = Column(Text, default="", nullable=False)
    impact = Column(Text, default="", nullable=False)
    recommendation = Column(Text, default="", nullable=False)
    cvss_vector = Column(String(512), nullable=False)
    cvss_version = Column(String(8), default="4.0", nullable=False)
    cvss_score = Column(Float, nullable=False)
    severity = Column(String(12), nullable=False, index=True)
    cvss_legacy_vector = Column(String(512), nullable=True)
    cvss_legacy_score = Column(Float, nullable=True)
    cvss_legacy_severity = Column(String(12), nullable=True)
    cvss_legacy_version = Column(String(8), nullable=True)
    status = Column(String(16), default="open", nullable=False, index=True)
    retest_notes = Column(Text, default="", nullable=False)
    review_status = Column(String(24), default="draft", nullable=False, index=True)
    review_note = Column(Text, default="", nullable=False)
    due_date = Column(Date, nullable=True)
    created_by_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    created_at = Column(DateTime, default=utcnow, nullable=False)
    updated_at = Column(DateTime, default=utcnow, onupdate=utcnow, nullable=False)
    # PoC Structured Field
    poc_steps = Column(Text, default="", nullable=False)
    poc_request = Column(Text, default="", nullable=False)
    poc_response = Column(Text, default="", nullable=False)
    poc_screenshot = Column(String(500), default="", nullable=False)
    poc_video = Column(String(500), default="", nullable=False)
    cvss_custom_score = Column(Float, nullable=True)
    cvss_custom_note = Column(String(500), default="", nullable=False)
    status_reason = Column(Text, default="", nullable=False)
    risk_accepted_until = Column(Date, nullable=True)

    evidence = relationship("Evidence", cascade="all, delete-orphan", order_by="Evidence.id",
                            foreign_keys="Evidence.finding_id", back_populates="finding")
    retests = relationship("Retest", cascade="all, delete-orphan", order_by="Retest.round_no",
                           back_populates="finding")
    target_asset = relationship("FindingTargetAsset", back_populates="finding", uselist=False,
                                cascade="all, delete-orphan")


class Evidence(Base):
    __tablename__ = "evidence"
    id = Column(Integer, primary_key=True)
    finding_id = Column(Integer, ForeignKey("findings.id", ondelete="CASCADE"), nullable=False, index=True)
    retest_id = Column(Integer, ForeignKey("retests.id", ondelete="CASCADE"), nullable=True, index=True)
    filename = Column(String(255), nullable=False)
    stored_name = Column(String(64), nullable=False)
    content_type = Column(String(64), nullable=False)
    size = Column(Integer, nullable=False)
    data = deferred(Column(LargeBinary, nullable=True))  # terisi bila EVIDENCE_IN_DB=1
    uploaded_by_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    uploaded_at = Column(DateTime, default=utcnow, nullable=False)

    finding = relationship("Finding", foreign_keys=[finding_id], back_populates="evidence")
    retest = relationship("Retest", foreign_keys=[retest_id], back_populates="evidence")


class Retest(Base):
    """Satu ronde verifikasi ulang (retest) atas sebuah temuan."""
    __tablename__ = "retests"
    __table_args__ = (UniqueConstraint("finding_id", "round_no"),)
    id = Column(Integer, primary_key=True)
    finding_id = Column(Integer, ForeignKey("findings.id", ondelete="CASCADE"), nullable=False, index=True)
    round_no = Column(Integer, nullable=False)
    result = Column(String(16), nullable=False)
    tested_at = Column(Date, nullable=False)
    planned_at = Column(Date, nullable=True)
    checklist = Column(Text, default="", nullable=False)  # JSON list {item, done}
    notes = Column(Text, default="", nullable=False)
    tester_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    created_at = Column(DateTime, default=utcnow, nullable=False)

    finding = relationship("Finding", back_populates="retests")
    tester = relationship("User", foreign_keys=[tester_id])
    evidence = relationship("Evidence", foreign_keys="Evidence.retest_id", back_populates="retest",
                            order_by="Evidence.id")


class FindingTemplate(Base):
    __tablename__ = "finding_templates"
    id = Column(Integer, primary_key=True)
    title = Column(String(200), nullable=False)
    description = Column(Text, default="", nullable=False)
    impact = Column(Text, default="", nullable=False)
    recommendation = Column(Text, default="", nullable=False)
    cvss_vector = Column(String(512), nullable=False)
    cvss_version = Column(String(8), default="4.0", nullable=False)
    standard = Column(String(64), default="", nullable=False)
    standard_ref = Column(String(120), default="", nullable=False)
    category = Column(String(64), default="", nullable=False)
    version = Column(Integer, default=1, nullable=False)
    family_id = Column(Integer, nullable=True)
    is_latest = Column(Boolean, default=True, nullable=False)
    created_by_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    created_at = Column(DateTime, default=utcnow, nullable=True)

    created_by = relationship("User", foreign_keys=[created_by_id])


class AuditLog(Base):
    __tablename__ = "audit_log"
    id = Column(Integer, primary_key=True)
    created_at = Column(DateTime, default=utcnow, nullable=False, index=True)
    user_id = Column(Integer, nullable=True)
    username = Column(String(64), nullable=False, default="-")
    action = Column(String(64), nullable=False)
    entity = Column(String(32), default="", nullable=False)
    entity_id = Column(Integer, nullable=True)
    detail = Column(String(1000), default="", nullable=False)
    # Rantai hash immutable (Tahap 11): entry_hash = SHA-256(prev_hash | payload)
    prev_entry_hash = Column(String(64), nullable=True)
    entry_hash = Column(String(64), nullable=True)


class NoteTemplate(Base):
    """Templat catatan pentester (Markdown)."""
    __tablename__ = "note_templates"
    id = Column(Integer, primary_key=True)
    name = Column(String(120), unique=True, nullable=False)
    content = Column(Text, default="", nullable=False)
    is_default = Column(Boolean, default=False, nullable=False)
    updated_by_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    created_at = Column(DateTime, default=utcnow, nullable=False)
    updated_at = Column(DateTime, default=utcnow, onupdate=utcnow, nullable=False)


class Note(Base):
    """Catatan Markdown per engagement. owner_id NULL = catatan tim; selain itu catatan pribadi penguji."""
    __tablename__ = "notes"
    id = Column(Integer, primary_key=True)
    engagement_id = Column(Integer, ForeignKey("engagements.id", ondelete="CASCADE"), nullable=False, index=True)
    owner_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    title = Column(String(200), nullable=False)
    content = Column(Text, default="", nullable=False)
    version = Column(Integer, default=1, nullable=False)
    created_at = Column(DateTime, default=utcnow, nullable=False)
    updated_at = Column(DateTime, default=utcnow, onupdate=utcnow, nullable=False)
    updated_by_id = Column(Integer, ForeignKey("users.id"), nullable=True)

    owner = relationship("User", foreign_keys=[owner_id])
    versions = relationship("NoteVersion", cascade="all, delete-orphan", order_by="NoteVersion.version")


class NoteVersion(Base):
    __tablename__ = "note_versions"
    __table_args__ = (UniqueConstraint("note_id", "version"),)
    id = Column(Integer, primary_key=True)
    note_id = Column(Integer, ForeignKey("notes.id", ondelete="CASCADE"), nullable=False, index=True)
    version = Column(Integer, nullable=False)
    content = Column(Text, default="", nullable=False)
    edited_by_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    created_at = Column(DateTime, default=utcnow, nullable=False)

    editor = relationship("User", foreign_keys=[edited_by_id])


class ReportApproval(Base):
    """Persetujuan laporan oleh Project Manager (lead) dan Engineer-Head (reviewer)."""
    __tablename__ = "report_approvals"
    __table_args__ = (UniqueConstraint("engagement_id", "kind", "approver_role", name="uq_report_approval_role"),)
    id = Column(Integer, primary_key=True)
    engagement_id = Column(Integer, ForeignKey("engagements.id", ondelete="CASCADE"), nullable=False, index=True)
    kind = Column(String(16), nullable=False)
    approver_role = Column(String(16), nullable=False)
    approved_by_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    fingerprint = Column(String(64), nullable=False)
    approved_at = Column(DateTime, default=utcnow, nullable=False)


class PublishedReport(Base):
    """Arsip laporan terpublikasi (checksum, immutable) untuk portal klien."""
    __tablename__ = "published_reports"
    id = Column(Integer, primary_key=True)
    engagement_id = Column(Integer, ForeignKey("engagements.id", ondelete="CASCADE"), nullable=False, index=True)
    kind = Column(String(24), nullable=False)
    fingerprint = Column(String(64), nullable=False)
    checksum_sha256 = Column(String(64), nullable=False)
    published_by_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    published_at = Column(DateTime, default=utcnow, nullable=False)

    engagement = relationship("Engagement")
    published_by = relationship("User", foreign_keys=[published_by_id])


class ClientPortalToken(Base):
    """Token akses portal klien tanpa akun (viewer atau guest reviewer terbatas)."""
    __tablename__ = "client_portal_tokens"
    id = Column(Integer, primary_key=True)
    engagement_id = Column(Integer, ForeignKey("engagements.id", ondelete="CASCADE"), nullable=False, index=True)
    token_hash = Column(String(64), nullable=False, unique=True)
    label = Column(String(120), default="", nullable=False)
    kind = Column(String(16), default="viewer", nullable=False)  # viewer | guest_reviewer
    scope_findings = Column(Text, default="", nullable=False)  # JSON list id temuan untuk guest reviewer
    created_by_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    created_at = Column(DateTime, default=utcnow, nullable=False)
    expires_at = Column(DateTime, nullable=True)
    revoked_at = Column(DateTime, nullable=True)
    last_used_at = Column(DateTime, nullable=True)

    engagement = relationship("Engagement")
    created_by = relationship("User", foreign_keys=[created_by_id])


class FindingAcknowledgment(Base):
    """Pengakuan klien atas temuan: pilih perbaikan atau terima risiko."""
    __tablename__ = "finding_acknowledgments"
    id = Column(Integer, primary_key=True)
    finding_id = Column(Integer, ForeignKey("findings.id", ondelete="CASCADE"), nullable=False, index=True)
    portal_token_id = Column(Integer, ForeignKey("client_portal_tokens.id", ondelete="SET NULL"), nullable=True)
    decision = Column(String(16), nullable=False)  # fix_planned | accept_risk
    note = Column(Text, default="", nullable=False)
    client_name = Column(String(120), default="", nullable=False)
    valid_until = Column(Date, nullable=True)
    source_hash = Column(String(64), default="", nullable=False)
    acknowledged_at = Column(DateTime, default=utcnow, nullable=False)

    finding = relationship("Finding")


class ClientSubmission(Base):
    """Pertanyaan/klarifikasi/permintaan retest dari portal klien masuk ke inbox tim."""
    __tablename__ = "client_submissions"
    id = Column(Integer, primary_key=True)
    engagement_id = Column(Integer, ForeignKey("engagements.id", ondelete="CASCADE"), nullable=False, index=True)
    portal_token_id = Column(Integer, ForeignKey("client_portal_tokens.id", ondelete="SET NULL"), nullable=True)
    title = Column(String(200), nullable=False)
    body = Column(Text, default="", nullable=False)
    kind = Column(String(24), default="question", nullable=False)  # question | clarification | retest_request
    status = Column(String(16), default="open", nullable=False, index=True)
    ticket_id = Column(Integer, ForeignKey("tickets.id", ondelete="SET NULL"), nullable=True)
    created_at = Column(DateTime, default=utcnow, nullable=False)

    engagement = relationship("Engagement")
    ticket = relationship("Ticket")


class ReportTemplate(Base):
    """Templat laporan DOCX berversi per jenis (pretest/retest). Disimpan di database (hosting tanpa disk persisten)."""
    __tablename__ = "report_templates"
    __table_args__ = (UniqueConstraint("kind", "version"),)
    id = Column(Integer, primary_key=True)
    kind = Column(String(16), nullable=False, index=True)
    version = Column(Integer, nullable=False)
    status = Column(String(16), default="draft", nullable=False)
    filename = Column(String(255), nullable=False)
    notes = Column(String(500), default="", nullable=False)
    size = Column(Integer, nullable=False)
    data = deferred(Column(LargeBinary, nullable=False))
    created_by_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    created_at = Column(DateTime, default=utcnow, nullable=False)
    activated_at = Column(DateTime, nullable=True)

    created_by = relationship("User", foreign_keys=[created_by_id])


class ReportShareLink(Base):
    """Tautan unduh laporan final untuk klien tanpa akun."""
    __tablename__ = "report_share_links"
    __table_args__ = (
        Index("ix_report_share_links_engagement_kind", "engagement_id", "report_kind"),
    )
    id = Column(Integer, primary_key=True)
    engagement_id = Column(Integer, ForeignKey("engagements.id", ondelete="CASCADE"), nullable=False, index=True)
    report_kind = Column(String(16), nullable=False)  # pretest, retest
    token = Column(String(64), unique=True, index=True, nullable=False)
    access_code_hash = Column(String(128), nullable=False)
    approval_fingerprint = Column(String(64), nullable=False)
    expires_at = Column(DateTime, nullable=False)
    max_downloads = Column(Integer, default=1, nullable=False)
    download_count = Column(Integer, default=0, nullable=False)
    revoked_at = Column(DateTime, nullable=True)
    last_downloaded_at = Column(DateTime, nullable=True)
    created_by_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    created_at = Column(DateTime, default=utcnow, nullable=False)

    engagement = relationship("Engagement")
    created_by = relationship("User", foreign_keys=[created_by_id])


class Ticket(Base):
    """Tiket operasional per engagement (berbeda dari Finding yang merupakan kerentanan)."""
    __tablename__ = "tickets"
    __table_args__ = (UniqueConstraint("engagement_id", "number"),)
    id = Column(Integer, primary_key=True)
    engagement_id = Column(Integer, ForeignKey("engagements.id", ondelete="CASCADE"), nullable=False, index=True)
    number = Column(Integer, nullable=False)
    title = Column(String(200), nullable=False)
    description = Column(Text, default="", nullable=False)
    type = Column(String(24), default="task", nullable=False)
    priority = Column(String(16), default="medium", nullable=False, index=True)
    status = Column(String(16), default="todo", nullable=False, index=True)
    reporter_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    assignee_id = Column(Integer, ForeignKey("users.id"), nullable=True, index=True)
    finding_id = Column(Integer, ForeignKey("findings.id", ondelete="SET NULL"), nullable=True)
    due_date = Column(Date, nullable=True)
    labels = Column(String(500), default="", nullable=False)
    linked_mom_id = Column(Integer, ForeignKey("moms.id", ondelete="SET NULL"), nullable=True, index=True)
    created_at = Column(DateTime, default=utcnow, nullable=False)
    updated_at = Column(DateTime, default=utcnow, onupdate=utcnow, nullable=False)
    closed_at = Column(DateTime, nullable=True)

    engagement = relationship("Engagement")
    reporter = relationship("User", foreign_keys=[reporter_id])
    assignee = relationship("User", foreign_keys=[assignee_id])
    finding = relationship("Finding", foreign_keys=[finding_id])


class Comment(Base):
    """Komentar berulir (threaded) pada entitas dalam satu engagement."""
    __tablename__ = "comments"
    __table_args__ = (Index("ix_comments_entity", "entity_type", "entity_id"),)
    id = Column(Integer, primary_key=True)
    engagement_id = Column(Integer, ForeignKey("engagements.id", ondelete="CASCADE"), nullable=False, index=True)
    entity_type = Column(String(24), nullable=False)
    entity_id = Column(Integer, nullable=False)
    parent_id = Column(Integer, ForeignKey("comments.id", ondelete="CASCADE"), nullable=True, index=True)
    author_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    body = Column(Text, nullable=False)
    pinned = Column(Boolean, default=False, nullable=False)
    resolved = Column(Boolean, default=False, nullable=False)
    resolved_by_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    edited_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=utcnow, nullable=False)
    updated_at = Column(DateTime, default=utcnow, onupdate=utcnow, nullable=False)

    author = relationship("User", foreign_keys=[author_id])
    resolver = relationship("User", foreign_keys=[resolved_by_id])


class Assignment(Base):
    """Penugasan generik untuk tiket, temuan, action item, atau milestone."""
    __tablename__ = "assignments"
    __table_args__ = (Index("ix_assignments_assignable", "assignable_type", "assignable_id"),)
    id = Column(Integer, primary_key=True)
    engagement_id = Column(Integer, ForeignKey("engagements.id", ondelete="CASCADE"), nullable=False, index=True)
    assignable_type = Column(String(24), nullable=False)
    assignable_id = Column(Integer, nullable=False)
    assignee_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    reviewer_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    delegated_by_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    status = Column(String(24), default="assigned", nullable=False, index=True)
    capacity_pct = Column(Integer, default=100, nullable=False)
    due_date = Column(Date, nullable=True)
    handover_note = Column(Text, default="", nullable=False)
    created_at = Column(DateTime, default=utcnow, nullable=False)
    updated_at = Column(DateTime, default=utcnow, onupdate=utcnow, nullable=False)

    engagement = relationship("Engagement")
    assignee = relationship("User", foreign_keys=[assignee_id])
    reviewer = relationship("User", foreign_keys=[reviewer_id])
    delegated_by = relationship("User", foreign_keys=[delegated_by_id])


class Skill(Base):
    """Keahlian untuk skill tags & roster (Web, API, Mobile, Cloud, AD, dll.)."""
    __tablename__ = "skills"
    id = Column(Integer, primary_key=True)
    name = Column(String(100), nullable=False, unique=True, index=True)
    category = Column(String(50), default="", nullable=False)
    description = Column(Text, default="", nullable=False)
    created_at = Column(DateTime, default=utcnow, nullable=False)
    updated_at = Column(DateTime, default=utcnow, onupdate=utcnow, nullable=False)

    users = relationship("UserSkill", back_populates="skill")


class UserSkill(Base):
    """Hubungan user dengan keahlian (roster)."""
    __tablename__ = "user_skills"
    __table_args__ = (UniqueConstraint("user_id", "skill_id", name="uq_user_skill"),)
    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    skill_id = Column(Integer, ForeignKey("skills.id", ondelete="CASCADE"), nullable=False, index=True)
    proficiency = Column(String(20), default="intermediate", nullable=False)  # beginner, intermediate, expert
    created_at = Column(DateTime, default=utcnow, nullable=False)

    user = relationship("User")
    skill = relationship("Skill", back_populates="users")


class Substitution(Base):
    """Penyebab pengganti (backup owner) untuk assignment selama on-call / insiden."""
    __tablename__ = "substitutions"
    __table_args__ = (Index("ix_substitutions_engagement", "engagement_id"),)
    id = Column(Integer, primary_key=True)
    engagement_id = Column(Integer, ForeignKey("engagements.id", ondelete="CASCADE"), nullable=False, index=True)
    original_owner_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    substitute_owner_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    assignable_type = Column(String(24), nullable=False)
    assignable_id = Column(Integer, nullable=False)
    reason = Column(Text, default="", nullable=False)
    start_at = Column(DateTime, nullable=False)
    end_at = Column(DateTime, nullable=True)
    is_active = Column(Boolean, default=True, nullable=False)
    created_by_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    created_at = Column(DateTime, default=utcnow, nullable=False)
    updated_at = Column(DateTime, default=utcnow, onupdate=utcnow, nullable=False)

    engagement = relationship("Engagement")
    original_owner = relationship("User", foreign_keys=[original_owner_id])
    substitute_owner = relationship("User", foreign_keys=[substitute_owner_id])
    created_by = relationship("User", foreign_keys=[created_by_id])


class ApprovalDelegation(Base):
    """Delegasi approval sementara (out-of-office) untuk lead/reviewer."""
    __tablename__ = "approval_delegations"
    __table_args__ = (Index("ix_approval_delegations_engagement", "engagement_id"),)
    id = Column(Integer, primary_key=True)
    engagement_id = Column(Integer, ForeignKey("engagements.id", ondelete="CASCADE"), nullable=False, index=True)
    delegator_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    delegatee_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    delegation_type = Column(String(32), nullable=False)  # approval, review, all
    start_at = Column(DateTime, nullable=False)
    end_at = Column(DateTime, nullable=True)
    is_active = Column(Boolean, default=True, nullable=False)
    reason = Column(Text, default="", nullable=False)
    created_by_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    created_at = Column(DateTime, default=utcnow, nullable=False)
    updated_at = Column(DateTime, default=utcnow, onupdate=utcnow, nullable=False)

    engagement = relationship("Engagement")
    delegator = relationship("User", foreign_keys=[delegator_id])
    delegatee = relationship("User", foreign_keys=[delegatee_id])
    created_by = relationship("User", foreign_keys=[created_by_id])


class Notification(Base):
    """Kotak masuk notifikasi per pengguna."""
    __tablename__ = "notifications"
    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    actor_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    kind = Column(String(24), default="system", nullable=False)
    title = Column(String(200), nullable=False)
    body = Column(String(500), default="", nullable=False)
    entity_type = Column(String(24), default="", nullable=False)
    entity_id = Column(Integer, nullable=True)
    link = Column(String(255), default="", nullable=False)
    read_at = Column(DateTime, nullable=True, index=True)
    created_at = Column(DateTime, default=utcnow, nullable=False, index=True)

    actor = relationship("User", foreign_keys=[actor_id])

    @property
    def read(self) -> bool:
        return self.read_at is not None


class KickoffItem(Base):
    """Item dalam Kickoff Checklist per engagement (template dari lead)."""
    __tablename__ = "kickoff_items"
    id = Column(Integer, primary_key=True)
    engagement_id = Column(Integer, ForeignKey("engagements.id", ondelete="CASCADE"), nullable=False, index=True)
    item = Column(String(300), nullable=False)
    owner_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    due_date = Column(Date, nullable=True)
    status = Column(String(16), default="todo", nullable=False, index=True)
    evidence_file = Column(String(255), default="", nullable=False)
    version = Column(Integer, default=1, nullable=False)
    created_at = Column(DateTime, default=utcnow, nullable=False)
    updated_at = Column(DateTime, default=utcnow, onupdate=utcnow, nullable=False)

    engagement = relationship("Engagement")
    owner = relationship("User", foreign_keys=[owner_id])


class Webhook(Base):
    """Endpoint outbound untuk event SCOPELINE (HMAC signature + retry + log)."""
    __tablename__ = "webhooks"
    id = Column(Integer, primary_key=True)
    engagement_id = Column(Integer, ForeignKey("engagements.id", ondelete="CASCADE"), nullable=True, index=True)
    url = Column(String(2000), nullable=False)
    secret_encrypted = Column(Text, nullable=False)
    events = Column(Text, default="", nullable=False)  # JSON list nama event
    active = Column(Boolean, default=True, nullable=False)
    created_by_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    created_at = Column(DateTime, default=utcnow, nullable=False)

    engagement = relationship("Engagement")
    created_by = relationship("User", foreign_keys=[created_by_id])
    deliveries = relationship("WebhookDelivery", cascade="all, delete-orphan",
                              order_by="WebhookDelivery.id", back_populates="webhook")


class WebhookDelivery(Base):
    """Log pengiriman webhook dengan percobaan ulang dan kode respons."""
    __tablename__ = "webhook_deliveries"
    id = Column(Integer, primary_key=True)
    webhook_id = Column(Integer, ForeignKey("webhooks.id", ondelete="CASCADE"), nullable=False, index=True)
    event = Column(String(64), nullable=False)
    payload = Column(Text, default="", nullable=False)
    signature = Column(String(128), default="", nullable=False)
    status = Column(String(16), default="pending", nullable=False)  # pending | delivered | failed
    attempts = Column(Integer, default=0, nullable=False)
    response_code = Column(Integer, nullable=True)
    last_error = Column(Text, default="", nullable=False)
    created_at = Column(DateTime, default=utcnow, nullable=False)
    delivered_at = Column(DateTime, nullable=True)

    webhook = relationship("Webhook", back_populates="deliveries")


class ApiToken(Base):
    """Token API untuk service account (sk-...), scoping opsional."""
    __tablename__ = "api_tokens"
    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    token_hash = Column(String(64), nullable=False, unique=True)
    name = Column(String(120), default="", nullable=False)
    scopes = Column(String(500), default="", nullable=False)
    created_by_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    created_at = Column(DateTime, default=utcnow, nullable=False)
    expires_at = Column(DateTime, nullable=True)
    revoked_at = Column(DateTime, nullable=True)
    last_used_at = Column(DateTime, nullable=True)

    user = relationship("User", foreign_keys=[user_id])


DATA_CLASSIFICATIONS = ("public", "internal", "confidential", "restricted")
INVOICE_STATUS = ("draft", "sent", "paid", "cancelled")
CONTRACT_STATUS = ("draft", "active", "completed", "cancelled")


class Contract(Base):
    """Kontrak klien per engagement (nilai, model tagihan, milestone)."""
    __tablename__ = "contracts"
    id = Column(Integer, primary_key=True)
    engagement_id = Column(Integer, ForeignKey("engagements.id", ondelete="CASCADE"), nullable=False, index=True)
    client_name = Column(String(200), default="", nullable=False)
    value = Column(Float, default=0, nullable=False)
    currency = Column(String(8), default="IDR", nullable=False)
    billing_model = Column(String(24), default="fixed_price", nullable=False)  # fixed_price | t_m | milestone
    rate_card = Column(Float, nullable=True)  # tarif per jam untuk time & material
    start_date = Column(Date, nullable=True)
    end_date = Column(Date, nullable=True)
    status = Column(String(16), default="active", nullable=False, index=True)
    notes = Column(Text, default="", nullable=False)
    created_by_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    created_at = Column(DateTime, default=utcnow, nullable=False)
    updated_at = Column(DateTime, default=utcnow, onupdate=utcnow, nullable=False)

    engagement = relationship("Engagement")
    created_by = relationship("User", foreign_keys=[created_by_id])
    milestones = relationship("ContractMilestone", cascade="all, delete-orphan",
                              order_by="ContractMilestone.id", back_populates="contract")
    invoices = relationship("Invoice", cascade="all, delete-orphan",
                            order_by="Invoice.id", back_populates="contract")


class ContractMilestone(Base):
    """Milestone tagihan dalam kontrak."""
    __tablename__ = "contract_milestones"
    id = Column(Integer, primary_key=True)
    contract_id = Column(Integer, ForeignKey("contracts.id", ondelete="CASCADE"), nullable=False, index=True)
    name = Column(String(200), nullable=False)
    amount = Column(Float, default=0, nullable=False)
    due_date = Column(Date, nullable=True)
    status = Column(String(16), default="pending", nullable=False)  # pending | completed | invoiced

    contract = relationship("Contract", back_populates="milestones")


class Invoice(Base):
    """Tagihan (manual; gateway pembayaran menyusul bila kredensial tersedia)."""
    __tablename__ = "invoices"
    id = Column(Integer, primary_key=True)
    contract_id = Column(Integer, ForeignKey("contracts.id", ondelete="CASCADE"), nullable=False, index=True)
    number = Column(String(64), default="", nullable=False)
    amount = Column(Float, default=0, nullable=False)
    currency = Column(String(8), default="IDR", nullable=False)
    status = Column(String(16), default="draft", nullable=False, index=True)
    due_date = Column(Date, nullable=True)
    issued_at = Column(DateTime, nullable=True)
    paid_at = Column(DateTime, nullable=True)
    notes = Column(Text, default="", nullable=False)

    contract = relationship("Contract", back_populates="invoices")


class Tenant(Base):
    """Organisasi penyewa (multi-tenancy shared schema dengan tenant_id)."""
    __tablename__ = "tenants"
    id = Column(Integer, primary_key=True)
    name = Column(String(200), nullable=False)
    slug = Column(String(64), nullable=False, unique=True)
    is_active = Column(Boolean, default=True, nullable=False)
    created_at = Column(DateTime, default=utcnow, nullable=False)


class FeatureFlag(Base):
    """Feature flag untuk peluncuran bertahap."""
    __tablename__ = "feature_flags"
    id = Column(Integer, primary_key=True)
    key = Column(String(64), nullable=False, unique=True)
    enabled = Column(Boolean, default=False, nullable=False)
    description = Column(String(500), default="", nullable=False)
    updated_by_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    updated_at = Column(DateTime, default=utcnow, onupdate=utcnow, nullable=False)


class BackupRecord(Base):
    """Metadata snapshot backup (checksum + path), dibuat oleh backup job."""
    __tablename__ = "backup_records"
    id = Column(Integer, primary_key=True)
    kind = Column(String(24), default="snapshot", nullable=False)
    path = Column(String(500), nullable=False)
    checksum_sha256 = Column(String(64), nullable=False)
    size_bytes = Column(Integer, default=0, nullable=False)
    created_by_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    created_at = Column(DateTime, default=utcnow, nullable=False)


class DashboardView(Base):
    """Tata letak dasbor kustom per pengguna (widget JSON)."""
    __tablename__ = "dashboard_views"
    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    engagement_id = Column(Integer, ForeignKey("engagements.id", ondelete="CASCADE"), nullable=True)
    name = Column(String(120), default="", nullable=False)
    widgets = Column(Text, default="", nullable=False)  # JSON list widget
    created_at = Column(DateTime, default=utcnow, nullable=False)
    updated_at = Column(DateTime, default=utcnow, onupdate=utcnow, nullable=False)

    user = relationship("User", foreign_keys=[user_id])


class MoM(Base):
    """Minutes of Meeting: title, date, attendees, decisions, action items, attachments."""
    __tablename__ = "moms"
    id = Column(Integer, primary_key=True)
    engagement_id = Column(Integer, ForeignKey("engagements.id", ondelete="CASCADE"), nullable=False, index=True)
    title = Column(String(200), nullable=False)
    date = Column(Date, nullable=False)
    attendees = Column(Text, default="", nullable=False)
    agenda = Column(Text, default="", nullable=False)
    decisions = Column(Text, default="", nullable=False)  # JSON string of decisions
    action_items = Column(Text, default="", nullable=False)  # JSON string of action items
    attachments = Column(Text, default="", nullable=False)  # JSON string of attachment refs
    status = Column(String(16), default="draft", nullable=False, index=True)
    version = Column(Integer, default=1, nullable=False)
    created_by_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    created_at = Column(DateTime, default=utcnow, nullable=False)
    updated_at = Column(DateTime, default=utcnow, onupdate=utcnow, nullable=False)
    published_at = Column(DateTime, nullable=True)
    # Digital signature / approval oleh PM dan klien
    pm_approved_by_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    pm_approved_at = Column(DateTime, nullable=True)
    client_approved_by_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    client_approved_at = Column(DateTime, nullable=True)
    signature_hash = Column(String(64), default="", nullable=False)

    engagement = relationship("Engagement")
    created_by = relationship("User", foreign_keys=[created_by_id])
    pm_approved_by = relationship("User", foreign_keys=[pm_approved_by_id])
    client_approved_by = relationship("User", foreign_keys=[client_approved_by_id])


class MoMTemplate(Base):
    """Templat MoM berversi dengan placeholder (mirip ReportTemplate / NoteTemplate)."""
    __tablename__ = "mom_templates"
    __table_args__ = (UniqueConstraint("name", "version"),)
    id = Column(Integer, primary_key=True)
    engagement_id = Column(Integer, ForeignKey("engagements.id", ondelete="CASCADE"), nullable=True, index=True)  # NULL = global template
    name = Column(String(200), nullable=False)
    content = Column(Text, default="", nullable=False)  # template dengan placeholder {{engagement}}, {{attendees}}, {{decisions}}
    placeholders = Column(Text, default="", nullable=False)  # JSON list of placeholder names
    version = Column(Integer, nullable=False)
    status = Column(String(16), default="draft", nullable=False, index=True)
    created_by_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    created_at = Column(DateTime, default=utcnow, nullable=False)
    updated_at = Column(DateTime, default=utcnow, onupdate=utcnow, nullable=False)

    engagement = relationship("Engagement")
    created_by = relationship("User", foreign_keys=[created_by_id])


class MeetingSchedule(Base):
    """Jadwal rapat berkala otomatis: weekly sync, daily standup, pre-report review, retest review."""
    __tablename__ = "meeting_schedules"
    id = Column(Integer, primary_key=True)
    engagement_id = Column(Integer, ForeignKey("engagements.id", ondelete="CASCADE"), nullable=False, index=True)
    title = Column(String(200), nullable=False)
    meeting_type = Column(String(32), nullable=False, index=True)  # weekly_sync, daily_standup, pre_report_review, retest_review
    schedule_cron = Column(String(100), default="", nullable=False)  # cron expression
    next_meeting_date = Column(Date, nullable=True)
    is_active = Column(Boolean, default=True, nullable=False, index=True)
    created_by_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    created_at = Column(DateTime, default=utcnow, nullable=False)
    updated_at = Column(DateTime, default=utcnow, onupdate=utcnow, nullable=False)

    engagement = relationship("Engagement")
    created_by = relationship("User", foreign_keys=[created_by_id])


class ActionItem(Base):
    """Turunan dari keputusan rapat -> otomatis dibuat Ticket."""
    __tablename__ = "action_items"
    id = Column(Integer, primary_key=True)
    mom_id = Column(Integer, ForeignKey("moms.id", ondelete="CASCADE"), nullable=True, index=True)
    ticket_id = Column(Integer, ForeignKey("tickets.id", ondelete="SET NULL"), nullable=True, index=True)
    engagement_id = Column(Integer, ForeignKey("engagements.id", ondelete="CASCADE"), nullable=False, index=True)
    title = Column(String(200), nullable=False)
    description = Column(Text, default="", nullable=False)
    assignee_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    due = Column(Date, nullable=True)
    priority = Column(String(16), default="medium", nullable=False)
    status = Column(String(16), default="open", nullable=False, index=True)
    created_by_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    created_at = Column(DateTime, default=utcnow, nullable=False)
    updated_at = Column(DateTime, default=utcnow, onupdate=utcnow, nullable=False)

    mom = relationship("MoM")
    ticket = relationship("Ticket")
    engagement = relationship("Engagement")
    assignee = relationship("User", foreign_keys=[assignee_id])
    created_by = relationship("User", foreign_keys=[created_by_id])


class DecisionLog(Base):
    """Decision Log / ADR: keputusan bersifat immutable + alasan + dampak, bisa di-supersede."""
    __tablename__ = "decision_logs"
    id = Column(Integer, primary_key=True)
    engagement_id = Column(Integer, ForeignKey("engagements.id", ondelete="CASCADE"), nullable=False, index=True)
    title = Column(String(200), nullable=False)
    decision = Column(Text, nullable=False)
    rationale = Column(Text, default="", nullable=False)
    impact = Column(Text, default="", nullable=False)
    status = Column(String(16), default="proposed", nullable=False, index=True)
    supersedes_id = Column(Integer, ForeignKey("decision_logs.id", ondelete="SET NULL"), nullable=True, index=True)
    created_by_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    created_at = Column(DateTime, default=utcnow, nullable=False)

    engagement = relationship("Engagement")
    created_by = relationship("User", foreign_keys=[created_by_id])
    supersedes = relationship("DecisionLog", remote_side=[id])


class ReviewRound(Base):
    """Putaran review terstruktur: approve / request_changes / block / comment-only."""
    __tablename__ = "review_rounds"
    id = Column(Integer, primary_key=True)
    entity_type = Column(String(24), nullable=False, index=True)
    entity_id = Column(Integer, nullable=False, index=True)
    round_no = Column(Integer, nullable=False)
    decision = Column(String(16), nullable=False)
    reason_category = Column(String(24), default="", nullable=False)
    feedback = Column(Text, default="", nullable=False)
    suggested_diff = Column(Text, default="", nullable=False)
    signed_hash = Column(String(64), default="", nullable=False)
    signed_at = Column(DateTime, nullable=True)
    reviewer_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    created_at = Column(DateTime, default=utcnow, nullable=False)

    reviewer = relationship("User", foreign_keys=[reviewer_id])


class ReportSection(Base):
    """Bagian laporan untuk live collaboration editing + approve per section."""
    __tablename__ = "report_sections"
    id = Column(Integer, primary_key=True)
    report_id = Column(Integer, ForeignKey("engagements.id", ondelete="CASCADE"), nullable=False, index=True)
    section = Column(String(64), nullable=False)
    body = Column(Text, default="", nullable=False)
    version = Column(Integer, default=1, nullable=False)
    status = Column(String(16), default="draft", nullable=False, index=True)
    watermark = Column(String(64), default="", nullable=False)
    approved = Column(Boolean, default=False, nullable=False)
    published_at = Column(DateTime, nullable=True)
    created_by_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    updated_by_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    created_at = Column(DateTime, default=utcnow, nullable=False)
    updated_at = Column(DateTime, default=utcnow, onupdate=utcnow, nullable=False)

    report = relationship("Engagement")
    created_by = relationship("User", foreign_keys=[created_by_id])
    updated_by = relationship("User", foreign_keys=[updated_by_id])


class Channel(Base):
    """ChatGroup channel per engagement."""
    __tablename__ = "channels"
    id = Column(Integer, primary_key=True)
    engagement_id = Column(Integer, ForeignKey("engagements.id", ondelete="CASCADE"), nullable=False, index=True)
    name = Column(String(100), nullable=False)
    type = Column(String(16), default="general", nullable=False)
    created_by_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    created_at = Column(DateTime, default=utcnow, nullable=False)

    engagement = relationship("Engagement")
    created_by = relationship("User", foreign_keys=[created_by_id])


class ChatMessage(Base):
    """Pesan chat dengan link ke entity dan read receipt."""
    __tablename__ = "chat_messages"
    __table_args__ = (Index("ix_chat_channel_created", "channel_id", "created_at"),)
    id = Column(Integer, primary_key=True)
    channel_id = Column(Integer, ForeignKey("channels.id", ondelete="CASCADE"), nullable=False, index=True)
    author_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    body = Column(Text, nullable=False)
    entity_type = Column(String(24), default="", nullable=False)
    entity_id = Column(Integer, nullable=True)
    read_receipt = Column(Text, default="", nullable=False)  # JSON map user_id -> read_at
    edited_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=utcnow, nullable=False, index=True)

    channel = relationship("Channel")
    author = relationship("User", foreign_keys=[author_id])


class ChangeRequest(Base):
    """Permintaan perubahan scope / RoE dengan approval ganda dan riwayat diff."""
    __tablename__ = "change_requests"
    __table_args__ = (Index("ix_change_requests_engagement_status", "engagement_id", "status"),)
    id = Column(Integer, primary_key=True)
    engagement_id = Column(Integer, ForeignKey("engagements.id", ondelete="CASCADE"), nullable=False, index=True)
    title = Column(String(200), nullable=False)
    description = Column(Text, default="", nullable=False)
    scope_before = Column(Text, default="", nullable=False)
    scope_after = Column(Text, default="", nullable=False)
    roe_before = Column(Text, default="", nullable=False)
    roe_after = Column(Text, default="", nullable=False)
    reason = Column(Text, default="", nullable=False)
    status = Column(String(16), default="proposed", nullable=False, index=True)
    requested_by_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    approved_by_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    approved_at = Column(DateTime, nullable=True)
    rejection_reason = Column(Text, default="", nullable=False)
    created_at = Column(DateTime, default=utcnow, nullable=False)
    updated_at = Column(DateTime, default=utcnow, onupdate=utcnow, nullable=False)

    engagement = relationship("Engagement")
    requested_by = relationship("User", foreign_keys=[requested_by_id])
    approved_by = relationship("User", foreign_keys=[approved_by_id])


class Asset(Base):
    """Asset Inventory & Attack Surface Register: domain/IP/app/API/credential."""
    __tablename__ = "assets"
    __table_args__ = (Index("ix_assets_engagement_in_scope", "engagement_id", "in_scope"),)
    id = Column(Integer, primary_key=True)
    engagement_id = Column(Integer, ForeignKey("engagements.id", ondelete="CASCADE"), nullable=False, index=True)
    name = Column(String(200), nullable=False)
    asset_type = Column(String(32), nullable=False)  # domain, ip, application, api, credential
    value = Column(String(500), nullable=False)
    in_scope = Column(Boolean, default=True, nullable=False)
    owner_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    environment = Column(String(32), default="", nullable=False)  # production, staging, development
    criticality = Column(String(16), default="medium", nullable=False)  # low, medium, high, critical
    last_tested = Column(Date, nullable=True)
    linked_finding_id = Column(Integer, ForeignKey("findings.id", ondelete="SET NULL"), nullable=True)
    created_at = Column(DateTime, default=utcnow, nullable=False)
    updated_at = Column(DateTime, default=utcnow, onupdate=utcnow, nullable=False)

    engagement = relationship("Engagement")
    owner = relationship("User", foreign_keys=[owner_id])
    finding = relationship("Finding", foreign_keys=[linked_finding_id])


class ScopeAsset(Base):
    """Registri aset scope per engagement (domain, URL, IP, CIDR)."""
    __tablename__ = "scope_assets"
    __table_args__ = (
        UniqueConstraint("engagement_id", "asset_type", "value", name="uq_scope_asset_value"),
        Index("ix_scope_assets_engagement_in_scope", "engagement_id", "in_scope"),
    )
    id = Column(Integer, primary_key=True)
    engagement_id = Column(Integer, ForeignKey("engagements.id", ondelete="CASCADE"), nullable=False, index=True)
    asset_type = Column(String(16), nullable=False)  # domain, url, ip, cidr
    value = Column(String(512), nullable=False)
    in_scope = Column(Boolean, default=True, nullable=False)
    notes = Column(Text, default="", nullable=False)
    created_by_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    created_at = Column(DateTime, default=utcnow, nullable=False)
    updated_at = Column(DateTime, default=utcnow, onupdate=utcnow, nullable=False)

    engagement = relationship("Engagement")
    created_by = relationship("User", foreign_keys=[created_by_id])


class FindingTargetAsset(Base):
    """Target aset in-scope yang dipilih saat membuat finding."""
    __tablename__ = "finding_target_assets"
    __table_args__ = (UniqueConstraint("finding_id", name="uq_finding_target_asset"),)
    id = Column(Integer, primary_key=True)
    finding_id = Column(Integer, ForeignKey("findings.id", ondelete="CASCADE"), nullable=False, index=True)
    scope_asset_id = Column(Integer, ForeignKey("scope_assets.id", ondelete="RESTRICT"), nullable=False, index=True)
    created_by_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    created_at = Column(DateTime, default=utcnow, nullable=False)

    finding = relationship("Finding", back_populates="target_asset")
    scope_asset = relationship("ScopeAsset")
    created_by = relationship("User", foreign_keys=[created_by_id])


class RoERule(Base):
    """Rules of Engagement Machine-Readable: jadwal aktif, IP allowlist, target larangan, auto-enforcement."""
    __tablename__ = "roe_rules"
    __table_args__ = (Index("ix_roe_rules_engagement", "engagement_id"),)
    id = Column(Integer, primary_key=True)
    engagement_id = Column(Integer, ForeignKey("engagements.id", ondelete="CASCADE"), nullable=False, index=True)
    active_hours = Column(Text, default="", nullable=False)  # JSON: {"start": "09:00", "end": "17:00", "days": [...]}
    ip_allowlist = Column(Text, default="", nullable=False)  # JSON list of CIDR/IP
    prohibited_targets = Column(Text, default="", nullable=False)  # JSON list: DoS, production, etc.
    auto_enforcement = Column(Boolean, default=False, nullable=False)
    version = Column(Integer, default=1, nullable=False)
    created_by_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    created_at = Column(DateTime, default=utcnow, nullable=False)
    updated_at = Column(DateTime, default=utcnow, onupdate=utcnow, nullable=False)

    engagement = relationship("Engagement")
    created_by = relationship("User", foreign_keys=[created_by_id])


class Stakeholder(Base):
    """Stakeholder Directory & RACI per engagement."""
    __tablename__ = "stakeholders"
    __table_args__ = (Index("ix_stakeholders_engagement_role", "engagement_id", "role"),)
    id = Column(Integer, primary_key=True)
    engagement_id = Column(Integer, ForeignKey("engagements.id", ondelete="CASCADE"), nullable=False, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    name = Column(String(200), nullable=False)
    role = Column(String(32), nullable=False)  # PM, Head Offensive, Tester, Writer, Client PIC, Client Approver
    raci = Column(String(16), nullable=False)  # R, A, C, I
    email = Column(String(200), default="", nullable=False)
    phone = Column(String(50), default="", nullable=False)
    created_at = Column(DateTime, default=utcnow, nullable=False)
    updated_at = Column(DateTime, default=utcnow, onupdate=utcnow, nullable=False)

    engagement = relationship("Engagement")
    user = relationship("User", foreign_keys=[user_id])


class Program(Base):
    """Program / Portfolio di atas beberapa engagement per klien."""
    __tablename__ = "programs"
    __table_args__ = (Index("ix_programs_client", "client"),)
    id = Column(Integer, primary_key=True)
    name = Column(String(200), nullable=False)
    client = Column(String(200), nullable=False)
    okr = Column(Text, default="", nullable=False)
    budget = Column(Float, default=0, nullable=False)
    start_date = Column(Date, nullable=False)
    end_date = Column(Date, nullable=False)
    status = Column(String(16), default="planning", nullable=False, index=True)
    created_by_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    created_at = Column(DateTime, default=utcnow, nullable=False)
    updated_at = Column(DateTime, default=utcnow, onupdate=utcnow, nullable=False)

    created_by = relationship("User", foreign_keys=[created_by_id])


class Milestone(Base):
    """Milestone untuk Gantt/Timeline interaktif per engagement."""
    __tablename__ = "milestones"
    __table_args__ = (Index("ix_milestones_engagement_status", "engagement_id", "status"),)
    id = Column(Integer, primary_key=True)
    engagement_id = Column(Integer, ForeignKey("engagements.id", ondelete="CASCADE"), nullable=False, index=True)
    name = Column(String(200), nullable=False)
    phase = Column(String(32), nullable=False)  # kickoff, recon, exploitation, draft_report, roe_final, retest, handover
    start_date = Column(Date, nullable=False)
    end_date = Column(Date, nullable=False)
    status = Column(String(16), default="pending", nullable=False, index=True)
    depends_on_id = Column(Integer, ForeignKey("milestones.id", ondelete="SET NULL"), nullable=True, index=True)
    owner_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    gate_required = Column(Boolean, default=True, nullable=False)
    gate_approved = Column(Boolean, default=False, nullable=False)
    gate_approved_by_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    gate_approved_at = Column(DateTime, nullable=True)
    description = Column(Text, default="", nullable=False)
    created_at = Column(DateTime, default=utcnow, nullable=False)
    updated_at = Column(DateTime, default=utcnow, onupdate=utcnow, nullable=False)

    engagement = relationship("Engagement")
    depends_on = relationship("Milestone", remote_side=[id])
    owner = relationship("User", foreign_keys=[owner_id])
    gate_approved_by = relationship("User", foreign_keys=[gate_approved_by_id])


class BoardColumn(Base):
    """Kolom Kanban per engagement: Backlog → To Do → In Progress → Review → Done."""
    __tablename__ = "board_columns"
    __table_args__ = (Index("ix_board_columns_engagement", "engagement_id"),)
    id = Column(Integer, primary_key=True)
    engagement_id = Column(Integer, ForeignKey("engagements.id", ondelete="CASCADE"), nullable=False)
    name = Column(String(64), nullable=False)
    status = Column(String(16), nullable=False)  # backlog, todo, in_progress, review, done
    wip_limit = Column(Integer, default=0, nullable=False)  # 0 = no limit
    position = Column(Integer, default=0, nullable=False)
    swimlane_role = Column(String(32), default="", nullable=False)  # role for swimlane
    swimlane_asset = Column(String(200), default="", nullable=False)  # asset for swimlane
    created_at = Column(DateTime, default=utcnow, nullable=False)
    updated_at = Column(DateTime, default=utcnow, onupdate=utcnow, nullable=False)

    engagement = relationship("Engagement")


class EngagementPhaseGate(Base):
    """Milestone Gate: melacak apakah engagement boleh melanjut ke fase berikutnya."""
    __tablename__ = "engagement_phase_gates"
    __table_args__ = (UniqueConstraint("engagement_id", "phase"),)
    id = Column(Integer, primary_key=True)
    engagement_id = Column(Integer, ForeignKey("engagements.id", ondelete="CASCADE"), nullable=False, index=True)
    phase = Column(String(32), nullable=False)
    status = Column(String(16), default="open", nullable=False, index=True)  # open, approved, blocked
    approved_by_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    approved_at = Column(DateTime, nullable=True)
    block_reason = Column(Text, default="", nullable=False)
    created_at = Column(DateTime, default=utcnow, nullable=False)
    updated_at = Column(DateTime, default=utcnow, onupdate=utcnow, nullable=False)

    engagement = relationship("Engagement")
    approved_by = relationship("User", foreign_keys=[approved_by_id])


class TicketWorkflow(Base):
    """Konfigurasi alur kerja tiket: transisi status + guard per role + field yang wajib diisi."""
    __tablename__ = "ticket_workflows"
    __table_args__ = (UniqueConstraint("engagement_id", "from_status", "to_status", name="uq_ticket_workflow_transition"),)
    id = Column(Integer, primary_key=True)
    engagement_id = Column(Integer, ForeignKey("engagements.id", ondelete="CASCADE"), nullable=False, index=True)
    from_status = Column(String(16), nullable=False)
    to_status = Column(String(16), nullable=False)
    allowed_roles = Column(String(100), default="", nullable=False)  # JSON list of roles
    required_fields = Column(String(200), default="", nullable=False)  # JSON list of field names
    condition_reason_required = Column(Boolean, default=False, nullable=False)  # wajib alasan saat blocked
    status = Column(String(16), default="active", nullable=False, index=True)  # active, archived
    created_by_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    created_at = Column(DateTime, default=utcnow, nullable=False)
    updated_at = Column(DateTime, default=utcnow, onupdate=utcnow, nullable=False)

    engagement = relationship("Engagement")
    created_by = relationship("User", foreign_keys=[created_by_id])


class SLAPolicy(Base):
    """Kebijakan SLA per prioritas & jenis tiket per klien/engagement."""
    __tablename__ = "sla_policies"
    __table_args__ = (UniqueConstraint("engagement_id", "ticket_type", "priority", name="uq_sla_policy"),)
    id = Column(Integer, primary_key=True)
    engagement_id = Column(Integer, ForeignKey("engagements.id", ondelete="CASCADE"), nullable=False, index=True)
    ticket_type = Column(String(24), nullable=False)  # task, blocker, change_request, etc.
    priority = Column(String(16), nullable=False)  # low, medium, high, urgent
    response_hours = Column(Integer, default=24, nullable=False)  # jam untuk first response
    resolve_hours = Column(Integer, default=72, nullable=False)  # jam untuk penyelesaian
    breach_action = Column(String(16), default="notify", nullable=False)  # none, escalate, reassign, notify
    escalate_to_role = Column(String(16), default="lead", nullable=False)  # role untuk escalasi
    is_active = Column(Boolean, default=True, nullable=False)
    created_at = Column(DateTime, default=utcnow, nullable=False)
    updated_at = Column(DateTime, default=utcnow, onupdate=utcnow, nullable=False)

    engagement = relationship("Engagement")


class TicketSLA(Base):
    """Pelacakan SLA per tiket: waktu mulai, breach, escalasi."""
    __tablename__ = "ticket_slas"
    __table_args__ = (UniqueConstraint("ticket_id", name="uq_ticket_sla"),)
    id = Column(Integer, primary_key=True)
    ticket_id = Column(Integer, ForeignKey("tickets.id", ondelete="CASCADE"), nullable=False, index=True)
    response_due_at = Column(DateTime, nullable=True)
    resolve_due_at = Column(DateTime, nullable=True)
    first_responded_at = Column(DateTime, nullable=True)
    resolved_at = Column(DateTime, nullable=True)
    response_breached = Column(Boolean, default=False, nullable=False)
    resolve_breached = Column(Boolean, default=False, nullable=False)
    escalated_at = Column(DateTime, nullable=True)
    escalation_count = Column(Integer, default=0, nullable=False)
    created_at = Column(DateTime, default=utcnow, nullable=False)
    updated_at = Column(DateTime, default=utcnow, onupdate=utcnow, nullable=False)

    ticket = relationship("Ticket")


class TicketTemplate(Base):
    """Templat tiket yang dapat digunakan kembali per engagement."""
    __tablename__ = "ticket_templates"
    id = Column(Integer, primary_key=True)
    engagement_id = Column(Integer, ForeignKey("engagements.id", ondelete="CASCADE"), nullable=False, index=True)
    name = Column(String(200), nullable=False)
    description = Column(Text, default="", nullable=False)
    type = Column(String(24), nullable=False)
    priority = Column(String(16), nullable=False)
    labels = Column(String(500), default="", nullable=False)
    is_recurring = Column(Boolean, default=False, nullable=False)
    recurring_cron = Column(String(100), default="", nullable=False)  # cron expression untuk recurring
    last_generated_at = Column(DateTime, nullable=True)
    status = Column(String(16), default="active", nullable=False, index=True)  # active, archived
    created_by_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    created_at = Column(DateTime, default=utcnow, nullable=False)
    updated_at = Column(DateTime, default=utcnow, onupdate=utcnow, nullable=False)

    engagement = relationship("Engagement")
    created_by = relationship("User", foreign_keys=[created_by_id])


class Worklog(Base):
    """Pelacakan waktu per tikat/finding: start-stop, durasi, kategori aktivitas."""
    __tablename__ = "worklogs"
    __table_args__ = (Index("ix_worklogs_entity", "entity_type", "entity_id"),)
    id = Column(Integer, primary_key=True)
    engagement_id = Column(Integer, ForeignKey("engagements.id", ondelete="CASCADE"), nullable=False, index=True)
    entity_type = Column(String(24), nullable=False)  # ticket, finding
    entity_id = Column(Integer, nullable=False, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    activity = Column(String(32), nullable=False)  # investigation, testing, reporting, review, meeting, other
    description = Column(Text, default="", nullable=False)
    started_at = Column(DateTime, nullable=False)
    stopped_at = Column(DateTime, nullable=True)
    duration_minutes = Column(Integer, default=0, nullable=False)  # durasi dalam menit
    is_billable = Column(Boolean, default=True, nullable=False)
    created_at = Column(DateTime, default=utcnow, nullable=False)
    updated_at = Column(DateTime, default=utcnow, onupdate=utcnow, nullable=False)

    engagement = relationship("Engagement")
    user = relationship("User")


class ReviewQueue(Base):
    """Antrean review Four-Eyes Dashboard: antrean temuan yang perlu ditinjau."""
    __tablename__ = "review_queues"
    __table_args__ = (Index("ix_review_queues_entity", "entity_type", "entity_id"),)
    id = Column(Integer, primary_key=True)
    engagement_id = Column(Integer, ForeignKey("engagements.id", ondelete="CASCADE"), nullable=False, index=True)
    entity_type = Column(String(24), nullable=False)  # finding, ticket, report_section
    entity_id = Column(Integer, nullable=False, index=True)
    reviewer_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    status = Column(String(16), default="pending", nullable=False, index=True)  # pending, in_review, approved, changes_requested, blocked
    priority = Column(String(16), default="medium", nullable=False)  # low, medium, high, urgent
    age_days = Column(Integer, default=0, nullable=False)
    review_round = Column(Integer, default=1, nullable=False)
    created_at = Column(DateTime, default=utcnow, nullable=False)
    updated_at = Column(DateTime, default=utcnow, onupdate=utcnow, nullable=False)

    engagement = relationship("Engagement")
    reviewer = relationship("User", foreign_keys=[reviewer_id])


class ReviewSuggestion(Base):
    """Saran perubahan teks (PR diff style) untuk review."""
    __tablename__ = "review_suggestions"
    __table_args__ = (Index("ix_review_suggestions_entity", "entity_type", "entity_id"),)
    id = Column(Integer, primary_key=True)
    engagement_id = Column(Integer, ForeignKey("engagements.id", ondelete="CASCADE"), nullable=False, index=True)
    entity_type = Column(String(24), nullable=False)  # finding, report_section, note
    entity_id = Column(Integer, nullable=False, index=True)
    field_name = Column(String(64), nullable=False)  # description, impact, recommendation, body
    original_text = Column(Text, default="", nullable=False)
    suggested_text = Column(Text, default="", nullable=False)
    diff_hunks = Column(Text, default="", nullable=False)  # JSON array of diff hunks
    status = Column(String(16), default="pending", nullable=False, index=True)  # pending, accepted, rejected, resolved
    suggested_by_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    reviewed_by_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    reviewed_at = Column(DateTime, nullable=True)
    review_note = Column(Text, default="", nullable=False)
    created_at = Column(DateTime, default=utcnow, nullable=False)
    updated_at = Column(DateTime, default=utcnow, onupdate=utcnow, nullable=False)

    engagement = relationship("Engagement")
    suggested_by = relationship("User", foreign_keys=[suggested_by_id])
    reviewed_by = relationship("User", foreign_keys=[reviewed_by_id])


class ReviewChecklist(Base):
    """Checklist review dasar: kelengkapan evidence, akurasi CVSS, dll."""
    __tablename__ = "review_checklists"
    __table_args__ = (Index("ix_review_checklists_entity", "entity_type", "entity_id"),)
    id = Column(Integer, primary_key=True)
    engagement_id = Column(Integer, ForeignKey("engagements.id", ondelete="CASCADE"), nullable=False, index=True)
    entity_type = Column(String(24), nullable=False)  # finding, report_section, ticket
    entity_id = Column(Integer, nullable=False, index=True)
    checklist_type = Column(String(64), nullable=False)  # basic, compliance, cvss, evidence
    item_name = Column(String(200), nullable=False)
    is_required = Column(Boolean, default=True, nullable=False)
    is_passed = Column(Boolean, default=False, nullable=False)
    notes = Column(Text, default="", nullable=False)
    checked_by_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    checked_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=utcnow, nullable=False)
    updated_at = Column(DateTime, default=utcnow, onupdate=utcnow, nullable=False)

    engagement = relationship("Engagement")
    checked_by = relationship("User", foreign_keys=[checked_by_id])


class DirectMessage(Base):
    """Pesan langsung antar anggota tim."""
    __tablename__ = "direct_messages"
    __table_args__ = (Index("ix_direct_messages_conversation", "conversation_id", "created_at"),)
    id = Column(Integer, primary_key=True)
    conversation_id = Column(String(100), nullable=False, index=True)  # sorted user IDs joined by _
    sender_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    recipient_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    body = Column(Text, nullable=False)
    read_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=utcnow, nullable=False, index=True)

    sender = relationship("User", foreign_keys=[sender_id])
    recipient = relationship("User", foreign_keys=[recipient_id])


class AutoBotNotification(Base):
    """Notifikasi otomatis dari bot (temuan kritis, SLA breach, approval diminta, dll)."""
    __tablename__ = "auto_bot_notifications"
    __table_args__ = (Index("ix_auto_bot_notifications_channel", "channel", "created_at"),)
    id = Column(Integer, primary_key=True)
    engagement_id = Column(Integer, ForeignKey("engagements.id", ondelete="CASCADE"), nullable=False, index=True)
    channel = Column(String(64), nullable=False)  # #eng-<id>-general, #eng-<id>-critical, dll
    event_type = Column(String(32), nullable=False)  # finding_critical, sla_breach, approval_requested, retest_failed, migration_gate
    title = Column(String(200), nullable=False)
    body = Column(Text, default="", nullable=False)
    entity_type = Column(String(24), default="", nullable=False)
    entity_id = Column(Integer, nullable=True)
    delivered = Column(Boolean, default=False, nullable=False)
    delivered_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=utcnow, nullable=False, index=True)

    engagement = relationship("Engagement")


class NotificationPreference(Base):
    """Preferensi notifikasi per pengguna dan Do-Not-Disturb."""
    __tablename__ = "notification_preferences"
    __table_args__ = (Index("ix_notification_preferences_user", "user_id"),)
    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    kind = Column(String(24), nullable=False)
    channel = Column(String(24), default="in_app", nullable=False)
    enabled = Column(Boolean, default=True, nullable=False)
    dnd_start = Column(String(5), default="", nullable=False)
    dnd_end = Column(String(5), default="", nullable=False)
    created_at = Column(DateTime, default=utcnow, nullable=False)
    updated_at = Column(DateTime, default=utcnow, onupdate=utcnow, nullable=False)

    user = relationship("User", foreign_keys=[user_id])


class NotificationDigest(Base):
    """Rekap notifikasi harian/mingguan per pengguna."""
    __tablename__ = "notification_digests"
    __table_args__ = (Index("ix_notification_digests_user_date", "user_id", "digest_date"),)
    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    digest_type = Column(String(16), nullable=False)
    digest_date = Column(Date, nullable=False)
    notification_count = Column(Integer, default=0, nullable=False)
    sent_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=utcnow, nullable=False)

    user = relationship("User", foreign_keys=[user_id])


class NotificationEscalation(Base):
    """Lacak eskalasi notifikasi yang belum ditanggapi."""
    __tablename__ = "notification_escalations"
    __table_args__ = (Index("ix_notification_escalations_notification", "notification_id"),)
    id = Column(Integer, primary_key=True)
    notification_id = Column(Integer, ForeignKey("notifications.id", ondelete="CASCADE"), nullable=False, index=True)
    escalation_level = Column(Integer, default=0, nullable=False)
    escalated_at = Column(DateTime, nullable=True)
    resolved_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=utcnow, nullable=False)

    notification = relationship("Notification")


class NotificationDelivery(Base):
    """Jejak pengiriman notifikasi multi-channel (in_app, email, webhook, slack, telegram)."""
    __tablename__ = "notification_deliveries"
    __table_args__ = (Index("ix_notification_deliveries_notification", "notification_id"),)
    id = Column(Integer, primary_key=True)
    notification_id = Column(Integer, ForeignKey("notifications.id", ondelete="CASCADE"), nullable=False, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    channel = Column(String(24), nullable=False)
    target = Column(String(255), default="", nullable=False)
    status = Column(String(16), default="sent", nullable=False)
    reason = Column(String(64), default="", nullable=False)
    provider = Column(String(64), default="", nullable=False)
    attempts = Column(Integer, default=1, nullable=False)
    last_error = Column(Text, default="", nullable=False)
    sent_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=utcnow, nullable=False)
    updated_at = Column(DateTime, default=utcnow, onupdate=utcnow, nullable=False)

    notification = relationship("Notification")
    user = relationship("User", foreign_keys=[user_id])


class SeverityOverride(Base):
    """Catatan override severity temuan oleh klien/lead."""
    __tablename__ = "severity_overrides"
    __table_args__ = (Index("ix_severity_overrides_finding", "finding_id"),)
    id = Column(Integer, primary_key=True)
    finding_id = Column(Integer, ForeignKey("findings.id", ondelete="CASCADE"), nullable=False, index=True)
    original_severity = Column(String(12), nullable=False)
    overridden_severity = Column(String(12), nullable=False)
    reason = Column(Text, default="", nullable=False)
    override_by_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    override_at = Column(DateTime, nullable=True)
    expiry_at = Column(DateTime, nullable=True)
    status = Column(String(16), default="pending", nullable=False)
    approved_by_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    approved_at = Column(DateTime, nullable=True)
    review_note = Column(Text, default="", nullable=False)
    created_at = Column(DateTime, default=utcnow, nullable=False)

    finding = relationship("Finding")
    override_by = relationship("User", foreign_keys=[override_by_id])
    approved_by = relationship("User", foreign_keys=[approved_by_id])


class FindingDuplicate(Base):
    """Catatan duplikasi/merge/split temuan."""
    __tablename__ = "finding_duplicates"
    __table_args__ = (Index("ix_finding_duplicates_finding", "finding_id"),)
    id = Column(Integer, primary_key=True)
    finding_id = Column(Integer, ForeignKey("findings.id", ondelete="CASCADE"), nullable=False, index=True)
    duplicate_of_id = Column(Integer, ForeignKey("findings.id", ondelete="SET NULL"), nullable=True, index=True)
    action = Column(String(16), nullable=False)
    reason = Column(Text, default="", nullable=False)
    merged_by_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    merged_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=utcnow, nullable=False)

    finding = relationship("Finding", foreign_keys=[finding_id])
    duplicate_of = relationship("Finding", foreign_keys=[duplicate_of_id])
    merged_by = relationship("User", foreign_keys=[merged_by_id])


class FindingRelation(Base):
    """Graf hubungan temuan: root cause → symptoms, chain exploitation."""
    __tablename__ = "finding_relations"
    __table_args__ = (Index("ix_finding_relations_source", "source_finding_id"), Index("ix_finding_relations_target", "target_finding_id"))
    id = Column(Integer, primary_key=True)
    engagement_id = Column(Integer, ForeignKey("engagements.id", ondelete="CASCADE"), nullable=False, index=True)
    source_finding_id = Column(Integer, ForeignKey("findings.id", ondelete="CASCADE"), nullable=False, index=True)
    target_finding_id = Column(Integer, ForeignKey("findings.id", ondelete="CASCADE"), nullable=False, index=True)
    relation_type = Column(String(32), nullable=False)
    description = Column(Text, default="", nullable=False)
    created_at = Column(DateTime, default=utcnow, nullable=False)

    engagement = relationship("Engagement")
    source_finding = relationship("Finding", foreign_keys=[source_finding_id])
    target_finding = relationship("Finding", foreign_keys=[target_finding_id])


class EvidenceVault(Base):
    """Enrichment evidence vault: checksum, thumbnail, preview, virus scan, version, retention."""
    __tablename__ = "evidence_vaults"
    __table_args__ = (Index("ix_evidence_vaults_evidence", "evidence_id"),)
    id = Column(Integer, primary_key=True)
    evidence_id = Column(Integer, ForeignKey("evidence.id", ondelete="CASCADE"), nullable=False, index=True)
    checksum_sha256 = Column(String(64), default="", nullable=False)
    thumbnail_path = Column(String(500), default="", nullable=False)
    preview_path = Column(String(500), default="", nullable=False)
    virus_scan_result = Column(String(32), default="", nullable=False)
    virus_scan_at = Column(DateTime, nullable=True)
    version = Column(Integer, default=1, nullable=False)
    retention_days = Column(Integer, default=90, nullable=False)
    download_count = Column(Integer, default=0, nullable=False)
    last_downloaded_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=utcnow, nullable=False)
    updated_at = Column(DateTime, default=utcnow, onupdate=utcnow, nullable=False)

    evidence = relationship("Evidence")
    logs = relationship("EvidenceVaultLog", cascade="all, delete-orphan",
                        order_by="EvidenceVaultLog.id", back_populates="vault")


class EvidenceVaultLog(Base):
    """Jejak audit aktivitas evidence vault."""
    __tablename__ = "evidence_vault_logs"
    id = Column(Integer, primary_key=True)
    vault_id = Column(Integer, ForeignKey("evidence_vaults.id", ondelete="CASCADE"), nullable=False, index=True)
    evidence_id = Column(Integer, nullable=False, index=True)
    action = Column(String(32), nullable=False)
    actor_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    detail = Column(String(500), default="", nullable=False)
    created_at = Column(DateTime, default=utcnow, nullable=False)

    vault = relationship("EvidenceVault", back_populates="logs")
    actor = relationship("User", foreign_keys=[actor_id])


class RemediationTicket(Base):
    """Remediation Ticket - linked to a Finding."""
    __tablename__ = "remediation_tickets"
    id = Column(Integer, primary_key=True)
    engagement_id = Column(Integer, sa.ForeignKey("engagements.id", ondelete="CASCADE"), nullable=False, index=True)
    finding_id = Column(Integer, sa.ForeignKey("findings.id", ondelete="CASCADE"), nullable=False, index=True)
    ticket_id = Column(Integer, sa.ForeignKey("tickets.id", ondelete="SET NULL"), nullable=True, index=True)
    title = Column(String(200), nullable=False)
    description = Column(Text, default="", nullable=False)
    status = Column(String(16), nullable=False, index=True)  # open, in_progress, fixed, verified, rejected
    assignee_id = Column(Integer, sa.ForeignKey("users.id"), nullable=True)
    due_date = sa.Column(Date, nullable=True)
    created_at = Column(DateTime, default=utcnow, nullable=False)
    updated_at = Column(DateTime, default=utcnow, onupdate=utcnow, nullable=False)

    engagement = relationship("Engagement")
    finding = relationship("Finding")
    ticket = relationship("Ticket")
    assignee = relationship("User", foreign_keys=[assignee_id])


class RemediationRound(Base):
    """Remediation Round - schedule and track retest rounds per remediation ticket."""
    __tablename__ = "remediation_rounds"
    id = Column(Integer, primary_key=True)
    remediation_ticket_id = sa.Column("remediation_ticket_id", sa.Integer, sa.ForeignKey("remediation_tickets.id", ondelete="CASCADE"), nullable=False)
    round_no = sa.Column(sa.Integer, nullable=False)
    status = sa.Column(sa.String(16), nullable=False)  # scheduled, in_progress, completed, failed
    tester_id = sa.Column(sa.Integer, sa.ForeignKey("users.id"), nullable=True)
    scheduled_at = sa.Column(DateTime, nullable=True)
    tested_at = sa.Column(DateTime, nullable=True)
    notes = sa.Column(Text, default="", nullable=False)
    created_at = sa.Column(DateTime, default=utcnow, nullable=False)
    updated_at = sa.Column(DateTime, default=utcnow, onupdate=utcnow, nullable=False)

    remediation_ticket = relationship("RemediationTicket")
    tester = relationship("User", foreign_keys=[tester_id])


class FixVerificationMatrix(Base):
    """Fix Verification Matrix - track fix verification per finding per round."""
    __tablename__ = "fix_verification_matrix"
    id = Column(Integer, primary_key=True)
    engagement_id = Column(Integer, sa.ForeignKey("engagements.id", ondelete="CASCADE"), nullable=False, index=True)
    finding_id = Column(Integer, sa.ForeignKey("findings.id", ondelete="CASCADE"), nullable=False, index=True)
    round_no = Column(Integer, nullable=False)
    status = Column(String(16), nullable=False, index=True)  # open, fixed, verified, regression
    verdict = Column(String(16), nullable=True)  # passed, failed, partial, regression
    reason = Column(Text, default="", nullable=False)
    evidence_id = Column(Integer, sa.ForeignKey("evidence.id", ondelete="SET NULL"), nullable=True)
    verified_by_id = Column(Integer, sa.ForeignKey("users.id"), nullable=True)
    verified_at = Column(DateTime, nullable=True)
    notes = Column(Text, default="", nullable=False)
    created_at = Column(DateTime, default=utcnow, nullable=False)
    updated_at = Column(DateTime, default=utcnow, onupdate=utcnow, nullable=False)

    engagement = relationship("Engagement")
    finding = relationship("Finding")
    verified_by = relationship("User", foreign_keys=[verified_by_id])
    evidence = relationship("Evidence")


class RegressionCheck(Base):
    """Regression Check - verify previously fixed findings don't regress."""
    __tablename__ = "regression_checks"
    id = Column(Integer, primary_key=True)
    finding_id = sa.Column(sa.Integer, sa.ForeignKey("findings.id", ondelete="CASCADE"), nullable=False, index=True)
    retest_round_id = sa.Column(sa.Integer, sa.ForeignKey("retests.id", ondelete="CASCADE"), nullable=False, index=True)
    round_no = sa.Column(sa.Integer, nullable=False)
    status = sa.Column(sa.String(16), nullable=False)  # passed, failed, regression_detected
    tested_at = sa.Column(sa.DateTime, nullable=False)
    tester_id = sa.Column(sa.Integer, sa.ForeignKey("users.id"), nullable=True)
    notes = sa.Column(Text, default="", nullable=False)
    created_at = sa.Column(sa.DateTime, default=utcnow, nullable=False)

    finding = relationship("Finding")
    retest_round = relationship("Retest")
    tester = relationship("User", foreign_keys=[tester_id])


class OnCallShift(Base):
    """Jadwal piket on-call per engagement."""
    __tablename__ = "oncall_shifts"
    __table_args__ = (Index("ix_oncall_shifts_engagement_start", "engagement_id", "start_at"),)
    id = Column(Integer, primary_key=True)
    engagement_id = Column(Integer, ForeignKey("engagements.id", ondelete="CASCADE"), nullable=False, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    role_label = Column(String(64), default="", nullable=False)
    start_at = Column(DateTime, nullable=False)
    end_at = Column(DateTime, nullable=True)
    note = Column(Text, default="", nullable=False)
    created_by_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    created_at = Column(DateTime, default=utcnow, nullable=False)
    updated_at = Column(DateTime, default=utcnow, onupdate=utcnow, nullable=False)

    engagement = relationship("Engagement")
    user = relationship("User", foreign_keys=[user_id])
    created_by = relationship("User", foreign_keys=[created_by_id])


class AssignmentHistory(Base):
    """Riwayat perubahan penugasan (buat, ubah, alih, hapus)."""
    __tablename__ = "assignment_histories"
    __table_args__ = (Index("ix_assignment_histories_engagement", "engagement_id", "created_at"),)
    id = Column(Integer, primary_key=True)
    engagement_id = Column(Integer, ForeignKey("engagements.id", ondelete="CASCADE"), nullable=False, index=True)
    assignment_id = Column(Integer, nullable=False, index=True)
    assignable_type = Column(String(24), nullable=False)
    assignable_id = Column(Integer, nullable=False)
    action = Column(String(32), nullable=False)
    from_assignee_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    to_assignee_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    actor_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    handover_note = Column(Text, default="", nullable=False)
    created_at = Column(DateTime, default=utcnow, nullable=False)

    engagement = relationship("Engagement")
    from_assignee = relationship("User", foreign_keys=[from_assignee_id])
    to_assignee = relationship("User", foreign_keys=[to_assignee_id])
    actor = relationship("User", foreign_keys=[actor_id])
