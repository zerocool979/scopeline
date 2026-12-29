# ERD SCOPELINE

Dokumen ini di-generate dari `backend/app/models.py` dan harus sinkron
dengan migrasi Alembic (`backend/app/migrations/versions`) serta kamus data.

```mermaid
erDiagram
    audit_log {
        int id PK
        datetime created_at
        int user_id
        string username
        string action
        string entity
        int entity_id
        string detail
        string prev_entry_hash
        string entry_hash
    }
    skills {
        int id PK
        string name
        string category
        text description
        datetime created_at
        datetime updated_at
    }
    tenants {
        int id PK
        string name
        string slug
        bool is_active
        datetime created_at
    }
    users {
        int id PK
        string username
        string full_name
        string password_hash
        string role
        bool is_active
        int failed_attempts
        datetime locked_until
        string totp_secret
        bool totp_enabled
        int token_version
        datetime created_at
    }
    api_tokens {
        int id PK
        int user_id FK
        string token_hash
        string name
        string scopes
        int created_by_id FK
        datetime created_at
        datetime expires_at
        datetime revoked_at
        datetime last_used_at
    }
    backup_records {
        int id PK
        string kind
        string path
        string checksum_sha256
        int size_bytes
        int created_by_id FK
        datetime created_at
    }
    direct_messages {
        int id PK
        string conversation_id
        int sender_id FK
        int recipient_id FK
        text body
        datetime read_at
        datetime created_at
    }
    engagements {
        int id PK
        string name
        string client
        text scope
        date start_date
        date end_date
        text roe_text
        bool roe_approved
        int roe_approved_by_id FK
        datetime roe_approved_at
        int roe_project_manager_approved_by_id FK
        datetime roe_project_manager_approved_at
        int roe_head_approved_by_id FK
        datetime roe_head_approved_at
        int program_id
        int tenant_id FK
        string status
        string brand_name
        string brand_color
        string brand_logo
        string classification
        int created_by_id FK
        datetime created_at
    }
    feature_flags {
        int id PK
        string key
        bool enabled
        string description
        int updated_by_id FK
        datetime updated_at
    }
    finding_templates {
        int id PK
        string title
        text description
        text impact
        text recommendation
        string cvss_vector
        string cvss_version
        string standard
        string standard_ref
        string category
        int version
        int family_id
        bool is_latest
        int created_by_id FK
        datetime created_at
    }
    note_templates {
        int id PK
        string name
        text content
        bool is_default
        int updated_by_id FK
        datetime created_at
        datetime updated_at
    }
    notification_digests {
        int id PK
        int user_id FK
        string digest_type
        date digest_date
        int notification_count
        datetime sent_at
        datetime created_at
    }
    notification_preferences {
        int id PK
        int user_id FK
        string kind
        string channel
        bool enabled
        string dnd_start
        string dnd_end
        datetime created_at
        datetime updated_at
    }
    notifications {
        int id PK
        int user_id FK
        int actor_id FK
        string kind
        string title
        string body
        string entity_type
        int entity_id
        string link
        datetime read_at
        datetime created_at
    }
    programs {
        int id PK
        string name
        string client
        text okr
        float budget
        date start_date
        date end_date
        string status
        int created_by_id FK
        datetime created_at
        datetime updated_at
    }
    report_templates {
        int id PK
        string kind
        int version
        string status
        string filename
        string notes
        int size
        blob data
        int created_by_id FK
        datetime created_at
        datetime activated_at
    }
    review_rounds {
        int id PK
        string entity_type
        int entity_id
        int round_no
        string decision
        string reason_category
        text feedback
        text suggested_diff
        string signed_hash
        datetime signed_at
        int reviewer_id FK
        datetime created_at
    }
    tester_unavailability {
        int id PK
        int user_id FK
        date start_date
        date end_date
        string period_type
        text reason
        int created_by_id FK
        datetime created_at
        datetime updated_at
    }
    user_skills {
        int id PK
        int user_id FK
        int skill_id FK
        string proficiency
        datetime created_at
    }
    approval_delegations {
        int id PK
        int engagement_id FK
        int delegator_id FK
        int delegatee_id FK
        string delegation_type
        datetime start_at
        datetime end_at
        bool is_active
        text reason
        int created_by_id FK
        datetime created_at
        datetime updated_at
    }
    assignment_histories {
        int id PK
        int engagement_id FK
        int assignment_id
        string assignable_type
        int assignable_id
        string action
        int from_assignee_id FK
        int to_assignee_id FK
        int actor_id FK
        text handover_note
        datetime created_at
    }
    assignments {
        int id PK
        int engagement_id FK
        string assignable_type
        int assignable_id
        int assignee_id FK
        int reviewer_id FK
        int delegated_by_id FK
        string status
        int capacity_pct
        date due_date
        text handover_note
        datetime created_at
        datetime updated_at
    }
    auto_bot_notifications {
        int id PK
        int engagement_id FK
        string channel
        string event_type
        string title
        text body
        string entity_type
        int entity_id
        bool delivered
        datetime delivered_at
        datetime created_at
    }
    board_columns {
        int id PK
        int engagement_id FK
        string name
        string status
        int wip_limit
        int position
        string swimlane_role
        string swimlane_asset
        datetime created_at
        datetime updated_at
    }
    change_requests {
        int id PK
        int engagement_id FK
        string title
        text description
        text scope_before
        text scope_after
        text roe_before
        text roe_after
        text reason
        string status
        int requested_by_id FK
        int approved_by_id FK
        datetime approved_at
        text rejection_reason
        datetime created_at
        datetime updated_at
    }
    channels {
        int id PK
        int engagement_id FK
        string name
        string type
        int created_by_id FK
        datetime created_at
    }
    client_portal_tokens {
        int id PK
        int engagement_id FK
        string token_hash
        string label
        string kind
        text scope_findings
        int created_by_id FK
        datetime created_at
        datetime expires_at
        datetime revoked_at
        datetime last_used_at
    }
    comments {
        int id PK
        int engagement_id FK
        string entity_type
        int entity_id
        int parent_id FK
        int author_id FK
        text body
        bool pinned
        bool resolved
        int resolved_by_id FK
        datetime edited_at
        datetime created_at
        datetime updated_at
    }
    contracts {
        int id PK
        int engagement_id FK
        string client_name
        float value
        string currency
        string billing_model
        float rate_card
        date start_date
        date end_date
        string status
        text notes
        int created_by_id FK
        datetime created_at
        datetime updated_at
    }
    dashboard_views {
        int id PK
        int user_id FK
        int engagement_id FK
        string name
        text widgets
        datetime created_at
        datetime updated_at
    }
    decision_logs {
        int id PK
        int engagement_id FK
        string title
        text decision
        text rationale
        text impact
        string status
        int supersedes_id FK
        int created_by_id FK
        datetime created_at
    }
    engagement_members {
        int engagement_id PK,FK
        int user_id PK,FK
        bool conflict_warning
        text conflict_override_reason
        text conflict_details
        int added_by_id FK
        datetime added_at
    }
    engagement_phase_gates {
        int id PK
        int engagement_id FK
        string phase
        string status
        int approved_by_id FK
        datetime approved_at
        text block_reason
        datetime created_at
        datetime updated_at
    }
    findings {
        int id PK
        int engagement_id FK
        int number
        string title
        text description
        text impact
        text recommendation
        string cvss_vector
        string cvss_version
        float cvss_score
        string severity
        string cvss_legacy_vector
        float cvss_legacy_score
        string cvss_legacy_severity
        string cvss_legacy_version
        string status
        text retest_notes
        string review_status
        text review_note
        date due_date
        int created_by_id FK
        datetime created_at
        datetime updated_at
        text poc_steps
        text poc_request
        text poc_response
        string poc_screenshot
        string poc_video
        float cvss_custom_score
        string cvss_custom_note
        text status_reason
        date risk_accepted_until
    }
    kickoff_items {
        int id PK
        int engagement_id FK
        string item
        int owner_id FK
        date due_date
        string status
        string evidence_file
        int version
        datetime created_at
        datetime updated_at
    }
    meeting_schedules {
        int id PK
        int engagement_id FK
        string title
        string meeting_type
        string schedule_cron
        date next_meeting_date
        bool is_active
        int created_by_id FK
        datetime created_at
        datetime updated_at
    }
    milestones {
        int id PK
        int engagement_id FK
        string name
        string phase
        date start_date
        date end_date
        string status
        int depends_on_id FK
        int owner_id FK
        bool gate_required
        bool gate_approved
        int gate_approved_by_id FK
        datetime gate_approved_at
        text description
        datetime created_at
        datetime updated_at
    }
    mom_templates {
        int id PK
        int engagement_id FK
        string name
        text content
        text placeholders
        int version
        string status
        int created_by_id FK
        datetime created_at
        datetime updated_at
    }
    moms {
        int id PK
        int engagement_id FK
        string title
        date date
        text attendees
        text agenda
        text decisions
        text action_items
        text attachments
        string status
        int version
        int created_by_id FK
        datetime created_at
        datetime updated_at
        datetime published_at
        int pm_approved_by_id FK
        datetime pm_approved_at
        int client_approved_by_id FK
        datetime client_approved_at
        string signature_hash
    }
    notes {
        int id PK
        int engagement_id FK
        int owner_id FK
        string title
        text content
        int version
        datetime created_at
        datetime updated_at
        int updated_by_id FK
    }
    notification_deliveries {
        int id PK
        int notification_id FK
        int user_id FK
        string channel
        string target
        string status
        string reason
        string provider
        int attempts
        text last_error
        datetime sent_at
        datetime created_at
        datetime updated_at
    }
    notification_escalations {
        int id PK
        int notification_id FK
        int escalation_level
        datetime escalated_at
        datetime resolved_at
        datetime created_at
    }
    oncall_shifts {
        int id PK
        int engagement_id FK
        int user_id FK
        string role_label
        datetime start_at
        datetime end_at
        text note
        int created_by_id FK
        datetime created_at
        datetime updated_at
    }
    published_reports {
        int id PK
        int engagement_id FK
        string kind
        string fingerprint
        string checksum_sha256
        int published_by_id FK
        datetime published_at
    }
    report_approvals {
        int id PK
        int engagement_id FK
        string kind
        string approver_role
        int approved_by_id FK
        string fingerprint
        datetime approved_at
    }
    report_sections {
        int id PK
        int report_id FK
        string section
        text body
        int version
        string status
        string watermark
        bool approved
        datetime published_at
        int created_by_id FK
        int updated_by_id FK
        datetime created_at
        datetime updated_at
    }
    report_share_links {
        int id PK
        int engagement_id FK
        string report_kind
        string token
        string access_code_hash
        string approval_fingerprint
        datetime expires_at
        int max_downloads
        int download_count
        datetime revoked_at
        datetime last_downloaded_at
        int created_by_id FK
        datetime created_at
    }
    review_checklists {
        int id PK
        int engagement_id FK
        string entity_type
        int entity_id
        string checklist_type
        string item_name
        bool is_required
        bool is_passed
        text notes
        int checked_by_id FK
        datetime checked_at
        datetime created_at
        datetime updated_at
    }
    review_queues {
        int id PK
        int engagement_id FK
        string entity_type
        int entity_id
        int reviewer_id FK
        string status
        string priority
        int age_days
        int review_round
        datetime created_at
        datetime updated_at
    }
    review_suggestions {
        int id PK
        int engagement_id FK
        string entity_type
        int entity_id
        string field_name
        text original_text
        text suggested_text
        text diff_hunks
        string status
        int suggested_by_id FK
        int reviewed_by_id FK
        datetime reviewed_at
        text review_note
        datetime created_at
        datetime updated_at
    }
    roe_rules {
        int id PK
        int engagement_id FK
        text active_hours
        text ip_allowlist
        text prohibited_targets
        bool auto_enforcement
        int version
        int created_by_id FK
        datetime created_at
        datetime updated_at
    }
    scope_assets {
        int id PK
        int engagement_id FK
        string asset_type
        string value
        bool in_scope
        text notes
        int created_by_id FK
        datetime created_at
        datetime updated_at
    }
    sla_policies {
        int id PK
        int engagement_id FK
        string ticket_type
        string priority
        int response_hours
        int resolve_hours
        string breach_action
        string escalate_to_role
        bool is_active
        datetime created_at
        datetime updated_at
    }
    stakeholders {
        int id PK
        int engagement_id FK
        int user_id FK
        string name
        string role
        string raci
        string email
        string phone
        datetime created_at
        datetime updated_at
    }
    substitutions {
        int id PK
        int engagement_id FK
        int original_owner_id FK
        int substitute_owner_id FK
        string assignable_type
        int assignable_id
        text reason
        datetime start_at
        datetime end_at
        bool is_active
        int created_by_id FK
        datetime created_at
        datetime updated_at
    }
    ticket_templates {
        int id PK
        int engagement_id FK
        string name
        text description
        string type
        string priority
        string labels
        bool is_recurring
        string recurring_cron
        datetime last_generated_at
        string status
        int created_by_id FK
        datetime created_at
        datetime updated_at
    }
    ticket_workflows {
        int id PK
        int engagement_id FK
        string from_status
        string to_status
        string allowed_roles
        string required_fields
        bool condition_reason_required
        string status
        int created_by_id FK
        datetime created_at
        datetime updated_at
    }
    webhooks {
        int id PK
        int engagement_id FK
        string url
        text secret_encrypted
        text events
        bool active
        int created_by_id FK
        datetime created_at
    }
    worklogs {
        int id PK
        int engagement_id FK
        string entity_type
        int entity_id
        int user_id FK
        string activity
        text description
        datetime started_at
        datetime stopped_at
        int duration_minutes
        bool is_billable
        datetime created_at
        datetime updated_at
    }
    assets {
        int id PK
        int engagement_id FK
        string name
        string asset_type
        string value
        bool in_scope
        int owner_id FK
        string environment
        string criticality
        date last_tested
        int linked_finding_id FK
        datetime created_at
        datetime updated_at
    }
    chat_messages {
        int id PK
        int channel_id FK
        int author_id FK
        text body
        string entity_type
        int entity_id
        text read_receipt
        datetime edited_at
        datetime created_at
    }
    contract_milestones {
        int id PK
        int contract_id FK
        string name
        float amount
        date due_date
        string status
    }
    finding_acknowledgments {
        int id PK
        int finding_id FK
        int portal_token_id FK
        string decision
        text note
        string client_name
        date valid_until
        string source_hash
        datetime acknowledged_at
    }
    finding_duplicates {
        int id PK
        int finding_id FK
        int duplicate_of_id FK
        string action
        text reason
        int merged_by_id FK
        datetime merged_at
        datetime created_at
    }
    finding_relations {
        int id PK
        int engagement_id FK
        int source_finding_id FK
        int target_finding_id FK
        string relation_type
        text description
        datetime created_at
    }
    finding_target_assets {
        int id PK
        int finding_id FK
        int scope_asset_id FK
        int created_by_id FK
        datetime created_at
    }
    invoices {
        int id PK
        int contract_id FK
        string number
        float amount
        string currency
        string status
        date due_date
        datetime issued_at
        datetime paid_at
        text notes
    }
    note_versions {
        int id PK
        int note_id FK
        int version
        text content
        int edited_by_id FK
        datetime created_at
    }
    retests {
        int id PK
        int finding_id FK
        int round_no
        string result
        date tested_at
        date planned_at
        text checklist
        text notes
        int tester_id FK
        datetime created_at
    }
    severity_overrides {
        int id PK
        int finding_id FK
        string original_severity
        string overridden_severity
        text reason
        int override_by_id FK
        datetime override_at
        datetime expiry_at
        string status
        int approved_by_id FK
        datetime approved_at
        text review_note
        datetime created_at
    }
    tickets {
        int id PK
        int engagement_id FK
        int number
        string title
        text description
        string type
        string priority
        string status
        int reporter_id FK
        int assignee_id FK
        int finding_id FK
        date due_date
        string labels
        int linked_mom_id FK
        datetime created_at
        datetime updated_at
        datetime closed_at
    }
    webhook_deliveries {
        int id PK
        int webhook_id FK
        string event
        text payload
        string signature
        string status
        int attempts
        int response_code
        text last_error
        datetime created_at
        datetime delivered_at
    }
    action_items {
        int id PK
        int mom_id FK
        int ticket_id FK
        int engagement_id FK
        string title
        text description
        int assignee_id FK
        date due
        string priority
        string status
        int created_by_id FK
        datetime created_at
        datetime updated_at
    }
    client_submissions {
        int id PK
        int engagement_id FK
        int portal_token_id FK
        string title
        text body
        string kind
        string status
        int ticket_id FK
        datetime created_at
    }
    evidence {
        int id PK
        int finding_id FK
        int retest_id FK
        string filename
        string stored_name
        string content_type
        int size
        blob data
        int uploaded_by_id FK
        datetime uploaded_at
    }
    regression_checks {
        int id PK
        int finding_id FK
        int retest_round_id FK
        int round_no
        string status
        datetime tested_at
        int tester_id FK
        text notes
        datetime created_at
    }
    remediation_tickets {
        int id PK
        int engagement_id FK
        int finding_id FK
        int ticket_id FK
        string title
        text description
        string status
        int assignee_id FK
        date due_date
        datetime created_at
        datetime updated_at
    }
    ticket_slas {
        int id PK
        int ticket_id FK
        datetime response_due_at
        datetime resolve_due_at
        datetime first_responded_at
        datetime resolved_at
        bool response_breached
        bool resolve_breached
        datetime escalated_at
        int escalation_count
        datetime created_at
        datetime updated_at
    }
    evidence_vaults {
        int id PK
        int evidence_id FK
        string checksum_sha256
        string thumbnail_path
        string preview_path
        string virus_scan_result
        datetime virus_scan_at
        int version
        int retention_days
        int download_count
        datetime last_downloaded_at
        datetime created_at
        datetime updated_at
    }
    fix_verification_matrix {
        int id PK
        int engagement_id FK
        int finding_id FK
        int round_no
        string status
        string verdict
        text reason
        int evidence_id FK
        int verified_by_id FK
        datetime verified_at
        text notes
        datetime created_at
        datetime updated_at
    }
    remediation_rounds {
        int id PK
        int remediation_ticket_id FK
        int round_no
        string status
        int tester_id FK
        datetime scheduled_at
        datetime tested_at
        text notes
        datetime created_at
        datetime updated_at
    }
    evidence_vault_logs {
        int id PK
        int vault_id FK
        int evidence_id
        string action
        int actor_id FK
        string detail
        datetime created_at
    }
    users ||--o{ api_tokens : "user_id -> users.id"
    users ||--o{ api_tokens : "created_by_id -> users.id"
    users ||--o{ backup_records : "created_by_id -> users.id"
    users ||--o{ direct_messages : "sender_id -> users.id"
    users ||--o{ direct_messages : "recipient_id -> users.id"
    users ||--o{ engagements : "roe_approved_by_id -> users.id"
    users ||--o{ engagements : "roe_project_manager_approved_by_id -> users.id"
    users ||--o{ engagements : "roe_head_approved_by_id -> users.id"
    tenants ||--o{ engagements : "tenant_id -> tenants.id"
    users ||--o{ engagements : "created_by_id -> users.id"
    users ||--o{ feature_flags : "updated_by_id -> users.id"
    users ||--o{ finding_templates : "created_by_id -> users.id"
    users ||--o{ note_templates : "updated_by_id -> users.id"
    users ||--o{ notification_digests : "user_id -> users.id"
    users ||--o{ notification_preferences : "user_id -> users.id"
    users ||--o{ notifications : "user_id -> users.id"
    users ||--o{ notifications : "actor_id -> users.id"
    users ||--o{ programs : "created_by_id -> users.id"
    users ||--o{ report_templates : "created_by_id -> users.id"
    users ||--o{ review_rounds : "reviewer_id -> users.id"
    users ||--o{ tester_unavailability : "user_id -> users.id"
    users ||--o{ tester_unavailability : "created_by_id -> users.id"
    users ||--o{ user_skills : "user_id -> users.id"
    skills ||--o{ user_skills : "skill_id -> skills.id"
    engagements ||--o{ approval_delegations : "engagement_id -> engagements.id"
    users ||--o{ approval_delegations : "delegator_id -> users.id"
    users ||--o{ approval_delegations : "delegatee_id -> users.id"
    users ||--o{ approval_delegations : "created_by_id -> users.id"
    engagements ||--o{ assignment_histories : "engagement_id -> engagements.id"
    users ||--o{ assignment_histories : "from_assignee_id -> users.id"
    users ||--o{ assignment_histories : "to_assignee_id -> users.id"
    users ||--o{ assignment_histories : "actor_id -> users.id"
    engagements ||--o{ assignments : "engagement_id -> engagements.id"
    users ||--o{ assignments : "assignee_id -> users.id"
    users ||--o{ assignments : "reviewer_id -> users.id"
    users ||--o{ assignments : "delegated_by_id -> users.id"
    engagements ||--o{ auto_bot_notifications : "engagement_id -> engagements.id"
    engagements ||--o{ board_columns : "engagement_id -> engagements.id"
    engagements ||--o{ change_requests : "engagement_id -> engagements.id"
    users ||--o{ change_requests : "requested_by_id -> users.id"
    users ||--o{ change_requests : "approved_by_id -> users.id"
    engagements ||--o{ channels : "engagement_id -> engagements.id"
    users ||--o{ channels : "created_by_id -> users.id"
    engagements ||--o{ client_portal_tokens : "engagement_id -> engagements.id"
    users ||--o{ client_portal_tokens : "created_by_id -> users.id"
    engagements ||--o{ comments : "engagement_id -> engagements.id"
    comments ||--o{ comments : "parent_id -> comments.id"
    users ||--o{ comments : "author_id -> users.id"
    users ||--o{ comments : "resolved_by_id -> users.id"
    engagements ||--o{ contracts : "engagement_id -> engagements.id"
    users ||--o{ contracts : "created_by_id -> users.id"
    users ||--o{ dashboard_views : "user_id -> users.id"
    engagements ||--o{ dashboard_views : "engagement_id -> engagements.id"
    engagements ||--o{ decision_logs : "engagement_id -> engagements.id"
    decision_logs ||--o{ decision_logs : "supersedes_id -> decision_logs.id"
    users ||--o{ decision_logs : "created_by_id -> users.id"
    engagements ||--o{ engagement_members : "engagement_id -> engagements.id"
    users ||--o{ engagement_members : "user_id -> users.id"
    users ||--o{ engagement_members : "added_by_id -> users.id"
    engagements ||--o{ engagement_phase_gates : "engagement_id -> engagements.id"
    users ||--o{ engagement_phase_gates : "approved_by_id -> users.id"
    engagements ||--o{ findings : "engagement_id -> engagements.id"
    users ||--o{ findings : "created_by_id -> users.id"
    engagements ||--o{ kickoff_items : "engagement_id -> engagements.id"
    users ||--o{ kickoff_items : "owner_id -> users.id"
    engagements ||--o{ meeting_schedules : "engagement_id -> engagements.id"
    users ||--o{ meeting_schedules : "created_by_id -> users.id"
    engagements ||--o{ milestones : "engagement_id -> engagements.id"
    milestones ||--o{ milestones : "depends_on_id -> milestones.id"
    users ||--o{ milestones : "owner_id -> users.id"
    users ||--o{ milestones : "gate_approved_by_id -> users.id"
    engagements ||--o{ mom_templates : "engagement_id -> engagements.id"
    users ||--o{ mom_templates : "created_by_id -> users.id"
    engagements ||--o{ moms : "engagement_id -> engagements.id"
    users ||--o{ moms : "created_by_id -> users.id"
    users ||--o{ moms : "pm_approved_by_id -> users.id"
    users ||--o{ moms : "client_approved_by_id -> users.id"
    engagements ||--o{ notes : "engagement_id -> engagements.id"
    users ||--o{ notes : "owner_id -> users.id"
    users ||--o{ notes : "updated_by_id -> users.id"
    notifications ||--o{ notification_deliveries : "notification_id -> notifications.id"
    users ||--o{ notification_deliveries : "user_id -> users.id"
    notifications ||--o{ notification_escalations : "notification_id -> notifications.id"
    engagements ||--o{ oncall_shifts : "engagement_id -> engagements.id"
    users ||--o{ oncall_shifts : "user_id -> users.id"
    users ||--o{ oncall_shifts : "created_by_id -> users.id"
    engagements ||--o{ published_reports : "engagement_id -> engagements.id"
    users ||--o{ published_reports : "published_by_id -> users.id"
    engagements ||--o{ report_approvals : "engagement_id -> engagements.id"
    users ||--o{ report_approvals : "approved_by_id -> users.id"
    engagements ||--o{ report_sections : "report_id -> engagements.id"
    users ||--o{ report_sections : "created_by_id -> users.id"
    users ||--o{ report_sections : "updated_by_id -> users.id"
    engagements ||--o{ report_share_links : "engagement_id -> engagements.id"
    users ||--o{ report_share_links : "created_by_id -> users.id"
    engagements ||--o{ review_checklists : "engagement_id -> engagements.id"
    users ||--o{ review_checklists : "checked_by_id -> users.id"
    engagements ||--o{ review_queues : "engagement_id -> engagements.id"
    users ||--o{ review_queues : "reviewer_id -> users.id"
    engagements ||--o{ review_suggestions : "engagement_id -> engagements.id"
    users ||--o{ review_suggestions : "suggested_by_id -> users.id"
    users ||--o{ review_suggestions : "reviewed_by_id -> users.id"
    engagements ||--o{ roe_rules : "engagement_id -> engagements.id"
    users ||--o{ roe_rules : "created_by_id -> users.id"
    engagements ||--o{ scope_assets : "engagement_id -> engagements.id"
    users ||--o{ scope_assets : "created_by_id -> users.id"
    engagements ||--o{ sla_policies : "engagement_id -> engagements.id"
    engagements ||--o{ stakeholders : "engagement_id -> engagements.id"
    users ||--o{ stakeholders : "user_id -> users.id"
    engagements ||--o{ substitutions : "engagement_id -> engagements.id"
    users ||--o{ substitutions : "original_owner_id -> users.id"
    users ||--o{ substitutions : "substitute_owner_id -> users.id"
    users ||--o{ substitutions : "created_by_id -> users.id"
    engagements ||--o{ ticket_templates : "engagement_id -> engagements.id"
    users ||--o{ ticket_templates : "created_by_id -> users.id"
    engagements ||--o{ ticket_workflows : "engagement_id -> engagements.id"
    users ||--o{ ticket_workflows : "created_by_id -> users.id"
    engagements ||--o{ webhooks : "engagement_id -> engagements.id"
    users ||--o{ webhooks : "created_by_id -> users.id"
    engagements ||--o{ worklogs : "engagement_id -> engagements.id"
    users ||--o{ worklogs : "user_id -> users.id"
    engagements ||--o{ assets : "engagement_id -> engagements.id"
    users ||--o{ assets : "owner_id -> users.id"
    findings ||--o{ assets : "linked_finding_id -> findings.id"
    channels ||--o{ chat_messages : "channel_id -> channels.id"
    users ||--o{ chat_messages : "author_id -> users.id"
    contracts ||--o{ contract_milestones : "contract_id -> contracts.id"
    findings ||--o{ finding_acknowledgments : "finding_id -> findings.id"
    client_portal_tokens ||--o{ finding_acknowledgments : "portal_token_id -> client_portal_tokens.id"
    findings ||--o{ finding_duplicates : "finding_id -> findings.id"
    findings ||--o{ finding_duplicates : "duplicate_of_id -> findings.id"
    users ||--o{ finding_duplicates : "merged_by_id -> users.id"
    engagements ||--o{ finding_relations : "engagement_id -> engagements.id"
    findings ||--o{ finding_relations : "source_finding_id -> findings.id"
    findings ||--o{ finding_relations : "target_finding_id -> findings.id"
    findings ||--o{ finding_target_assets : "finding_id -> findings.id"
    scope_assets ||--o{ finding_target_assets : "scope_asset_id -> scope_assets.id"
    users ||--o{ finding_target_assets : "created_by_id -> users.id"
    contracts ||--o{ invoices : "contract_id -> contracts.id"
    notes ||--o{ note_versions : "note_id -> notes.id"
    users ||--o{ note_versions : "edited_by_id -> users.id"
    findings ||--o{ retests : "finding_id -> findings.id"
    users ||--o{ retests : "tester_id -> users.id"
    findings ||--o{ severity_overrides : "finding_id -> findings.id"
    users ||--o{ severity_overrides : "override_by_id -> users.id"
    users ||--o{ severity_overrides : "approved_by_id -> users.id"
    engagements ||--o{ tickets : "engagement_id -> engagements.id"
    users ||--o{ tickets : "reporter_id -> users.id"
    users ||--o{ tickets : "assignee_id -> users.id"
    findings ||--o{ tickets : "finding_id -> findings.id"
    moms ||--o{ tickets : "linked_mom_id -> moms.id"
    webhooks ||--o{ webhook_deliveries : "webhook_id -> webhooks.id"
    moms ||--o{ action_items : "mom_id -> moms.id"
    tickets ||--o{ action_items : "ticket_id -> tickets.id"
    engagements ||--o{ action_items : "engagement_id -> engagements.id"
    users ||--o{ action_items : "assignee_id -> users.id"
    users ||--o{ action_items : "created_by_id -> users.id"
    engagements ||--o{ client_submissions : "engagement_id -> engagements.id"
    client_portal_tokens ||--o{ client_submissions : "portal_token_id -> client_portal_tokens.id"
    tickets ||--o{ client_submissions : "ticket_id -> tickets.id"
    findings ||--o{ evidence : "finding_id -> findings.id"
    retests ||--o{ evidence : "retest_id -> retests.id"
    users ||--o{ evidence : "uploaded_by_id -> users.id"
    findings ||--o{ regression_checks : "finding_id -> findings.id"
    retests ||--o{ regression_checks : "retest_round_id -> retests.id"
    users ||--o{ regression_checks : "tester_id -> users.id"
    engagements ||--o{ remediation_tickets : "engagement_id -> engagements.id"
    findings ||--o{ remediation_tickets : "finding_id -> findings.id"
    tickets ||--o{ remediation_tickets : "ticket_id -> tickets.id"
    users ||--o{ remediation_tickets : "assignee_id -> users.id"
    tickets ||--o{ ticket_slas : "ticket_id -> tickets.id"
    evidence ||--o{ evidence_vaults : "evidence_id -> evidence.id"
    engagements ||--o{ fix_verification_matrix : "engagement_id -> engagements.id"
    findings ||--o{ fix_verification_matrix : "finding_id -> findings.id"
    evidence ||--o{ fix_verification_matrix : "evidence_id -> evidence.id"
    users ||--o{ fix_verification_matrix : "verified_by_id -> users.id"
    remediation_tickets ||--o{ remediation_rounds : "remediation_ticket_id -> remediation_tickets.id"
    users ||--o{ remediation_rounds : "tester_id -> users.id"
    evidence_vaults ||--o{ evidence_vault_logs : "vault_id -> evidence_vaults.id"
    users ||--o{ evidence_vault_logs : "actor_id -> users.id"
```
