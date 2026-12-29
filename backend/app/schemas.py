from datetime import date, datetime
import json
from typing import Literal

from pydantic import AliasChoices, BaseModel, ConfigDict, Field, field_validator, model_validator

Role = Literal["admin", "lead", "tester", "reviewer", "writer"]
USERNAME = r"^[A-Za-z0-9_.-]{3,64}$"


class LoginIn(BaseModel):
    username: str = Field(max_length=64)
    password: str = Field(max_length=256)
    otp: str | None = Field(default=None, max_length=8)


class PasswordChange(BaseModel):
    current_password: str = Field(max_length=256)
    new_password: str = Field(min_length=10, max_length=128)


class OtpIn(BaseModel):
    code: str = Field(max_length=8)


class PasswordIn(BaseModel):
    password: str = Field(max_length=256)


class UserCreate(BaseModel):
    username: str = Field(pattern=USERNAME)
    full_name: str = Field(min_length=1, max_length=120)
    password: str = Field(min_length=10, max_length=128)
    role: Role


class UserUpdate(BaseModel):
    full_name: str | None = Field(default=None, min_length=1, max_length=120)
    role: Role | None = None
    is_active: bool | None = None
    password: str | None = Field(default=None, min_length=10, max_length=128)


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    username: str
    full_name: str
    role: str
    is_active: bool
    totp_enabled: bool


class UserCreateOut(UserOut):
    totp_secret: str | None = None  # diisi sekali saat MFA auto-aktif untuk lead/reviewer


class EngagementBase(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    client: str = Field(min_length=1, max_length=200)
    scope: str = Field(default="", max_length=20000)
    start_date: date
    end_date: date
    roe_text: str = Field(default="", max_length=20000)

    @model_validator(mode="after")
    def _dates(self):
        if self.end_date < self.start_date:
            raise ValueError("Tanggal selesai tidak boleh sebelum tanggal mulai")
        return self


class EngagementIn(EngagementBase):
    pass


class EngagementUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=200)
    client: str | None = Field(default=None, min_length=1, max_length=200)
    scope: str | None = Field(default=None, max_length=20000)
    start_date: date | None = None
    end_date: date | None = None
    roe_text: str | None = Field(default=None, max_length=20000)
    brand_name: str | None = Field(default=None, max_length=120)
    brand_color: str | None = Field(default=None, max_length=16)
    brand_logo: str | None = Field(default=None, max_length=500)


class MembersIn(BaseModel):
    user_ids: list[int] = Field(max_length=100)
    force: bool = False
    override_reason: str = Field(default="", max_length=1000)


class EngagementStatusIn(BaseModel):
    status: Literal["draft", "active", "completed"]


class FindingBase(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    description: str = Field(default="", max_length=20000)
    impact: str = Field(default="", max_length=10000)
    recommendation: str = Field(default="", max_length=10000)
    cvss_vector: str = Field(max_length=512)
    due_date: date | None = None
    poc_steps: str = Field(default="", max_length=100000)
    poc_request: str = Field(default="", max_length=100000)
    poc_response: str = Field(default="", max_length=100000)
    poc_screenshot: str = Field(default="", max_length=500)
    poc_video: str = Field(default="", max_length=500)
    cvss_custom_score: float | None = Field(default=None, ge=0, le=10)
    cvss_custom_note: str = Field(default="", max_length=500)


class FindingIn(FindingBase):
    target_asset_id: int | None = Field(
        default=None, validation_alias=AliasChoices("target_asset_id", "asset_id")
    )


class FindingUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=200)
    description: str | None = Field(default=None, max_length=20000)
    impact: str | None = Field(default=None, max_length=10000)
    recommendation: str | None = Field(default=None, max_length=10000)
    cvss_vector: str | None = Field(default=None, max_length=512)
    due_date: date | None = None
    poc_steps: str | None = Field(default=None, max_length=100000)
    poc_request: str | None = Field(default=None, max_length=100000)
    poc_response: str | None = Field(default=None, max_length=100000)
    poc_screenshot: str | None = Field(default=None, max_length=500)
    poc_video: str | None = Field(default=None, max_length=500)
    cvss_custom_score: float | None = Field(default=None, ge=0, le=10)
    cvss_custom_note: str | None = Field(default=None, max_length=500)


class FindingStatusIn(BaseModel):
    status: Literal["open", "fixed", "false_positive", "accepted_risk"]  # "lulus retest" hanya dihasilkan oleh ronde retest
    notes: str = Field(default="", max_length=5000)
    reason: str = Field(default="", max_length=5000)
    risk_accepted_until: date | None = None


class TemplateIn(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    description: str = Field(default="", max_length=20000)
    impact: str = Field(default="", max_length=10000)
    recommendation: str = Field(default="", max_length=10000)
    cvss_vector: str = Field(max_length=512)
    standard: str = Field(default="", max_length=64)
    standard_ref: str = Field(default="", max_length=120)
    category: str = Field(default="", max_length=64)


class CvssIn(BaseModel):
    vector: str = Field(max_length=512)

    @field_validator("vector")
    @classmethod
    def _strip(cls, v):
        return v.strip()


class ReviewIn(BaseModel):
    action: Literal["submit", "approve", "request_changes"]
    note: str = Field(default="", max_length=5000)


class RetestChecklistItem(BaseModel):
    item: str = Field(min_length=1, max_length=500)
    done: bool = False

    @classmethod
    def coerce(cls, v: object) -> "RetestChecklistItem":
        if isinstance(v, RetestChecklistItem):
            return v
        if isinstance(v, dict):
            return cls(**v)
        if isinstance(v, str):
            return cls(item=v[:500], done=False)
        raise ValueError("Item checklist tidak valid")


class RetestIn(BaseModel):
    result: Literal["passed", "failed", "partial"]
    tested_at: date | None = None
    planned_at: date | None = None
    checklist: list[RetestChecklistItem] = Field(default_factory=list, max_length=50)
    notes: str = Field(default="", max_length=5000)
    round_no: int = Field(default=1, ge=1)
    tester_id: int | None = None


class RetestOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    finding_id: int
    round_no: int
    result: str
    tested_at: datetime | None
    planned_at: date | None = None
    checklist: list[RetestChecklistItem] = Field(default_factory=list)
    notes: str
    tester_id: int | None
    created_at: datetime

    @field_validator("checklist", mode="before")
    @classmethod
    def _parse_checklist(cls, v: object) -> list:
        if v is None or v == "":
            return []
        if isinstance(v, str):
            try:
                v = json.loads(v)
            except (TypeError, ValueError):
                return []
        if not isinstance(v, list):
            return []
        return [RetestChecklistItem.coerce(item) for item in v]



class NoteTemplateIn(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    content: str = Field(default="", max_length=200_000)
    make_default: bool = False


class NoteTemplateUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=120)
    content: str | None = Field(default=None, max_length=200_000)


class NoteCreate(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    template_id: int | None = None


class NoteUpdate(BaseModel):
    content: str = Field(max_length=200_000)
    title: str | None = Field(default=None, min_length=1, max_length=200)
    base_version: int = Field(ge=1)


class KickoffItemIn(BaseModel):
    item: str = Field(min_length=1, max_length=300)
    owner_id: int | None = None
    due_date: date | None = None
    status: str = Field(default="todo", max_length=16)
    evidence_file: str = Field(default="", max_length=255)


class KickoffItemUpdate(BaseModel):
    item: str | None = Field(default=None, min_length=1, max_length=300)
    owner_id: int | None = None
    due_date: date | None = None
    status: str | None = Field(default=None, max_length=16)
    evidence_file: str | None = Field(default=None, max_length=255)


class KickoffItemOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    engagement_id: int
    item: str
    owner_id: int | None
    due_date: date | None
    status: str
    evidence_file: str
    version: int
    created_at: datetime
    updated_at: datetime


class MoMIn(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    meeting_date: date
    attendees: str = Field(default="", max_length=10000)
    agenda: str = Field(default="", max_length=10000)
    decisions: str = Field(default="", max_length=10000)
    action_items: str = Field(default="", max_length=10000)
    attachments: str = Field(default="", max_length=10000)


class MoMUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=200)
    meeting_date: date | None = None
    attendees: str | None = Field(default=None, max_length=10000)
    agenda: str | None = Field(default=None, max_length=10000)
    decisions: str | None = Field(default=None, max_length=10000)
    action_items: str | None = Field(default=None, max_length=10000)
    attachments: str | None = Field(default=None, max_length=10000)
    status: str | None = Field(default=None, max_length=16)


class MoMOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    engagement_id: int
    title: str
    date: date
    attendees: str
    agenda: str
    decisions: str
    action_items: str
    attachments: str
    status: str
    version: int
    created_by_id: int | None
    created_at: datetime
    updated_at: datetime
    published_at: datetime | None
    pm_approved_by_id: int | None
    pm_approved_at: datetime | None
    client_approved_by_id: int | None
    client_approved_at: datetime | None
    signature_hash: str


class ActionItemIn(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    description: str = Field(default="", max_length=10000)
    assignee_id: int | None = None
    due: date | None = None
    priority: str = Field(default="medium", max_length=16)
    status: str = Field(default="open", max_length=16)


class ActionItemUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=200)
    description: str | None = Field(default=None, max_length=10000)
    assignee_id: int | None = None
    due: date | None = None
    priority: str | None = Field(default=None, max_length=16)
    status: str | None = Field(default=None, max_length=16)


class ActionItemOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    mom_id: int | None
    ticket_id: int | None
    engagement_id: int
    title: str
    description: str
    assignee_id: int | None
    due: date | None
    priority: str
    status: str
    created_by_id: int | None
    created_at: datetime
    updated_at: datetime


class DecisionLogIn(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    decision: str = Field(min_length=1, max_length=10000)
    rationale: str = Field(default="", max_length=10000)
    impact: str = Field(default="", max_length=10000)


class DecisionLogUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=200)
    decision: str | None = Field(default=None, min_length=1, max_length=10000)
    rationale: str | None = Field(default=None, max_length=10000)
    impact: str | None = Field(default=None, max_length=10000)
    status: str | None = Field(default=None, max_length=16)


class DecisionLogOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    engagement_id: int
    title: str
    decision: str
    rationale: str
    impact: str
    status: str
    supersedes_id: int | None
    created_by_id: int | None
    created_at: datetime


class ReviewRoundIn(BaseModel):
    entity_type: str = Field(min_length=1, max_length=24)
    entity_id: int
    round_no: int = Field(ge=1)
    decision: str = Field(min_length=1, max_length=24)
    reason_category: str = Field(default="", max_length=24)
    feedback: str = Field(default="", max_length=10000)
    suggested_diff: str = Field(default="", max_length=10000)


class ReviewRoundOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    entity_type: str
    entity_id: int
    round_no: int
    decision: str
    reason_category: str
    feedback: str
    suggested_diff: str
    signed_hash: str
    signed_at: datetime | None
    reviewer_id: int | None
    created_at: datetime


class ReportSectionIn(BaseModel):
    section: str = Field(min_length=1, max_length=64)
    body: str = Field(default="", max_length=100000)
    status: str = Field(default="draft", max_length=16)
    watermark: str = Field(default="", max_length=64)


class ReportSectionUpdate(BaseModel):
    body: str | None = Field(default=None, max_length=100000)
    status: str | None = Field(default=None, max_length=16)
    watermark: str | None = Field(default=None, max_length=64)
    approved: bool | None = None


class ReportSectionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    report_id: int
    section: str
    body: str
    version: int
    status: str
    watermark: str
    approved: bool
    published_at: datetime | None
    created_by_id: int | None
    updated_by_id: int | None
    created_at: datetime
    updated_at: datetime


class ReportLinkIn(BaseModel):
    report_kind: Literal["pretest", "retest"] = "pretest"
    expires_at: datetime | None = None
    expires_in_hours: int | None = Field(default=None, ge=1, le=8760)
    max_downloads: int = Field(default=1, ge=1, le=1000)
    access_code: str | None = Field(default=None, min_length=6, max_length=128)

    @model_validator(mode="after")
    def _require_expiry(self):
        if self.expires_at is None and self.expires_in_hours is None:
            raise ValueError("expires_at atau expires_in_hours wajib diisi")
        return self


class ReportLinkOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    engagement_id: int
    report_kind: str
    token: str
    expires_at: datetime
    max_downloads: int
    download_count: int
    revoked_at: datetime | None
    last_downloaded_at: datetime | None
    created_by_id: int | None
    created_at: datetime
    share_url: str | None = None


class ReportLinkCreatedOut(ReportLinkOut):
    access_code: str


class ReportLinkDownloadIn(BaseModel):
    access_code: str = Field(min_length=1, max_length=128)


class ChannelIn(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    type: str = Field(default="general", max_length=16)


class ChannelOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    engagement_id: int
    name: str
    type: str
    created_by_id: int | None
    created_at: datetime


class ChatMessageIn(BaseModel):
    body: str = Field(min_length=1, max_length=100000)
    entity_type: str | None = Field(default=None, max_length=24)
    entity_id: int | None = None


class ChatMessageOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    channel_id: int
    author_id: int | None
    body: str
    entity_type: str
    entity_id: int | None
    read_receipt: str
    edited_at: datetime | None
    created_at: datetime


class ChangeRequestIn(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    description: str = Field(default="", max_length=10000)
    scope_before: str = Field(default="", max_length=20000)
    scope_after: str = Field(default="", max_length=20000)
    roe_before: str = Field(default="", max_length=20000)
    roe_after: str = Field(default="", max_length=20000)
    reason: str = Field(default="", max_length=10000)


class ChangeRequestUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=200)
    description: str | None = Field(default=None, max_length=10000)
    scope_before: str | None = Field(default=None, max_length=20000)
    scope_after: str | None = Field(default=None, max_length=20000)
    roe_before: str | None = Field(default=None, max_length=20000)
    roe_after: str | None = Field(default=None, max_length=20000)
    reason: str | None = Field(default=None, max_length=10000)
    status: str | None = Field(default=None, max_length=16)
    rejection_reason: str | None = Field(default=None, max_length=5000)


class ChangeRequestOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    engagement_id: int
    title: str
    description: str
    scope_before: str
    scope_after: str
    roe_before: str
    roe_after: str
    reason: str
    status: str
    requested_by_id: int | None
    approved_by_id: int | None
    approved_at: datetime | None
    rejection_reason: str
    created_at: datetime
    updated_at: datetime


class ChangeRequestAction(BaseModel):
    """Approve or reject a change request."""
    action: str  # "approve" or "reject"
    rejection_reason: str = Field(default="", max_length=5000)


class AssetIn(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    asset_type: str = Field(min_length=1, max_length=32)
    value: str = Field(min_length=1, max_length=500)
    in_scope: bool = True
    owner_id: int | None = None
    environment: str = Field(default="", max_length=32)
    criticality: str = Field(default="medium", max_length=16)
    last_tested: date | None = None
    linked_finding_id: int | None = None


class AssetUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=200)
    asset_type: str | None = Field(default=None, min_length=1, max_length=32)
    value: str | None = Field(default=None, min_length=1, max_length=500)
    in_scope: bool | None = None
    owner_id: int | None = None
    environment: str | None = Field(default=None, max_length=32)
    criticality: str | None = Field(default=None, max_length=16)
    last_tested: date | None = None
    linked_finding_id: int | None = None


class AssetOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    engagement_id: int
    name: str
    asset_type: str
    value: str
    in_scope: bool
    owner_id: int | None
    environment: str
    criticality: str
    last_tested: date | None
    linked_finding_id: int | None
    created_at: datetime
    updated_at: datetime


class ScopeAssetIn(BaseModel):
    asset_type: str = Field(pattern="^(domain|url|ip|cidr)$")
    value: str = Field(min_length=1, max_length=512)
    in_scope: bool = True
    notes: str = Field(default="", max_length=2000)


class ScopeAssetUpdate(BaseModel):
    asset_type: str | None = Field(default=None, pattern="^(domain|url|ip|cidr)$")
    value: str | None = Field(default=None, min_length=1, max_length=512)
    in_scope: bool | None = None
    notes: str | None = Field(default=None, max_length=2000)


class ScopeAssetOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    engagement_id: int
    asset_type: str
    value: str
    in_scope: bool
    notes: str
    created_by_id: int | None
    created_at: datetime
    updated_at: datetime


class AvailabilityIn(BaseModel):
    start_date: date
    end_date: date
    period_type: Literal["leave", "training", "other_assignment", "other"] = "other"
    reason: str = Field(default="", max_length=2000)

    @model_validator(mode="after")
    def _validate_range(self):
        if self.end_date < self.start_date:
            raise ValueError("end_date harus sama atau setelah start_date")
        return self


class AvailabilityOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    user_id: int
    start_date: date
    end_date: date
    period_type: str
    reason: str
    created_by_id: int | None
    created_at: datetime
    updated_at: datetime


class RoERuleIn(BaseModel):
    active_hours: str = Field(default="", max_length=10000)  # JSON
    ip_allowlist: str = Field(default="", max_length=10000)  # JSON list
    prohibited_targets: str = Field(default="", max_length=10000)  # JSON list
    auto_enforcement: bool = False


class RoERuleUpdate(BaseModel):
    active_hours: str | None = Field(default=None, max_length=10000)
    ip_allowlist: str | None = Field(default=None, max_length=10000)
    prohibited_targets: str | None = Field(default=None, max_length=10000)
    auto_enforcement: bool | None = None


class RoERuleOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    engagement_id: int
    active_hours: str
    ip_allowlist: str
    prohibited_targets: str
    auto_enforcement: bool
    version: int
    created_by_id: int | None
    created_at: datetime
    updated_at: datetime


class StakeholderIn(BaseModel):
    user_id: int | None = None
    name: str = Field(min_length=1, max_length=200)
    role: str = Field(min_length=1, max_length=32)
    raci: str = Field(min_length=1, max_length=16)
    email: str = Field(default="", max_length=200)
    phone: str = Field(default="", max_length=50)


class StakeholderUpdate(BaseModel):
    user_id: int | None = None
    name: str | None = Field(default=None, min_length=1, max_length=200)
    role: str | None = Field(default=None, min_length=1, max_length=32)
    raci: str | None = Field(default=None, min_length=1, max_length=16)
    email: str | None = Field(default=None, max_length=200)
    phone: str | None = Field(default=None, max_length=50)


class StakeholderOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    engagement_id: int
    user_id: int | None
    name: str
    role: str
    raci: str
    email: str
    phone: str
    created_at: datetime
    updated_at: datetime


class MoMTemplateIn(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    content: str = Field(default="", max_length=50000)
    placeholders: str = Field(default="", max_length=10000)  # JSON list of placeholder names
    version: int = Field(default=1, ge=1)
    status: str = Field(default="draft", max_length=16)


class MoMTemplateUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=200)
    content: str | None = Field(default=None, max_length=50000)
    placeholders: str | None = Field(default=None, max_length=10000)
    version: int | None = Field(default=None, ge=1)
    status: str | None = Field(default=None, max_length=16)


class MoMTemplateOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    engagement_id: int | None
    name: str
    content: str
    placeholders: str
    version: int
    status: str
    created_by_id: int | None
    created_at: datetime
    updated_at: datetime


class MoMTemplateRenderIn(BaseModel):
    engagement: str = Field(default="", max_length=200)
    attendees: str = Field(default="", max_length=10000)
    decisions: str = Field(default="", max_length=10000)


class MoMTemplateRenderOut(BaseModel):
    template_id: int
    version: int
    content: str


class MeetingScheduleIn(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    meeting_type: str = Field(min_length=1, max_length=32)
    schedule_cron: str = Field(default="", max_length=100)
    next_meeting_date: date | None = None
    is_active: bool = True


class MeetingScheduleUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=200)
    meeting_type: str | None = Field(default=None, min_length=1, max_length=32)
    schedule_cron: str | None = Field(default=None, max_length=100)
    next_meeting_date: date | None = None
    is_active: bool | None = None


class MeetingScheduleOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    engagement_id: int
    title: str
    meeting_type: str
    schedule_cron: str
    next_meeting_date: date | None
    is_active: bool
    created_by_id: int | None
    created_at: datetime
    updated_at: datetime


class MoMSignIn(BaseModel):
    """Tanda tangan digital MoM oleh PM atau klien."""
    approver_role: str = Field(min_length=1, max_length=32)  # "pm" atau "client"


class ProgramIn(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    client: str = Field(min_length=1, max_length=200)
    okr: str = Field(default="", max_length=10000)
    budget: float = Field(default=0, ge=0)
    start_date: date
    end_date: date
    status: str = Field(default="planning", max_length=16)


class ProgramUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=200)
    client: str | None = Field(default=None, min_length=1, max_length=200)
    okr: str | None = Field(default=None, max_length=10000)
    budget: float | None = Field(default=None, ge=0)
    start_date: date | None = None
    end_date: date | None = None
    status: str | None = Field(default=None, max_length=16)


class ProgramOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    name: str
    client: str
    okr: str
    budget: float
    start_date: date
    end_date: date
    status: str
    created_by_id: int | None
    created_at: datetime
    updated_at: datetime


class MilestoneIn(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    phase: str = Field(min_length=1, max_length=32)
    start_date: date
    end_date: date
    status: str = Field(default="pending", max_length=16)
    depends_on_id: int | None = None
    owner_id: int | None = None
    gate_required: bool = True
    description: str = Field(default="", max_length=10000)


class MilestoneUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=200)
    phase: str | None = Field(default=None, min_length=1, max_length=32)
    start_date: date | None = None
    end_date: date | None = None
    status: str | None = Field(default=None, max_length=16)
    depends_on_id: int | None = None
    owner_id: int | None = None
    gate_required: bool | None = None
    gate_approved: bool | None = None
    description: str | None = Field(default=None, max_length=10000)


class MilestoneOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    engagement_id: int
    name: str
    phase: str
    start_date: date
    end_date: date
    status: str
    depends_on_id: int | None
    owner_id: int | None
    gate_required: bool
    gate_approved: bool
    gate_approved_by_id: int | None
    gate_approved_at: datetime | None
    description: str
    created_at: datetime
    updated_at: datetime


class MilestoneGateApprove(BaseModel):
    """Approve milestone gate."""
    approved: bool
    block_reason: str = Field(default="", max_length=5000)


class BoardColumnIn(BaseModel):
    name: str = Field(min_length=1, max_length=64)
    status: str = Field(min_length=1, max_length=16)
    wip_limit: int = Field(default=0, ge=0)
    position: int = Field(default=0, ge=0)
    swimlane_role: str = Field(default="", max_length=32)
    swimlane_asset: str = Field(default="", max_length=200)


class BoardColumnUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=64)
    status: str | None = Field(default=None, min_length=1, max_length=16)
    wip_limit: int | None = Field(default=None, ge=0)
    position: int | None = Field(default=None, ge=0)
    swimlane_role: str | None = Field(default=None, max_length=32)
    swimlane_asset: str | None = Field(default=None, max_length=200)


class BoardColumnOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    engagement_id: int
    name: str
    status: str
    wip_limit: int
    position: int
    swimlane_role: str
    swimlane_asset: str
    created_at: datetime
    updated_at: datetime


class EngagementPhaseGateIn(BaseModel):
    phase: str = Field(min_length=1, max_length=32)
    status: str = Field(default="open", max_length=16)
    block_reason: str = Field(default="", max_length=5000)


class EngagementPhaseGateUpdate(BaseModel):
    status: str | None = Field(default=None, max_length=16)
    block_reason: str | None = Field(default=None, max_length=5000)


class EngagementPhaseGateOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    engagement_id: int
    phase: str
    status: str
    approved_by_id: int | None
    approved_at: datetime | None
    block_reason: str
    created_at: datetime
    updated_at: datetime


class RAGStatusOut(BaseModel):
    engagement_id: int
    rag: str  # red, amber, green
    overdue_count: int
    critical_open_count: int
    pending_approvals: int
    readiness_score: int
    reasons: list[str]


class ExecutiveSummaryOut(BaseModel):
    total_engagements: int
    active_engagements: int
    completed_engagements: int
    total_findings: int
    open_findings: int
    critical_findings: int
    retest_passed_count: int
    overdue_tickets: int
    pending_approvals: int
    engagements: list[RAGStatusOut]


# ---------- Section 4: Ticketing & Issue Workflow ----------

class TicketWorkflowIn(BaseModel):
    from_status: str = Field(min_length=1, max_length=16)
    to_status: str = Field(min_length=1, max_length=16)
    allowed_roles: str = Field(default="", max_length=200)  # JSON list of roles
    required_fields: str = Field(default="", max_length=200)  # JSON list of field names
    condition_reason_required: bool = False


class TicketWorkflowUpdate(BaseModel):
    from_status: str | None = Field(default=None, min_length=1, max_length=16)
    to_status: str | None = Field(default=None, min_length=1, max_length=16)
    allowed_roles: str | None = Field(default=None, max_length=200)
    required_fields: str | None = Field(default=None, max_length=200)
    condition_reason_required: bool | None = None
    status: str | None = Field(default=None, max_length=16)


class TicketWorkflowOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    engagement_id: int
    from_status: str
    to_status: str
    allowed_roles: str
    required_fields: str
    condition_reason_required: bool
    status: str
    created_by_id: int | None
    created_at: datetime
    updated_at: datetime


class TicketWorkflowTransition(BaseModel):
    """Permintaan transisi status tiket dengan alasan."""
    to_status: str = Field(min_length=1, max_length=16)
    reason: str = Field(default="", max_length=5000)


class SLAPolicyIn(BaseModel):
    ticket_type: str = Field(min_length=1, max_length=24)
    priority: str = Field(min_length=1, max_length=16)
    response_hours: int = Field(default=24, ge=0)
    resolve_hours: int = Field(default=72, ge=0)
    breach_action: str = Field(default="notify", max_length=16)
    escalate_to_role: str = Field(default="lead", max_length=16)
    is_active: bool = True


class SLAPolicyUpdate(BaseModel):
    ticket_type: str | None = Field(default=None, min_length=1, max_length=24)
    priority: str | None = Field(default=None, min_length=1, max_length=16)
    response_hours: int | None = Field(default=None, ge=0)
    resolve_hours: int | None = Field(default=None, ge=0)
    breach_action: str | None = Field(default=None, max_length=16)
    escalate_to_role: str | None = Field(default=None, max_length=16)
    is_active: bool | None = None


class SLAPolicyOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    engagement_id: int
    ticket_type: str
    priority: str
    response_hours: int
    resolve_hours: int
    breach_action: str
    escalate_to_role: str
    is_active: bool
    created_at: datetime
    updated_at: datetime


class TicketSLAOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    ticket_id: int
    response_due_at: datetime | None
    resolve_due_at: datetime | None
    first_responded_at: datetime | None
    resolved_at: datetime | None
    response_breached: bool
    resolve_breached: bool
    escalated_at: datetime | None
    escalation_count: int
    created_at: datetime
    updated_at: datetime


class TicketTemplateIn(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    description: str = Field(default="", max_length=10000)
    type: str = Field(min_length=1, max_length=24)
    priority: str = Field(min_length=1, max_length=16)
    labels: str = Field(default="", max_length=500)
    is_recurring: bool = False
    recurring_cron: str = Field(default="", max_length=100)


class TicketTemplateUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=200)
    description: str | None = Field(default=None, max_length=10000)
    type: str | None = Field(default=None, min_length=1, max_length=24)
    priority: str | None = Field(default=None, min_length=1, max_length=16)
    labels: str | None = Field(default=None, max_length=500)
    is_recurring: bool | None = None
    recurring_cron: str | None = Field(default=None, max_length=100)
    status: str | None = Field(default=None, max_length=16)


class TicketTemplateOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    engagement_id: int
    name: str
    description: str
    type: str
    priority: str
    labels: str
    is_recurring: bool
    recurring_cron: str
    last_generated_at: datetime | None
    status: str
    created_by_id: int | None
    created_at: datetime
    updated_at: datetime


class WorklogIn(BaseModel):
    entity_type: str = Field(min_length=1, max_length=24)  # ticket, finding
    entity_id: int
    activity: str = Field(min_length=1, max_length=32)
    description: str = Field(default="", max_length=10000)
    started_at: str  # ISO datetime string
    stopped_at: str | None = None  # ISO datetime string
    duration_minutes: int = Field(default=0, ge=0)
    is_billable: bool = True


class WorklogUpdate(BaseModel):
    activity: str | None = Field(default=None, min_length=1, max_length=32)
    description: str | None = Field(default=None, max_length=10000)
    started_at: str | None = None
    stopped_at: str | None = None
    duration_minutes: int | None = Field(default=None, ge=0)
    is_billable: bool | None = None


class WorklogOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    engagement_id: int
    entity_type: str
    entity_id: int
    user_id: int
    activity: str
    description: str
    started_at: datetime | None
    stopped_at: datetime | None
    duration_minutes: int
    is_billable: bool
    created_at: datetime
    updated_at: datetime


class BulkTicketAction(BaseModel):
    """Aksi bulk pada multiple tiket."""
    ticket_ids: list[int] = Field(min_items=1, max_items=100)
    action: str  # "status_change", "assign", "priority_change", "delete"
    status: str | None = Field(default=None, max_length=16)
    assignee_id: int | None = None
    priority: str | None = Field(default=None, max_length=16)
    reason: str = Field(default="", max_length=5000)


class BulkTicketResult(BaseModel):
    processed: int
    failed: int
    errors: list[str] = []


# ---------- Extension to TicketIn/TicketUpdate ----------
# TicketIn dan TicketUpdate sudah ada di collab.py; ini adalah skema tambahan untuk SLA dan template
class TicketCreateFromTemplate(BaseModel):
    template_id: int | None = None  # diisi dari path parameter jika ada
    title: str = Field(min_length=1, max_length=200)
    description: str = Field(default="", max_length=20000)
    assignee_id: int | None = None
    due_date: date | None = None


# ---------- Section 5: Assignment & Resource Management ----------

class SkillIn(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    category: str = Field(default="", max_length=50)
    description: str = Field(default="", max_length=10000)


class SkillUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=100)
    category: str | None = Field(default=None, max_length=50)
    description: str | None = Field(default=None, max_length=10000)


class SkillOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    name: str
    category: str
    description: str
    created_at: datetime
    updated_at: datetime


class UserSkillIn(BaseModel):
    user_id: int
    skill_id: int
    proficiency: str = Field(default="intermediate", max_length=20)


class UserSkillUpdate(BaseModel):
    proficiency: str | None = Field(default=None, max_length=20)


class UserSkillOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    user_id: int
    skill_id: int
    proficiency: str
    created_at: datetime
    skill: SkillOut | None = None


class UserSkillWithSkill(UserSkillOut):
    pass


class SubstitutionIn(BaseModel):
    original_owner_id: int
    substitute_owner_id: int
    assignable_type: str = Field(min_length=1, max_length=24)
    assignable_id: int
    reason: str = Field(default="", max_length=10000)
    start_at: str  # ISO datetime string
    end_at: str | None = None


class SubstitutionUpdate(BaseModel):
    substitute_owner_id: int | None = None
    reason: str | None = Field(default=None, max_length=10000)
    start_at: str | None = None
    end_at: str | None = None
    is_active: bool | None = None


class SubstitutionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    engagement_id: int
    original_owner_id: int
    substitute_owner_id: int
    assignable_type: str
    assignable_id: int
    reason: str
    start_at: datetime | None
    end_at: datetime | None
    is_active: bool
    created_by_id: int | None
    created_at: datetime
    updated_at: datetime


class ApprovalDelegationIn(BaseModel):
    delegator_id: int
    delegatee_id: int
    delegation_type: str = Field(min_length=1, max_length=32)
    start_at: str
    end_at: str | None = None
    reason: str = Field(default="", max_length=10000)


class ApprovalDelegationUpdate(BaseModel):
    delegatee_id: int | None = None
    delegation_type: str | None = Field(default=None, max_length=32)
    start_at: str | None = None
    end_at: str | None = None
    is_active: bool | None = None
    reason: str | None = Field(default=None, max_length=10000)


class ApprovalDelegationOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    engagement_id: int
    delegator_id: int
    delegatee_id: int
    delegation_type: str
    start_at: datetime | None
    end_at: datetime | None
    is_active: bool
    reason: str
    created_by_id: int | None
    created_at: datetime
    updated_at: datetime


class WorkloadEntry(BaseModel):
    user_id: int
    user_name: str
    user_role: str
    total_capacity_pct: int
    assigned_capacity_pct: int
    available_capacity_pct: int
    over_allocated: bool
    assignment_count: int
    skills: list[str]


class WorkloadMatrixOut(BaseModel):
    engagement_id: int
    entries: list[WorkloadEntry]


# ---------- Section 6: Comment & Review Collaboration ----------

class ReviewQueueIn(BaseModel):
    entity_type: str = Field(min_length=1, max_length=24)
    entity_id: int
    reviewer_id: int | None = None
    status: str = Field(default="pending", max_length=16)
    priority: str = Field(default="medium", max_length=16)
    age_days: int = Field(default=0, ge=0)
    review_round: int = Field(default=1, ge=1)


class ReviewQueueUpdate(BaseModel):
    entity_type: str | None = Field(default=None, min_length=1, max_length=24)
    entity_id: int | None = None
    reviewer_id: int | None = None
    status: str | None = Field(default=None, max_length=16)
    priority: str | None = Field(default=None, max_length=16)
    age_days: int | None = Field(default=None, ge=0)
    review_round: int | None = Field(default=None, ge=1)


class ReviewQueueOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    engagement_id: int
    entity_type: str
    entity_id: int
    reviewer_id: int | None
    status: str
    priority: str
    age_days: int
    review_round: int
    created_at: datetime
    updated_at: datetime


class ReviewSuggestionIn(BaseModel):
    entity_type: str = Field(min_length=1, max_length=24)
    entity_id: int
    field_name: str = Field(min_length=1, max_length=64)
    original_text: str = Field(default="", max_length=100000)
    suggested_text: str = Field(default="", max_length=100000)
    diff_hunks: str = Field(default="", max_length=100000)


class ReviewSuggestionUpdate(BaseModel):
    entity_type: str | None = Field(default=None, min_length=1, max_length=24)
    entity_id: int | None = None
    field_name: str | None = Field(default=None, min_length=1, max_length=64)
    original_text: str | None = Field(default=None, max_length=100000)
    suggested_text: str | None = Field(default=None, max_length=100000)
    diff_hunks: str | None = Field(default=None, max_length=100000)
    status: str | None = Field(default=None, max_length=16)
    review_note: str | None = Field(default=None, max_length=10000)


class ReviewSuggestionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    engagement_id: int
    entity_type: str
    entity_id: int
    field_name: str
    original_text: str
    suggested_text: str
    diff_hunks: str
    status: str
    suggested_by_id: int | None
    reviewed_by_id: int | None
    reviewed_at: datetime | None
    review_note: str
    created_at: datetime
    updated_at: datetime


class ReviewSuggestionAction(BaseModel):
    action: str
    review_note: str = Field(default="", max_length=10000)


class ReviewChecklistIn(BaseModel):
    entity_type: str = Field(min_length=1, max_length=24)
    entity_id: int
    checklist_type: str = Field(min_length=1, max_length=64)
    item_name: str = Field(min_length=1, max_length=200)
    is_required: bool = True
    is_passed: bool = False
    notes: str = Field(default="", max_length=10000)


class ReviewChecklistUpdate(BaseModel):
    entity_type: str | None = Field(default=None, min_length=1, max_length=24)
    entity_id: int | None = None
    checklist_type: str | None = Field(default=None, min_length=1, max_length=64)
    item_name: str | None = Field(default=None, min_length=1, max_length=200)
    is_required: bool | None = None
    is_passed: bool | None = None
    notes: str | None = Field(default=None, max_length=10000)


class ReviewChecklistOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    engagement_id: int
    entity_type: str
    entity_id: int
    checklist_type: str
    item_name: str
    is_required: bool
    is_passed: bool
    notes: str
    checked_by_id: int | None
    checked_at: datetime | None
    created_at: datetime
    updated_at: datetime


# ---------- Section 7: ChatGroup & Real-time Communication ----------

class DirectMessageIn(BaseModel):
    recipient_id: int
    body: str = Field(min_length=1, max_length=100000)


class DirectMessageOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    conversation_id: str
    sender_id: int | None
    recipient_id: int | None
    body: str
    read_at: datetime | None
    created_at: datetime


class AutoBotNotificationIn(BaseModel):
    channel: str = Field(min_length=1, max_length=64)
    event_type: str = Field(min_length=1, max_length=32)
    title: str = Field(min_length=1, max_length=200)
    body: str = Field(default="", max_length=100000)
    entity_type: str = Field(default="", max_length=24)
    entity_id: int | None = None


class AutoBotNotificationOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    engagement_id: int
    channel: str
    event_type: str
    title: str
    body: str
    entity_type: str
    entity_id: int | None
    delivered: bool
    delivered_at: datetime | None
    created_at: datetime


# ---------- Section 8: Notifications & Inbox ----------

class NotificationPreferenceIn(BaseModel):
    kind: str = Field(min_length=1, max_length=24)
    channel: str = Field(default="in_app", max_length=24)
    enabled: bool = True
    dnd_start: str = Field(default="", max_length=5)
    dnd_end: str = Field(default="", max_length=5)


class NotificationPreferenceUpdate(BaseModel):
    kind: str | None = Field(default=None, min_length=1, max_length=24)
    channel: str | None = Field(default=None, max_length=24)
    enabled: bool | None = None
    dnd_start: str | None = Field(default=None, max_length=5)
    dnd_end: str | None = Field(default=None, max_length=5)


class NotificationPreferenceOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    user_id: int
    kind: str
    channel: str
    enabled: bool
    dnd_start: str
    dnd_end: str
    created_at: datetime
    updated_at: datetime


class NotificationDigestIn(BaseModel):
    digest_type: str = Field(min_length=1, max_length=16)
    digest_date: date
    notification_count: int = Field(default=0, ge=0)
    sent_at: datetime | None = None


class NotificationDigestOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    user_id: int
    digest_type: str
    digest_date: date
    notification_count: int
    sent_at: datetime | None
    created_at: datetime


class NotificationEscalationIn(BaseModel):
    notification_id: int
    escalation_level: int = Field(default=0, ge=0)
    escalated_at: datetime | None = None
    resolved_at: datetime | None = None


class NotificationEscalationUpdate(BaseModel):
    notification_id: int | None = None
    escalation_level: int | None = Field(default=None, ge=0)
    escalated_at: datetime | None = None
    resolved_at: datetime | None = None


class NotificationEscalationOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    notification_id: int
    escalation_level: int
    escalated_at: datetime | None
    resolved_at: datetime | None
    created_at: datetime


class NotificationIn(BaseModel):
    user_id: int
    actor_id: int | None = None
    kind: str = Field(default="system", max_length=24)
    title: str = Field(min_length=1, max_length=200)
    body: str = Field(default="", max_length=500)
    entity_type: str = Field(default="", max_length=24)
    entity_id: int | None = None
    link: str = Field(default="", max_length=255)


class NotificationUpdate(BaseModel):
    user_id: int | None = None
    actor_id: int | None = None
    kind: str | None = Field(default=None, max_length=24)
    title: str | None = Field(default=None, min_length=1, max_length=200)
    body: str | None = Field(default=None, max_length=500)
    entity_type: str | None = Field(default=None, max_length=24)
    entity_id: int | None = None
    link: str | None = Field(default=None, max_length=255)
    read_at: datetime | None = None


class NotificationOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    user_id: int
    actor_id: int | None
    kind: str
    title: str
    body: str
    entity_type: str
    entity_id: int | None
    link: str
    read: bool
    read_at: datetime | None
    created_at: datetime


class NotificationDeliverIn(BaseModel):
    channel: str | None = Field(default=None, max_length=24)


class NotificationDeliveryOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    notification_id: int
    user_id: int
    channel: str
    target: str
    status: str
    reason: str
    provider: str
    attempts: int
    last_error: str
    sent_at: datetime | None
    created_at: datetime
    updated_at: datetime


class TypingIn(BaseModel):
    typing: bool = True


# ---------- Section 9: Finding & Evidence ----------

class FindingUpdateExtended(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=200)
    description: str | None = Field(default=None, max_length=100000)
    impact: str | None = Field(default=None, max_length=100000)
    recommendation: str | None = Field(default=None, max_length=100000)
    cvss_vector: str | None = Field(default=None, max_length=512)
    due_date: str | None = None
    poc_steps: str | None = Field(default=None, max_length=100000)
    poc_request: str | None = Field(default=None, max_length=100000)
    poc_response: str | None = Field(default=None, max_length=100000)
    poc_screenshot: str | None = Field(default=None, max_length=500)
    poc_video: str | None = Field(default=None, max_length=500)


class SeverityOverrideIn(BaseModel):
    finding_id: int
    original_severity: str = Field(default="", max_length=12)
    overridden_severity: str = Field(min_length=1, max_length=12)
    reason: str = Field(default="", max_length=10000)
    override_by_id: int | None = None
    expiry_at: str | None = None


class SeverityOverrideReviewIn(BaseModel):
    action: Literal["approve", "reject"]
    note: str = Field(default="", max_length=5000)


class SeverityOverrideUpdate(BaseModel):
    finding_id: int | None = None
    original_severity: str | None = Field(default=None, min_length=1, max_length=12)
    overridden_severity: str | None = Field(default=None, min_length=1, max_length=12)
    reason: str | None = Field(default=None, max_length=10000)
    override_by_id: int | None = None
    override_at: str | None = None
    expiry_at: str | None = None


class SeverityOverrideOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    finding_id: int
    original_severity: str
    overridden_severity: str
    reason: str
    override_by_id: int | None
    override_at: datetime | None
    expiry_at: datetime | None
    status: str = "pending"
    approved_by_id: int | None = None
    approved_at: datetime | None = None
    review_note: str = ""
    created_at: datetime


class FindingDuplicateIn(BaseModel):
    finding_id: int
    duplicate_of_id: int | None = None
    action: str = Field(min_length=1, max_length=16)
    reason: str = Field(default="", max_length=10000)
    merged_by_id: int | None = None


class FindingDuplicateUpdate(BaseModel):
    finding_id: int | None = None
    duplicate_of_id: int | None = None
    action: str | None = Field(default=None, min_length=1, max_length=16)
    reason: str | None = Field(default=None, max_length=10000)
    merged_by_id: int | None = None


class FindingDuplicateOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    finding_id: int
    duplicate_of_id: int | None
    action: str
    reason: str
    merged_by_id: int | None
    merged_at: datetime | None
    created_at: datetime


class FindingMergeIn(BaseModel):
    primary_finding_id: int
    duplicate_finding_id: int
    reason: str = Field(default="", max_length=10000)


class FindingSplitIn(BaseModel):
    finding_id: int
    title: str = Field(min_length=1, max_length=200)
    description: str = Field(default="", max_length=20000)
    impact: str = Field(default="", max_length=10000)
    recommendation: str = Field(default="", max_length=10000)
    cvss_vector: str | None = Field(default=None, max_length=512)
    evidence_ids: list[int] = Field(default_factory=list)
    reason: str = Field(default="", max_length=10000)


class FindingRelationIn(BaseModel):
    engagement_id: int | None = None
    source_finding_id: int
    target_finding_id: int
    relation_type: str = Field(min_length=1, max_length=32)
    description: str = Field(default="", max_length=10000)


class FindingRelationUpdate(BaseModel):
    engagement_id: int | None = None
    source_finding_id: int | None = None
    target_finding_id: int | None = None
    relation_type: str | None = Field(default=None, min_length=1, max_length=32)
    description: str | None = Field(default=None, max_length=10000)


class FindingRelationOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    engagement_id: int
    source_finding_id: int
    target_finding_id: int
    relation_type: str
    description: str
    created_at: datetime


class EvidenceVaultIn(BaseModel):
    evidence_id: int
    checksum_sha256: str = Field(default="", max_length=64)
    thumbnail_path: str = Field(default="", max_length=500)
    preview_path: str = Field(default="", max_length=500)
    virus_scan_result: str = Field(default="", max_length=32)
    version: int = Field(default=1, ge=1)
    retention_days: int = Field(default=90, ge=0)


class EvidenceVaultUpdate(BaseModel):
    evidence_id: int | None = None
    checksum_sha256: str | None = Field(default=None, max_length=64)
    thumbnail_path: str | None = Field(default=None, max_length=500)
    preview_path: str | None = Field(default=None, max_length=500)
    virus_scan_result: str | None = Field(default=None, max_length=32)
    virus_scan_at: str | None = None
    version: int | None = Field(default=None, ge=1)
    retention_days: int | None = Field(default=None, ge=0)
    download_count: int | None = Field(default=None, ge=0)
    last_downloaded_at: str | None = None


class EvidenceVaultOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    evidence_id: int
    checksum_sha256: str
    thumbnail_path: str
    preview_path: str
    virus_scan_result: str
    virus_scan_at: datetime | None
    version: int
    retention_days: int
    download_count: int
    last_downloaded_at: datetime | None
    created_at: datetime
    updated_at: datetime
    filename: str = ""
    content_type: str = ""
    expires_at: datetime | None = None
    expired: bool = False
    has_preview: bool = False


class EvidenceVaultLogOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    vault_id: int
    evidence_id: int
    action: str
    actor_id: int | None
    detail: str
    created_at: datetime


# ---------- Section 10: Retest & Remediation ----------

class RemediationTicketIn(BaseModel):
    finding_id: int
    title: str = Field(min_length=1, max_length=200)
    description: str = Field(default="", max_length=10000)
    status: str = Field(default="open", max_length=16)
    assignee_id: int | None = None
    due_date: str | None = None


class RemediationTicketUpdate(BaseModel):
    finding_id: int | None = None
    title: str | None = Field(default=None, min_length=1, max_length=200)
    description: str | None = Field(default=None, max_length=10000)
    status: str | None = Field(default=None, max_length=16)
    assignee_id: int | None = None
    due_date: str | None = None


class RemediationTicketOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    engagement_id: int
    finding_id: int
    ticket_id: int | None
    title: str
    description: str
    status: str
    assignee_id: int | None
    due_date: str | None
    created_at: datetime
    updated_at: datetime


class RemediationRoundIn(BaseModel):
    remediation_ticket_id: int
    round_no: int = Field(default=1, ge=1)
    status: str = Field(default="scheduled", max_length=16)
    tester_id: int | None = None
    scheduled_at: str | None = None
    tested_at: str | None = None
    notes: str = Field(default="", max_length=10000)


class RemediationRoundOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    remediation_ticket_id: int
    round_no: int
    status: str
    tester_id: int | None
    scheduled_at: datetime | None
    tested_at: datetime | None
    notes: str
    created_at: datetime
    updated_at: datetime


class FixVerificationMatrixIn(BaseModel):
    finding_id: int
    round_no: int = Field(default=1, ge=1)
    status: str = Field(default="open", max_length=16)
    verdict: Literal["passed", "failed", "partial", "regression", None] = None
    reason: str = Field(default="", max_length=10000)
    evidence_id: int | None = None
    verified_by_id: int | None = None
    verified_at: str | None = None
    notes: str = Field(default="", max_length=10000)


class FixVerificationMatrixUpdate(BaseModel):
    finding_id: int | None = None
    round_no: int | None = Field(default=None, ge=1)
    status: str | None = Field(default=None, max_length=16)
    verdict: Literal["passed", "failed", "partial", "regression", None] = None
    reason: str | None = Field(default=None, max_length=10000)
    evidence_id: int | None = None
    verified_by_id: int | None = None
    verified_at: str | None = None
    notes: str | None = Field(default=None, max_length=10000)


class FixVerificationMatrixOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    engagement_id: int
    finding_id: int
    round_no: int
    status: str
    verdict: str | None = None
    reason: str = ""
    evidence_id: int | None = None
    verified_by_id: int | None
    verified_at: datetime | None
    notes: str
    created_at: datetime
    updated_at: datetime


class RegressionCheckIn(BaseModel):
    finding_id: int
    retest_round_id: int
    round_no: int = Field(default=1, ge=1)
    status: str = Field(default="passed", max_length=16)
    tested_at: str | None = None
    tester_id: int | None = None
    notes: str = Field(default="", max_length=10000)


class RegressionCheckUpdate(BaseModel):
    finding_id: int | None = None
    retest_round_id: int | None = None
    round_no: int | None = Field(default=None, ge=1)
    status: str | None = Field(default=None, max_length=16)
    tested_at: str | None = None
    tester_id: int | None = None
    notes: str | None = Field(default=None, max_length=10000)


class RegressionCheckOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    finding_id: int
    retest_round_id: int
    round_no: int
    status: str
    tested_at: datetime | None
    tester_id: int | None
    notes: str
    created_at: datetime
    updated_at: datetime | None = None


# ---------- Tahap 6: Tracker & Sumber Daya ----------

class BurndownPoint(BaseModel):
    date: date
    remaining: int
    completed: int
    ideal: float


class BurndownOut(BaseModel):
    engagement_id: int
    days: int
    total_tickets: int
    points: list[BurndownPoint]


class VelocityWeek(BaseModel):
    week_start: date
    week_end: date
    completed: int


class VelocityOut(BaseModel):
    engagement_id: int
    weeks: int
    total_completed: int
    average_per_week: float
    items: list[VelocityWeek]


class RiskRadarDimension(BaseModel):
    name: str
    score: int
    level: str
    detail: str


class RiskRadarOut(BaseModel):
    engagement_id: int
    overall_score: int
    level: str
    dimensions: list[RiskRadarDimension]


class WeeklyWorkloadWeek(BaseModel):
    week_start: date
    week_end: date
    allocated_pct: int
    assignments: int
    over_allocated: bool


class WeeklyWorkloadUser(BaseModel):
    user_id: int
    user_name: str
    user_role: str
    max_allocated_pct: int
    unavailability_days: int
    weeks: list[WeeklyWorkloadWeek]


class WeeklyWorkloadOut(BaseModel):
    engagement_id: int
    weeks: int
    entries: list[WeeklyWorkloadUser]


class SkillMatchEntry(BaseModel):
    user_id: int
    user_name: str
    user_role: str
    score: int
    matched_skills: list[str]
    current_load_pct: int
    available: bool


class SkillMatchOut(BaseModel):
    engagement_id: int | None
    skill_ids: list[int]
    entries: list[SkillMatchEntry]


class OnCallShiftIn(BaseModel):
    user_id: int
    role_label: str = Field(default="", max_length=64)
    start_at: str
    end_at: str | None = None
    note: str = Field(default="", max_length=10000)


class OnCallShiftUpdate(BaseModel):
    user_id: int | None = None
    role_label: str | None = Field(default=None, max_length=64)
    start_at: str | None = None
    end_at: str | None = None
    note: str | None = Field(default=None, max_length=10000)


class OnCallShiftOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    engagement_id: int
    user_id: int
    user_name: str | None = None
    role_label: str
    start_at: datetime
    end_at: datetime | None
    note: str
    created_by_id: int | None
    created_at: datetime
    updated_at: datetime


class AssignmentHistoryOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    engagement_id: int
    assignment_id: int
    assignable_type: str
    assignable_id: int
    action: str
    from_assignee_id: int | None
    from_assignee: str | None = None
    to_assignee_id: int | None
    to_assignee: str | None = None
    actor_id: int | None
    actor: str | None = None
    handover_note: str
    created_at: datetime


# ---------- Tahap 9: Portal klien ----------

class PortalTokenCreate(BaseModel):
    label: str = Field(default="", max_length=120)
    kind: Literal["viewer", "guest_reviewer"] = "viewer"
    finding_ids: list[int] = Field(default_factory=list, max_length=200)
    expires_in_days: int | None = Field(default=None, ge=1, le=365)


class PortalTokenOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    engagement_id: int
    label: str
    kind: str
    scope_findings: str = ""
    created_by_id: int | None = None
    created_at: datetime
    expires_at: datetime | None = None
    revoked_at: datetime | None = None
    last_used_at: datetime | None = None
    token: str | None = None  # plaintext hanya pada respons pembuatan


class PortalAckIn(BaseModel):
    decision: Literal["fix_planned", "accept_risk"]
    note: str = Field(default="", max_length=10000)
    client_name: str = Field(default="", max_length=120)
    valid_until: date | None = None


class PortalSubmissionIn(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    body: str = Field(default="", max_length=20000)
    kind: Literal["question", "clarification", "retest_request"] = "question"


# ---------- Tahap 10: Webhook outbound ----------

class WebhookCreate(BaseModel):
    engagement_id: int | None = None
    url: str = Field(min_length=1, max_length=2000)
    secret: str = Field(default="", max_length=500)
    events: list[str] = Field(default_factory=list, max_length=20)


class WebhookUpdate(BaseModel):
    url: str | None = Field(default=None, min_length=1, max_length=2000)
    secret: str | None = Field(default=None, max_length=500)
    events: list[str] | None = Field(default=None, max_length=20)
    active: bool | None = None


# ---------- Tahap 11: Klasifikasi & komersial ----------

class ClassificationIn(BaseModel):
    classification: Literal["public", "internal", "confidential", "restricted"]


class ContractMilestoneIn(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    amount: float = Field(ge=0)
    due_date: date | None = None
    status: Literal["pending", "completed", "invoiced"] = "pending"


class ContractIn(BaseModel):
    engagement_id: int
    client_name: str = Field(default="", max_length=200)
    value: float = Field(default=0, ge=0)
    currency: str = Field(default="IDR", max_length=8)
    billing_model: Literal["fixed_price", "t_m", "milestone"] = "fixed_price"
    rate_card: float | None = Field(default=None, ge=0)
    start_date: date | None = None
    end_date: date | None = None
    status: Literal["draft", "active", "completed", "cancelled"] = "active"
    notes: str = Field(default="", max_length=20000)
    milestones: list[ContractMilestoneIn] = Field(default_factory=list, max_length=50)


class ContractUpdate(BaseModel):
    client_name: str | None = Field(default=None, max_length=200)
    value: float | None = Field(default=None, ge=0)
    currency: str | None = Field(default=None, max_length=8)
    billing_model: Literal["fixed_price", "t_m", "milestone"] | None = None
    rate_card: float | None = Field(default=None, ge=0)
    start_date: date | None = None
    end_date: date | None = None
    status: Literal["draft", "active", "completed", "cancelled"] | None = None
    notes: str | None = Field(default=None, max_length=20000)


class InvoiceIn(BaseModel):
    number: str = Field(default="", max_length=64)
    amount: float = Field(gt=0)
    currency: str = Field(default="IDR", max_length=8)
    due_date: date | None = None
    notes: str = Field(default="", max_length=20000)


class InvoiceUpdate(BaseModel):
    status: Literal["draft", "sent", "paid", "cancelled"] | None = None
    due_date: date | None = None
    notes: str | None = Field(default=None, max_length=20000)


# ---------- Tahap 12: Platform ----------

class FeatureFlagIn(BaseModel):
    enabled: bool
    description: str = Field(default="", max_length=500)


class TenantIn(BaseModel):
    name: str = Field(default="", max_length=200)
    slug: str = Field(min_length=1, max_length=64)
