# Kamus Data SCOPELINE

Di-generate dari metadata SQLAlchemy. Tipe mengikuti model; constraint
dan index mengikuti migrasi/model aktual.

## `audit_log`

| Kolom | Tipe | Null | Default | PK | FK / On Delete | Index |
|---|---|---|---|---|---|---|
| `id` | `INTEGER` | NO | `-` | YES | - | - |
| `created_at` | `DATETIME` | NO | `<function utcnow at 0x1094d8360>` | NO | - | ix_audit_log_created_at |
| `user_id` | `INTEGER` | YES | `-` | NO | - | - |
| `username` | `VARCHAR(64)` | NO | `-` | NO | - | - |
| `action` | `VARCHAR(64)` | NO | `-` | NO | - | - |
| `entity` | `VARCHAR(32)` | NO | `` | NO | - | - |
| `entity_id` | `INTEGER` | YES | `-` | NO | - | - |
| `detail` | `VARCHAR(1000)` | NO | `` | NO | - | - |

## `skills`

| Kolom | Tipe | Null | Default | PK | FK / On Delete | Index |
|---|---|---|---|---|---|---|
| `id` | `INTEGER` | NO | `-` | YES | - | - |
| `name` | `VARCHAR(100)` | NO | `-` | NO | - | ix_skills_name |
| `category` | `VARCHAR(50)` | NO | `` | NO | - | - |
| `description` | `TEXT` | NO | `` | NO | - | - |
| `created_at` | `DATETIME` | NO | `<function utcnow at 0x1095ac360>` | NO | - | - |
| `updated_at` | `DATETIME` | NO | `<function utcnow at 0x1095ac400>` | NO | - | - |

## `users`

| Kolom | Tipe | Null | Default | PK | FK / On Delete | Index |
|---|---|---|---|---|---|---|
| `id` | `INTEGER` | NO | `-` | YES | - | - |
| `username` | `VARCHAR(64)` | NO | `-` | NO | - | ix_users_username |
| `full_name` | `VARCHAR(120)` | NO | `-` | NO | - | - |
| `password_hash` | `VARCHAR(255)` | NO | `-` | NO | - | - |
| `role` | `VARCHAR(16)` | NO | `-` | NO | - | - |
| `is_active` | `BOOLEAN` | NO | `True` | NO | - | - |
| `failed_attempts` | `INTEGER` | NO | `0` | NO | - | - |
| `locked_until` | `DATETIME` | YES | `-` | NO | - | - |
| `totp_secret` | `VARCHAR(255)` | YES | `-` | NO | - | - |
| `totp_enabled` | `BOOLEAN` | NO | `False` | NO | - | - |
| `token_version` | `INTEGER` | NO | `0` | NO | - | - |
| `created_at` | `DATETIME` | NO | `<function utcnow at 0x109427560>` | NO | - | - |

## `direct_messages`

| Kolom | Tipe | Null | Default | PK | FK / On Delete | Index |
|---|---|---|---|---|---|---|
| `id` | `INTEGER` | NO | `-` | YES | - | - |
| `conversation_id` | `VARCHAR(100)` | NO | `-` | NO | - | ix_direct_messages_conversation, ix_direct_messages_conversation_id |
| `sender_id` | `INTEGER` | NO | `-` | NO | `users.id` / NO ACTION | ix_direct_messages_sender_id |
| `recipient_id` | `INTEGER` | NO | `-` | NO | `users.id` / NO ACTION | ix_direct_messages_recipient_id |
| `body` | `TEXT` | NO | `-` | NO | - | - |
| `read_at` | `DATETIME` | YES | `-` | NO | - | - |
| `created_at` | `DATETIME` | NO | `<function utcnow at 0x1099545e0>` | NO | - | ix_direct_messages_conversation, ix_direct_messages_created_at |

## `engagements`

| Kolom | Tipe | Null | Default | PK | FK / On Delete | Index |
|---|---|---|---|---|---|---|
| `id` | `INTEGER` | NO | `-` | YES | - | - |
| `name` | `VARCHAR(200)` | NO | `-` | NO | - | - |
| `client` | `VARCHAR(200)` | NO | `-` | NO | - | - |
| `scope` | `TEXT` | NO | `` | NO | - | - |
| `start_date` | `DATE` | NO | `-` | NO | - | - |
| `end_date` | `DATE` | NO | `-` | NO | - | - |
| `roe_text` | `TEXT` | NO | `` | NO | - | - |
| `roe_approved` | `BOOLEAN` | NO | `False` | NO | - | - |
| `roe_approved_by_id` | `INTEGER` | YES | `-` | NO | `users.id` / NO ACTION | - |
| `roe_approved_at` | `DATETIME` | YES | `-` | NO | - | - |
| `roe_project_manager_approved_by_id` | `INTEGER` | YES | `-` | NO | `users.id` / NO ACTION | - |
| `roe_project_manager_approved_at` | `DATETIME` | YES | `-` | NO | - | - |
| `roe_head_approved_by_id` | `INTEGER` | YES | `-` | NO | `users.id` / NO ACTION | - |
| `roe_head_approved_at` | `DATETIME` | YES | `-` | NO | - | - |
| `program_id` | `INTEGER` | YES | `-` | NO | - | ix_engagements_program_id |
| `status` | `VARCHAR(16)` | NO | `draft` | NO | - | ix_engagements_status |
| `brand_name` | `VARCHAR(120)` | NO | `` | NO | - | - |
| `brand_color` | `VARCHAR(16)` | NO | `` | NO | - | - |
| `brand_logo` | `VARCHAR(500)` | NO | `` | NO | - | - |
| `created_by_id` | `INTEGER` | YES | `-` | NO | `users.id` / NO ACTION | - |
| `created_at` | `DATETIME` | NO | `<function utcnow at 0x10944e3e0>` | NO | - | - |

## `finding_templates`

| Kolom | Tipe | Null | Default | PK | FK / On Delete | Index |
|---|---|---|---|---|---|---|
| `id` | `INTEGER` | NO | `-` | YES | - | - |
| `title` | `VARCHAR(200)` | NO | `-` | NO | - | - |
| `description` | `TEXT` | NO | `` | NO | - | - |
| `impact` | `TEXT` | NO | `` | NO | - | - |
| `recommendation` | `TEXT` | NO | `` | NO | - | - |
| `cvss_vector` | `VARCHAR(512)` | NO | `-` | NO | - | - |
| `cvss_version` | `VARCHAR(8)` | NO | `4.0` | NO | - | - |
| `standard` | `VARCHAR(64)` | NO | `` | NO | - | - |
| `standard_ref` | `VARCHAR(120)` | NO | `` | NO | - | - |
| `category` | `VARCHAR(64)` | NO | `` | NO | - | - |
| `version` | `INTEGER` | NO | `1` | NO | - | - |
| `family_id` | `INTEGER` | YES | `-` | NO | - | - |
| `is_latest` | `BOOLEAN` | NO | `True` | NO | - | - |
| `created_by_id` | `INTEGER` | YES | `-` | NO | `users.id` / NO ACTION | - |
| `created_at` | `DATETIME` | YES | `<function utcnow at 0x1094aaf20>` | NO | - | - |

## `note_templates`

| Kolom | Tipe | Null | Default | PK | FK / On Delete | Index |
|---|---|---|---|---|---|---|
| `id` | `INTEGER` | NO | `-` | YES | - | - |
| `name` | `VARCHAR(120)` | NO | `-` | NO | - | - |
| `content` | `TEXT` | NO | `` | NO | - | - |
| `is_default` | `BOOLEAN` | NO | `False` | NO | - | - |
| `updated_by_id` | `INTEGER` | YES | `-` | NO | `users.id` / NO ACTION | - |
| `created_at` | `DATETIME` | NO | `<function utcnow at 0x1094d9440>` | NO | - | - |
| `updated_at` | `DATETIME` | NO | `<function utcnow at 0x1094d94e0>` | NO | - | - |

Unique constraints: name

## `notification_digests`

| Kolom | Tipe | Null | Default | PK | FK / On Delete | Index |
|---|---|---|---|---|---|---|
| `id` | `INTEGER` | NO | `-` | YES | - | - |
| `user_id` | `INTEGER` | NO | `-` | NO | `users.id` / CASCADE | ix_notification_digests_user_date, ix_notification_digests_user_id |
| `digest_type` | `VARCHAR(16)` | NO | `-` | NO | - | - |
| `digest_date` | `DATE` | NO | `-` | NO | - | ix_notification_digests_user_date |
| `notification_count` | `INTEGER` | NO | `0` | NO | - | - |
| `sent_at` | `DATETIME` | YES | `-` | NO | - | - |
| `created_at` | `DATETIME` | NO | `<function utcnow at 0x1099782c0>` | NO | - | - |

## `notification_preferences`

| Kolom | Tipe | Null | Default | PK | FK / On Delete | Index |
|---|---|---|---|---|---|---|
| `id` | `INTEGER` | NO | `-` | YES | - | - |
| `user_id` | `INTEGER` | NO | `-` | NO | `users.id` / CASCADE | ix_notification_preferences_user, ix_notification_preferences_user_id |
| `kind` | `VARCHAR(24)` | NO | `-` | NO | - | - |
| `channel` | `VARCHAR(24)` | NO | `in_app` | NO | - | - |
| `enabled` | `BOOLEAN` | NO | `True` | NO | - | - |
| `dnd_start` | `VARCHAR(5)` | NO | `` | NO | - | - |
| `dnd_end` | `VARCHAR(5)` | NO | `` | NO | - | - |
| `created_at` | `DATETIME` | NO | `<function utcnow at 0x109956fc0>` | NO | - | - |
| `updated_at` | `DATETIME` | NO | `<function utcnow at 0x109957060>` | NO | - | - |

## `notifications`

| Kolom | Tipe | Null | Default | PK | FK / On Delete | Index |
|---|---|---|---|---|---|---|
| `id` | `INTEGER` | NO | `-` | YES | - | - |
| `user_id` | `INTEGER` | NO | `-` | NO | `users.id` / CASCADE | ix_notifications_user_id |
| `actor_id` | `INTEGER` | YES | `-` | NO | `users.id` / NO ACTION | - |
| `kind` | `VARCHAR(24)` | NO | `system` | NO | - | - |
| `title` | `VARCHAR(200)` | NO | `-` | NO | - | - |
| `body` | `VARCHAR(500)` | NO | `` | NO | - | - |
| `entity_type` | `VARCHAR(24)` | NO | `` | NO | - | - |
| `entity_id` | `INTEGER` | YES | `-` | NO | - | - |
| `link` | `VARCHAR(255)` | NO | `` | NO | - | - |
| `read_at` | `DATETIME` | YES | `-` | NO | - | ix_notifications_read_at |
| `created_at` | `DATETIME` | NO | `<function utcnow at 0x1095daa20>` | NO | - | ix_notifications_created_at |

## `programs`

| Kolom | Tipe | Null | Default | PK | FK / On Delete | Index |
|---|---|---|---|---|---|---|
| `id` | `INTEGER` | NO | `-` | YES | - | - |
| `name` | `VARCHAR(200)` | NO | `-` | NO | - | - |
| `client` | `VARCHAR(200)` | NO | `-` | NO | - | ix_programs_client |
| `okr` | `TEXT` | NO | `` | NO | - | - |
| `budget` | `FLOAT` | NO | `0` | NO | - | - |
| `start_date` | `DATE` | NO | `-` | NO | - | - |
| `end_date` | `DATE` | NO | `-` | NO | - | - |
| `status` | `VARCHAR(16)` | NO | `planning` | NO | - | ix_programs_status |
| `created_by_id` | `INTEGER` | YES | `-` | NO | `users.id` / NO ACTION | - |
| `created_at` | `DATETIME` | NO | `<function utcnow at 0x109881580>` | NO | - | - |
| `updated_at` | `DATETIME` | NO | `<function utcnow at 0x109881620>` | NO | - | - |

## `report_templates`

| Kolom | Tipe | Null | Default | PK | FK / On Delete | Index |
|---|---|---|---|---|---|---|
| `id` | `INTEGER` | NO | `-` | YES | - | - |
| `kind` | `VARCHAR(16)` | NO | `-` | NO | - | ix_report_templates_kind |
| `version` | `INTEGER` | NO | `-` | NO | - | - |
| `status` | `VARCHAR(16)` | NO | `draft` | NO | - | - |
| `filename` | `VARCHAR(255)` | NO | `-` | NO | - | - |
| `notes` | `VARCHAR(500)` | NO | `` | NO | - | - |
| `size` | `INTEGER` | NO | `-` | NO | - | - |
| `data` | `BLOB` | NO | `-` | NO | - | - |
| `created_by_id` | `INTEGER` | YES | `-` | NO | `users.id` / NO ACTION | - |
| `created_at` | `DATETIME` | NO | `<function utcnow at 0x109537420>` | NO | - | - |
| `activated_at` | `DATETIME` | YES | `-` | NO | - | - |

Unique constraints: kind, version

## `review_rounds`

| Kolom | Tipe | Null | Default | PK | FK / On Delete | Index |
|---|---|---|---|---|---|---|
| `id` | `INTEGER` | NO | `-` | YES | - | - |
| `entity_type` | `VARCHAR(24)` | NO | `-` | NO | - | ix_review_rounds_entity_type |
| `entity_id` | `INTEGER` | NO | `-` | NO | - | ix_review_rounds_entity_id |
| `round_no` | `INTEGER` | NO | `-` | NO | - | - |
| `decision` | `VARCHAR(16)` | NO | `-` | NO | - | - |
| `reason_category` | `VARCHAR(24)` | NO | `` | NO | - | - |
| `feedback` | `TEXT` | NO | `` | NO | - | - |
| `suggested_diff` | `TEXT` | NO | `` | NO | - | - |
| `signed_hash` | `VARCHAR(64)` | NO | `` | NO | - | - |
| `signed_at` | `DATETIME` | YES | `-` | NO | - | - |
| `reviewer_id` | `INTEGER` | YES | `-` | NO | `users.id` / NO ACTION | - |
| `created_at` | `DATETIME` | NO | `<function utcnow at 0x1097d2520>` | NO | - | - |

## `tester_unavailability`

| Kolom | Tipe | Null | Default | PK | FK / On Delete | Index |
|---|---|---|---|---|---|---|
| `id` | `INTEGER` | NO | `-` | YES | - | - |
| `user_id` | `INTEGER` | NO | `-` | NO | `users.id` / CASCADE | ix_tester_unavailability_user_range, ix_tester_unavailability_user_id |
| `start_date` | `DATE` | NO | `-` | NO | - | ix_tester_unavailability_user_range |
| `end_date` | `DATE` | NO | `-` | NO | - | ix_tester_unavailability_user_range |
| `period_type` | `VARCHAR(24)` | NO | `other` | NO | - | - |
| `reason` | `TEXT` | NO | `` | NO | - | - |
| `created_by_id` | `INTEGER` | YES | `-` | NO | `users.id` / NO ACTION | - |
| `created_at` | `DATETIME` | NO | `<function utcnow at 0x10947c4a0>` | NO | - | - |
| `updated_at` | `DATETIME` | NO | `<function utcnow at 0x10947c540>` | NO | - | - |

## `user_skills`

| Kolom | Tipe | Null | Default | PK | FK / On Delete | Index |
|---|---|---|---|---|---|---|
| `id` | `INTEGER` | NO | `-` | YES | - | - |
| `user_id` | `INTEGER` | NO | `-` | NO | `users.id` / CASCADE | ix_user_skills_user_id |
| `skill_id` | `INTEGER` | NO | `-` | NO | `skills.id` / CASCADE | ix_user_skills_skill_id |
| `proficiency` | `VARCHAR(20)` | NO | `intermediate` | NO | - | - |
| `created_at` | `DATETIME` | NO | `<function utcnow at 0x1095ad440>` | NO | - | - |

Unique constraints: user_id, skill_id

## `approval_delegations`

| Kolom | Tipe | Null | Default | PK | FK / On Delete | Index |
|---|---|---|---|---|---|---|
| `id` | `INTEGER` | NO | `-` | YES | - | - |
| `engagement_id` | `INTEGER` | NO | `-` | NO | `engagements.id` / CASCADE | ix_approval_delegations_engagement, ix_approval_delegations_engagement_id |
| `delegator_id` | `INTEGER` | NO | `-` | NO | `users.id` / NO ACTION | ix_approval_delegations_delegator_id |
| `delegatee_id` | `INTEGER` | NO | `-` | NO | `users.id` / NO ACTION | ix_approval_delegations_delegatee_id |
| `delegation_type` | `VARCHAR(32)` | NO | `-` | NO | - | - |
| `start_at` | `DATETIME` | NO | `-` | NO | - | - |
| `end_at` | `DATETIME` | YES | `-` | NO | - | - |
| `is_active` | `BOOLEAN` | NO | `True` | NO | - | - |
| `reason` | `TEXT` | NO | `` | NO | - | - |
| `created_by_id` | `INTEGER` | YES | `-` | NO | `users.id` / NO ACTION | - |
| `created_at` | `DATETIME` | NO | `<function utcnow at 0x1095d8cc0>` | NO | - | - |
| `updated_at` | `DATETIME` | NO | `<function utcnow at 0x1095d8d60>` | NO | - | - |

## `assignment_histories`

| Kolom | Tipe | Null | Default | PK | FK / On Delete | Index |
|---|---|---|---|---|---|---|
| `id` | `INTEGER` | NO | `-` | YES | - | - |
| `engagement_id` | `INTEGER` | NO | `-` | NO | `engagements.id` / CASCADE | ix_assignment_histories_engagement, ix_assignment_histories_engagement_id |
| `assignment_id` | `INTEGER` | NO | `-` | NO | - | ix_assignment_histories_assignment_id |
| `assignable_type` | `VARCHAR(24)` | NO | `-` | NO | - | - |
| `assignable_id` | `INTEGER` | NO | `-` | NO | - | - |
| `action` | `VARCHAR(32)` | NO | `-` | NO | - | - |
| `from_assignee_id` | `INTEGER` | YES | `-` | NO | `users.id` / NO ACTION | - |
| `to_assignee_id` | `INTEGER` | YES | `-` | NO | `users.id` / NO ACTION | - |
| `actor_id` | `INTEGER` | YES | `-` | NO | `users.id` / NO ACTION | - |
| `handover_note` | `TEXT` | NO | `` | NO | - | - |
| `created_at` | `DATETIME` | NO | `<function utcnow at 0x109a379c0>` | NO | - | ix_assignment_histories_engagement |

## `assignments`

| Kolom | Tipe | Null | Default | PK | FK / On Delete | Index |
|---|---|---|---|---|---|---|
| `id` | `INTEGER` | NO | `-` | YES | - | - |
| `engagement_id` | `INTEGER` | NO | `-` | NO | `engagements.id` / CASCADE | ix_assignments_engagement_id |
| `assignable_type` | `VARCHAR(24)` | NO | `-` | NO | - | ix_assignments_assignable |
| `assignable_id` | `INTEGER` | NO | `-` | NO | - | ix_assignments_assignable |
| `assignee_id` | `INTEGER` | NO | `-` | NO | `users.id` / NO ACTION | ix_assignments_assignee_id |
| `reviewer_id` | `INTEGER` | YES | `-` | NO | `users.id` / NO ACTION | - |
| `delegated_by_id` | `INTEGER` | YES | `-` | NO | `users.id` / NO ACTION | - |
| `status` | `VARCHAR(24)` | NO | `assigned` | NO | - | ix_assignments_status |
| `capacity_pct` | `INTEGER` | NO | `100` | NO | - | - |
| `due_date` | `DATE` | YES | `-` | NO | - | - |
| `handover_note` | `TEXT` | NO | `` | NO | - | - |
| `created_at` | `DATETIME` | NO | `<function utcnow at 0x109586840>` | NO | - | - |
| `updated_at` | `DATETIME` | NO | `<function utcnow at 0x1095868e0>` | NO | - | - |

## `auto_bot_notifications`

| Kolom | Tipe | Null | Default | PK | FK / On Delete | Index |
|---|---|---|---|---|---|---|
| `id` | `INTEGER` | NO | `-` | YES | - | - |
| `engagement_id` | `INTEGER` | NO | `-` | NO | `engagements.id` / CASCADE | ix_auto_bot_notifications_engagement_id |
| `channel` | `VARCHAR(64)` | NO | `-` | NO | - | ix_auto_bot_notifications_channel |
| `event_type` | `VARCHAR(32)` | NO | `-` | NO | - | - |
| `title` | `VARCHAR(200)` | NO | `-` | NO | - | - |
| `body` | `TEXT` | NO | `` | NO | - | - |
| `entity_type` | `VARCHAR(24)` | NO | `` | NO | - | - |
| `entity_id` | `INTEGER` | YES | `-` | NO | - | - |
| `delivered` | `BOOLEAN` | NO | `False` | NO | - | - |
| `delivered_at` | `DATETIME` | YES | `-` | NO | - | - |
| `created_at` | `DATETIME` | NO | `<function utcnow at 0x109955b20>` | NO | - | ix_auto_bot_notifications_created_at, ix_auto_bot_notifications_channel |

## `board_columns`

| Kolom | Tipe | Null | Default | PK | FK / On Delete | Index |
|---|---|---|---|---|---|---|
| `id` | `INTEGER` | NO | `-` | YES | - | - |
| `engagement_id` | `INTEGER` | NO | `-` | NO | `engagements.id` / CASCADE | ix_board_columns_engagement |
| `name` | `VARCHAR(64)` | NO | `-` | NO | - | - |
| `status` | `VARCHAR(16)` | NO | `-` | NO | - | - |
| `wip_limit` | `INTEGER` | NO | `0` | NO | - | - |
| `position` | `INTEGER` | NO | `0` | NO | - | - |
| `swimlane_role` | `VARCHAR(32)` | NO | `` | NO | - | - |
| `swimlane_asset` | `VARCHAR(200)` | NO | `` | NO | - | - |
| `created_at` | `DATETIME` | NO | `<function utcnow at 0x1098a4e00>` | NO | - | - |
| `updated_at` | `DATETIME` | NO | `<function utcnow at 0x1098a4ea0>` | NO | - | - |

## `change_requests`

| Kolom | Tipe | Null | Default | PK | FK / On Delete | Index |
|---|---|---|---|---|---|---|
| `id` | `INTEGER` | NO | `-` | YES | - | - |
| `engagement_id` | `INTEGER` | NO | `-` | NO | `engagements.id` / CASCADE | ix_change_requests_engagement_id, ix_change_requests_engagement_status |
| `title` | `VARCHAR(200)` | NO | `-` | NO | - | - |
| `description` | `TEXT` | NO | `` | NO | - | - |
| `scope_before` | `TEXT` | NO | `` | NO | - | - |
| `scope_after` | `TEXT` | NO | `` | NO | - | - |
| `roe_before` | `TEXT` | NO | `` | NO | - | - |
| `roe_after` | `TEXT` | NO | `` | NO | - | - |
| `reason` | `TEXT` | NO | `` | NO | - | - |
| `status` | `VARCHAR(16)` | NO | `proposed` | NO | - | ix_change_requests_status, ix_change_requests_engagement_status |
| `requested_by_id` | `INTEGER` | YES | `-` | NO | `users.id` / NO ACTION | - |
| `approved_by_id` | `INTEGER` | YES | `-` | NO | `users.id` / NO ACTION | - |
| `approved_at` | `DATETIME` | YES | `-` | NO | - | - |
| `rejection_reason` | `TEXT` | NO | `` | NO | - | - |
| `created_at` | `DATETIME` | NO | `<function utcnow at 0x109828040>` | NO | - | - |
| `updated_at` | `DATETIME` | NO | `<function utcnow at 0x1098280e0>` | NO | - | - |

## `channels`

| Kolom | Tipe | Null | Default | PK | FK / On Delete | Index |
|---|---|---|---|---|---|---|
| `id` | `INTEGER` | NO | `-` | YES | - | - |
| `engagement_id` | `INTEGER` | NO | `-` | NO | `engagements.id` / CASCADE | ix_channels_engagement_id |
| `name` | `VARCHAR(100)` | NO | `-` | NO | - | - |
| `type` | `VARCHAR(16)` | NO | `general` | NO | - | - |
| `created_by_id` | `INTEGER` | YES | `-` | NO | `users.id` / NO ACTION | - |
| `created_at` | `DATETIME` | NO | `<function utcnow at 0x1097fd760>` | NO | - | - |

## `client_portal_tokens`

| Kolom | Tipe | Null | Default | PK | FK / On Delete | Index |
|---|---|---|---|---|---|---|
| `id` | `INTEGER` | NO | `-` | YES | - | - |
| `engagement_id` | `INTEGER` | NO | `-` | NO | `engagements.id` / CASCADE | ix_client_portal_tokens_engagement_id |
| `token_hash` | `VARCHAR(64)` | NO | `-` | NO | - | - |
| `label` | `VARCHAR(120)` | NO | `` | NO | - | - |
| `kind` | `VARCHAR(16)` | NO | `viewer` | NO | - | - |
| `scope_findings` | `TEXT` | NO | `` | NO | - | - |
| `created_by_id` | `INTEGER` | YES | `-` | NO | `users.id` / NO ACTION | - |
| `created_at` | `DATETIME` | NO | `<function utcnow at 0x1094fb600>` | NO | - | - |
| `expires_at` | `DATETIME` | YES | `-` | NO | - | - |
| `revoked_at` | `DATETIME` | YES | `-` | NO | - | - |
| `last_used_at` | `DATETIME` | YES | `-` | NO | - | - |

Unique constraints: token_hash

## `comments`

| Kolom | Tipe | Null | Default | PK | FK / On Delete | Index |
|---|---|---|---|---|---|---|
| `id` | `INTEGER` | NO | `-` | YES | - | - |
| `engagement_id` | `INTEGER` | NO | `-` | NO | `engagements.id` / CASCADE | ix_comments_engagement_id |
| `entity_type` | `VARCHAR(24)` | NO | `-` | NO | - | ix_comments_entity |
| `entity_id` | `INTEGER` | NO | `-` | NO | - | ix_comments_entity |
| `parent_id` | `INTEGER` | YES | `-` | NO | `comments.id` / CASCADE | ix_comments_parent_id |
| `author_id` | `INTEGER` | YES | `-` | NO | `users.id` / NO ACTION | - |
| `body` | `TEXT` | NO | `-` | NO | - | - |
| `pinned` | `BOOLEAN` | NO | `False` | NO | - | - |
| `resolved` | `BOOLEAN` | NO | `False` | NO | - | - |
| `resolved_by_id` | `INTEGER` | YES | `-` | NO | `users.id` / NO ACTION | - |
| `edited_at` | `DATETIME` | YES | `-` | NO | - | - |
| `created_at` | `DATETIME` | NO | `<function utcnow at 0x109584ae0>` | NO | - | - |
| `updated_at` | `DATETIME` | NO | `<function utcnow at 0x109584b80>` | NO | - | - |

## `decision_logs`

| Kolom | Tipe | Null | Default | PK | FK / On Delete | Index |
|---|---|---|---|---|---|---|
| `id` | `INTEGER` | NO | `-` | YES | - | - |
| `engagement_id` | `INTEGER` | NO | `-` | NO | `engagements.id` / CASCADE | ix_decision_logs_engagement_id |
| `title` | `VARCHAR(200)` | NO | `-` | NO | - | - |
| `decision` | `TEXT` | NO | `-` | NO | - | - |
| `rationale` | `TEXT` | NO | `` | NO | - | - |
| `impact` | `TEXT` | NO | `` | NO | - | - |
| `status` | `VARCHAR(16)` | NO | `proposed` | NO | - | ix_decision_logs_status |
| `supersedes_id` | `INTEGER` | YES | `-` | NO | `decision_logs.id` / SET NULL | ix_decision_logs_supersedes_id |
| `created_by_id` | `INTEGER` | YES | `-` | NO | `users.id` / NO ACTION | - |
| `created_at` | `DATETIME` | NO | `<function utcnow at 0x1097d0ea0>` | NO | - | - |

## `engagement_members`

| Kolom | Tipe | Null | Default | PK | FK / On Delete | Index |
|---|---|---|---|---|---|---|
| `engagement_id` | `INTEGER` | NO | `-` | YES | `engagements.id` / CASCADE | - |
| `user_id` | `INTEGER` | NO | `-` | YES | `users.id` / CASCADE | - |
| `conflict_warning` | `BOOLEAN` | NO | `False` | NO | - | - |
| `conflict_override_reason` | `TEXT` | NO | `` | NO | - | - |
| `conflict_details` | `TEXT` | NO | `` | NO | - | - |
| `added_by_id` | `INTEGER` | YES | `-` | NO | `users.id` / NO ACTION | - |
| `added_at` | `DATETIME` | YES | `<function utcnow at 0x1094271a0>` | NO | - | - |

## `engagement_phase_gates`

| Kolom | Tipe | Null | Default | PK | FK / On Delete | Index |
|---|---|---|---|---|---|---|
| `id` | `INTEGER` | NO | `-` | YES | - | - |
| `engagement_id` | `INTEGER` | NO | `-` | NO | `engagements.id` / CASCADE | ix_engagement_phase_gates_engagement_id |
| `phase` | `VARCHAR(32)` | NO | `-` | NO | - | - |
| `status` | `VARCHAR(16)` | NO | `open` | NO | - | ix_engagement_phase_gates_status |
| `approved_by_id` | `INTEGER` | YES | `-` | NO | `users.id` / NO ACTION | - |
| `approved_at` | `DATETIME` | YES | `-` | NO | - | - |
| `block_reason` | `TEXT` | NO | `` | NO | - | - |
| `created_at` | `DATETIME` | NO | `<function utcnow at 0x1098a62a0>` | NO | - | - |
| `updated_at` | `DATETIME` | NO | `<function utcnow at 0x1098a6340>` | NO | - | - |

Unique constraints: engagement_id, phase

## `findings`

| Kolom | Tipe | Null | Default | PK | FK / On Delete | Index |
|---|---|---|---|---|---|---|
| `id` | `INTEGER` | NO | `-` | YES | - | - |
| `engagement_id` | `INTEGER` | NO | `-` | NO | `engagements.id` / CASCADE | ix_findings_engagement_id |
| `number` | `INTEGER` | NO | `-` | NO | - | - |
| `title` | `VARCHAR(200)` | NO | `-` | NO | - | - |
| `description` | `TEXT` | NO | `` | NO | - | - |
| `impact` | `TEXT` | NO | `` | NO | - | - |
| `recommendation` | `TEXT` | NO | `` | NO | - | - |
| `cvss_vector` | `VARCHAR(512)` | NO | `-` | NO | - | - |
| `cvss_version` | `VARCHAR(8)` | NO | `4.0` | NO | - | - |
| `cvss_score` | `FLOAT` | NO | `-` | NO | - | - |
| `severity` | `VARCHAR(12)` | NO | `-` | NO | - | ix_findings_severity |
| `cvss_legacy_vector` | `VARCHAR(512)` | YES | `-` | NO | - | - |
| `cvss_legacy_score` | `FLOAT` | YES | `-` | NO | - | - |
| `cvss_legacy_severity` | `VARCHAR(12)` | YES | `-` | NO | - | - |
| `cvss_legacy_version` | `VARCHAR(8)` | YES | `-` | NO | - | - |
| `status` | `VARCHAR(16)` | NO | `open` | NO | - | ix_findings_status |
| `retest_notes` | `TEXT` | NO | `` | NO | - | - |
| `review_status` | `VARCHAR(24)` | NO | `draft` | NO | - | ix_findings_review_status |
| `review_note` | `TEXT` | NO | `` | NO | - | - |
| `due_date` | `DATE` | YES | `-` | NO | - | - |
| `created_by_id` | `INTEGER` | YES | `-` | NO | `users.id` / NO ACTION | - |
| `created_at` | `DATETIME` | NO | `<function utcnow at 0x10947d9e0>` | NO | - | - |
| `updated_at` | `DATETIME` | NO | `<function utcnow at 0x10947da80>` | NO | - | - |
| `poc_steps` | `TEXT` | NO | `` | NO | - | - |
| `poc_request` | `TEXT` | NO | `` | NO | - | - |
| `poc_response` | `TEXT` | NO | `` | NO | - | - |
| `poc_screenshot` | `VARCHAR(500)` | NO | `` | NO | - | - |
| `poc_video` | `VARCHAR(500)` | NO | `` | NO | - | - |
| `cvss_custom_score` | `FLOAT` | YES | `-` | NO | - | - |
| `cvss_custom_note` | `VARCHAR(500)` | NO | `` | NO | - | - |
| `status_reason` | `TEXT` | NO | `` | NO | - | - |
| `risk_accepted_until` | `DATE` | YES | `-` | NO | - | - |

Unique constraints: engagement_id, number

## `kickoff_items`

| Kolom | Tipe | Null | Default | PK | FK / On Delete | Index |
|---|---|---|---|---|---|---|
| `id` | `INTEGER` | NO | `-` | YES | - | - |
| `engagement_id` | `INTEGER` | NO | `-` | NO | `engagements.id` / CASCADE | ix_kickoff_items_engagement_id |
| `item` | `VARCHAR(300)` | NO | `-` | NO | - | - |
| `owner_id` | `INTEGER` | YES | `-` | NO | `users.id` / NO ACTION | - |
| `due_date` | `DATE` | YES | `-` | NO | - | - |
| `status` | `VARCHAR(16)` | NO | `todo` | NO | - | ix_kickoff_items_status |
| `evidence_file` | `VARCHAR(255)` | NO | `` | NO | - | - |
| `version` | `INTEGER` | NO | `1` | NO | - | - |
| `created_at` | `DATETIME` | NO | `<function utcnow at 0x10977c0e0>` | NO | - | - |
| `updated_at` | `DATETIME` | NO | `<function utcnow at 0x10977c180>` | NO | - | - |

## `meeting_schedules`

| Kolom | Tipe | Null | Default | PK | FK / On Delete | Index |
|---|---|---|---|---|---|---|
| `id` | `INTEGER` | NO | `-` | YES | - | - |
| `engagement_id` | `INTEGER` | NO | `-` | NO | `engagements.id` / CASCADE | ix_meeting_schedules_engagement_id |
| `title` | `VARCHAR(200)` | NO | `-` | NO | - | - |
| `meeting_type` | `VARCHAR(32)` | NO | `-` | NO | - | ix_meeting_schedules_meeting_type |
| `schedule_cron` | `VARCHAR(100)` | NO | `` | NO | - | - |
| `next_meeting_date` | `DATE` | YES | `-` | NO | - | - |
| `is_active` | `BOOLEAN` | NO | `True` | NO | - | ix_meeting_schedules_is_active |
| `created_by_id` | `INTEGER` | YES | `-` | NO | `users.id` / NO ACTION | - |
| `created_at` | `DATETIME` | NO | `<function utcnow at 0x1097a5300>` | NO | - | - |
| `updated_at` | `DATETIME` | NO | `<function utcnow at 0x1097a53a0>` | NO | - | - |

## `milestones`

| Kolom | Tipe | Null | Default | PK | FK / On Delete | Index |
|---|---|---|---|---|---|---|
| `id` | `INTEGER` | NO | `-` | YES | - | - |
| `engagement_id` | `INTEGER` | NO | `-` | NO | `engagements.id` / CASCADE | ix_milestones_engagement_status, ix_milestones_engagement_id |
| `name` | `VARCHAR(200)` | NO | `-` | NO | - | - |
| `phase` | `VARCHAR(32)` | NO | `-` | NO | - | - |
| `start_date` | `DATE` | NO | `-` | NO | - | - |
| `end_date` | `DATE` | NO | `-` | NO | - | - |
| `status` | `VARCHAR(16)` | NO | `pending` | NO | - | ix_milestones_engagement_status, ix_milestones_status |
| `depends_on_id` | `INTEGER` | YES | `-` | NO | `milestones.id` / SET NULL | ix_milestones_depends_on_id |
| `owner_id` | `INTEGER` | YES | `-` | NO | `users.id` / NO ACTION | - |
| `gate_required` | `BOOLEAN` | NO | `True` | NO | - | - |
| `gate_approved` | `BOOLEAN` | NO | `False` | NO | - | - |
| `gate_approved_by_id` | `INTEGER` | YES | `-` | NO | `users.id` / NO ACTION | - |
| `gate_approved_at` | `DATETIME` | YES | `-` | NO | - | - |
| `description` | `TEXT` | NO | `` | NO | - | - |
| `created_at` | `DATETIME` | NO | `<function utcnow at 0x109882fc0>` | NO | - | - |
| `updated_at` | `DATETIME` | NO | `<function utcnow at 0x109883060>` | NO | - | - |

## `mom_templates`

| Kolom | Tipe | Null | Default | PK | FK / On Delete | Index |
|---|---|---|---|---|---|---|
| `id` | `INTEGER` | NO | `-` | YES | - | - |
| `engagement_id` | `INTEGER` | YES | `-` | NO | `engagements.id` / CASCADE | ix_mom_templates_engagement_id |
| `name` | `VARCHAR(200)` | NO | `-` | NO | - | - |
| `content` | `TEXT` | NO | `` | NO | - | - |
| `placeholders` | `TEXT` | NO | `` | NO | - | - |
| `version` | `INTEGER` | NO | `-` | NO | - | - |
| `status` | `VARCHAR(16)` | NO | `draft` | NO | - | ix_mom_templates_status |
| `created_by_id` | `INTEGER` | YES | `-` | NO | `users.id` / NO ACTION | - |
| `created_at` | `DATETIME` | NO | `<function utcnow at 0x10977fa60>` | NO | - | - |
| `updated_at` | `DATETIME` | NO | `<function utcnow at 0x10977fb00>` | NO | - | - |

Unique constraints: name, version

## `moms`

| Kolom | Tipe | Null | Default | PK | FK / On Delete | Index |
|---|---|---|---|---|---|---|
| `id` | `INTEGER` | NO | `-` | YES | - | - |
| `engagement_id` | `INTEGER` | NO | `-` | NO | `engagements.id` / CASCADE | ix_moms_engagement_id |
| `title` | `VARCHAR(200)` | NO | `-` | NO | - | - |
| `date` | `DATE` | NO | `-` | NO | - | - |
| `attendees` | `TEXT` | NO | `` | NO | - | - |
| `agenda` | `TEXT` | NO | `` | NO | - | - |
| `decisions` | `TEXT` | NO | `` | NO | - | - |
| `action_items` | `TEXT` | NO | `` | NO | - | - |
| `attachments` | `TEXT` | NO | `` | NO | - | - |
| `status` | `VARCHAR(16)` | NO | `draft` | NO | - | ix_moms_status |
| `version` | `INTEGER` | NO | `1` | NO | - | - |
| `created_by_id` | `INTEGER` | YES | `-` | NO | `users.id` / NO ACTION | - |
| `created_at` | `DATETIME` | NO | `<function utcnow at 0x10977d760>` | NO | - | - |
| `updated_at` | `DATETIME` | NO | `<function utcnow at 0x10977d800>` | NO | - | - |
| `published_at` | `DATETIME` | YES | `-` | NO | - | - |
| `pm_approved_by_id` | `INTEGER` | YES | `-` | NO | `users.id` / NO ACTION | - |
| `pm_approved_at` | `DATETIME` | YES | `-` | NO | - | - |
| `client_approved_by_id` | `INTEGER` | YES | `-` | NO | `users.id` / NO ACTION | - |
| `client_approved_at` | `DATETIME` | YES | `-` | NO | - | - |
| `signature_hash` | `VARCHAR(64)` | NO | `` | NO | - | - |

## `notes`

| Kolom | Tipe | Null | Default | PK | FK / On Delete | Index |
|---|---|---|---|---|---|---|
| `id` | `INTEGER` | NO | `-` | YES | - | - |
| `engagement_id` | `INTEGER` | NO | `-` | NO | `engagements.id` / CASCADE | ix_notes_engagement_id |
| `owner_id` | `INTEGER` | YES | `-` | NO | `users.id` / NO ACTION | - |
| `title` | `VARCHAR(200)` | NO | `-` | NO | - | - |
| `content` | `TEXT` | NO | `` | NO | - | - |
| `version` | `INTEGER` | NO | `1` | NO | - | - |
| `created_at` | `DATETIME` | NO | `<function utcnow at 0x1094da520>` | NO | - | - |
| `updated_at` | `DATETIME` | NO | `<function utcnow at 0x1094da5c0>` | NO | - | - |
| `updated_by_id` | `INTEGER` | YES | `-` | NO | `users.id` / NO ACTION | - |

## `notification_deliveries`

| Kolom | Tipe | Null | Default | PK | FK / On Delete | Index |
|---|---|---|---|---|---|---|
| `id` | `INTEGER` | NO | `-` | YES | - | - |
| `notification_id` | `INTEGER` | NO | `-` | NO | `notifications.id` / CASCADE | ix_notification_deliveries_notification_id, ix_notification_deliveries_notification |
| `user_id` | `INTEGER` | NO | `-` | NO | `users.id` / CASCADE | ix_notification_deliveries_user_id |
| `channel` | `VARCHAR(24)` | NO | `-` | NO | - | - |
| `target` | `VARCHAR(255)` | NO | `` | NO | - | - |
| `status` | `VARCHAR(16)` | NO | `sent` | NO | - | - |
| `reason` | `VARCHAR(64)` | NO | `` | NO | - | - |
| `provider` | `VARCHAR(64)` | NO | `` | NO | - | - |
| `attempts` | `INTEGER` | NO | `1` | NO | - | - |
| `last_error` | `TEXT` | NO | `` | NO | - | - |
| `sent_at` | `DATETIME` | YES | `-` | NO | - | - |
| `created_at` | `DATETIME` | NO | `<function utcnow at 0x10997a3e0>` | NO | - | - |
| `updated_at` | `DATETIME` | NO | `<function utcnow at 0x10997a480>` | NO | - | - |

## `notification_escalations`

| Kolom | Tipe | Null | Default | PK | FK / On Delete | Index |
|---|---|---|---|---|---|---|
| `id` | `INTEGER` | NO | `-` | YES | - | - |
| `notification_id` | `INTEGER` | NO | `-` | NO | `notifications.id` / CASCADE | ix_notification_escalations_notification, ix_notification_escalations_notification_id |
| `escalation_level` | `INTEGER` | NO | `0` | NO | - | - |
| `escalated_at` | `DATETIME` | YES | `-` | NO | - | - |
| `resolved_at` | `DATETIME` | YES | `-` | NO | - | - |
| `created_at` | `DATETIME` | NO | `<function utcnow at 0x109979300>` | NO | - | - |

## `oncall_shifts`

| Kolom | Tipe | Null | Default | PK | FK / On Delete | Index |
|---|---|---|---|---|---|---|
| `id` | `INTEGER` | NO | `-` | YES | - | - |
| `engagement_id` | `INTEGER` | NO | `-` | NO | `engagements.id` / CASCADE | ix_oncall_shifts_engagement_start, ix_oncall_shifts_engagement_id |
| `user_id` | `INTEGER` | NO | `-` | NO | `users.id` / NO ACTION | ix_oncall_shifts_user_id |
| `role_label` | `VARCHAR(64)` | NO | `` | NO | - | - |
| `start_at` | `DATETIME` | NO | `-` | NO | - | ix_oncall_shifts_engagement_start |
| `end_at` | `DATETIME` | YES | `-` | NO | - | - |
| `note` | `TEXT` | NO | `` | NO | - | - |
| `created_by_id` | `INTEGER` | YES | `-` | NO | `users.id` / NO ACTION | - |
| `created_at` | `DATETIME` | NO | `<function utcnow at 0x109a35e40>` | NO | - | - |
| `updated_at` | `DATETIME` | NO | `<function utcnow at 0x109a35ee0>` | NO | - | - |

## `published_reports`

| Kolom | Tipe | Null | Default | PK | FK / On Delete | Index |
|---|---|---|---|---|---|---|
| `id` | `INTEGER` | NO | `-` | YES | - | - |
| `engagement_id` | `INTEGER` | NO | `-` | NO | `engagements.id` / CASCADE | ix_published_reports_engagement_id |
| `kind` | `VARCHAR(24)` | NO | `-` | NO | - | - |
| `fingerprint` | `VARCHAR(64)` | NO | `-` | NO | - | - |
| `checksum_sha256` | `VARCHAR(64)` | NO | `-` | NO | - | - |
| `published_by_id` | `INTEGER` | YES | `-` | NO | `users.id` / NO ACTION | - |
| `published_at` | `DATETIME` | NO | `<function utcnow at 0x1094fa0c0>` | NO | - | - |

## `report_approvals`

| Kolom | Tipe | Null | Default | PK | FK / On Delete | Index |
|---|---|---|---|---|---|---|
| `id` | `INTEGER` | NO | `-` | YES | - | - |
| `engagement_id` | `INTEGER` | NO | `-` | NO | `engagements.id` / CASCADE | ix_report_approvals_engagement_id |
| `kind` | `VARCHAR(16)` | NO | `-` | NO | - | - |
| `approver_role` | `VARCHAR(16)` | NO | `-` | NO | - | - |
| `approved_by_id` | `INTEGER` | NO | `-` | NO | `users.id` / NO ACTION | - |
| `fingerprint` | `VARCHAR(64)` | NO | `-` | NO | - | - |
| `approved_at` | `DATETIME` | NO | `<function utcnow at 0x1094f8ea0>` | NO | - | - |

Unique constraints: engagement_id, kind, approver_role

## `report_sections`

| Kolom | Tipe | Null | Default | PK | FK / On Delete | Index |
|---|---|---|---|---|---|---|
| `id` | `INTEGER` | NO | `-` | YES | - | - |
| `report_id` | `INTEGER` | NO | `-` | NO | `engagements.id` / CASCADE | ix_report_sections_report_id |
| `section` | `VARCHAR(64)` | NO | `-` | NO | - | - |
| `body` | `TEXT` | NO | `` | NO | - | - |
| `version` | `INTEGER` | NO | `1` | NO | - | - |
| `status` | `VARCHAR(16)` | NO | `draft` | NO | - | ix_report_sections_status |
| `watermark` | `VARCHAR(64)` | NO | `` | NO | - | - |
| `approved` | `BOOLEAN` | NO | `False` | NO | - | - |
| `published_at` | `DATETIME` | YES | `-` | NO | - | - |
| `created_by_id` | `INTEGER` | YES | `-` | NO | `users.id` / NO ACTION | - |
| `updated_by_id` | `INTEGER` | YES | `-` | NO | `users.id` / NO ACTION | - |
| `created_at` | `DATETIME` | NO | `<function utcnow at 0x1097d3ce0>` | NO | - | - |
| `updated_at` | `DATETIME` | NO | `<function utcnow at 0x1097d3d80>` | NO | - | - |

## `report_share_links`

| Kolom | Tipe | Null | Default | PK | FK / On Delete | Index |
|---|---|---|---|---|---|---|
| `id` | `INTEGER` | NO | `-` | YES | - | - |
| `engagement_id` | `INTEGER` | NO | `-` | NO | `engagements.id` / CASCADE | ix_report_share_links_engagement_id, ix_report_share_links_engagement_kind |
| `report_kind` | `VARCHAR(16)` | NO | `-` | NO | - | ix_report_share_links_engagement_kind |
| `token` | `VARCHAR(64)` | NO | `-` | NO | - | ix_report_share_links_token |
| `access_code_hash` | `VARCHAR(128)` | NO | `-` | NO | - | - |
| `approval_fingerprint` | `VARCHAR(64)` | NO | `-` | NO | - | - |
| `expires_at` | `DATETIME` | NO | `-` | NO | - | - |
| `max_downloads` | `INTEGER` | NO | `1` | NO | - | - |
| `download_count` | `INTEGER` | NO | `0` | NO | - | - |
| `revoked_at` | `DATETIME` | YES | `-` | NO | - | - |
| `last_downloaded_at` | `DATETIME` | YES | `-` | NO | - | - |
| `created_by_id` | `INTEGER` | YES | `-` | NO | `users.id` / NO ACTION | - |
| `created_at` | `DATETIME` | NO | `<function utcnow at 0x109560860>` | NO | - | - |

## `review_checklists`

| Kolom | Tipe | Null | Default | PK | FK / On Delete | Index |
|---|---|---|---|---|---|---|
| `id` | `INTEGER` | NO | `-` | YES | - | - |
| `engagement_id` | `INTEGER` | NO | `-` | NO | `engagements.id` / CASCADE | ix_review_checklists_engagement_id |
| `entity_type` | `VARCHAR(24)` | NO | `-` | NO | - | ix_review_checklists_entity |
| `entity_id` | `INTEGER` | NO | `-` | NO | - | ix_review_checklists_entity_id, ix_review_checklists_entity |
| `checklist_type` | `VARCHAR(64)` | NO | `-` | NO | - | - |
| `item_name` | `VARCHAR(200)` | NO | `-` | NO | - | - |
| `is_required` | `BOOLEAN` | NO | `True` | NO | - | - |
| `is_passed` | `BOOLEAN` | NO | `False` | NO | - | - |
| `notes` | `TEXT` | NO | `` | NO | - | - |
| `checked_by_id` | `INTEGER` | YES | `-` | NO | `users.id` / NO ACTION | - |
| `checked_at` | `DATETIME` | YES | `-` | NO | - | - |
| `created_at` | `DATETIME` | NO | `<function utcnow at 0x10992aca0>` | NO | - | - |
| `updated_at` | `DATETIME` | NO | `<function utcnow at 0x10992ad40>` | NO | - | - |

## `review_queues`

| Kolom | Tipe | Null | Default | PK | FK / On Delete | Index |
|---|---|---|---|---|---|---|
| `id` | `INTEGER` | NO | `-` | YES | - | - |
| `engagement_id` | `INTEGER` | NO | `-` | NO | `engagements.id` / CASCADE | ix_review_queues_engagement_id |
| `entity_type` | `VARCHAR(24)` | NO | `-` | NO | - | ix_review_queues_entity |
| `entity_id` | `INTEGER` | NO | `-` | NO | - | ix_review_queues_entity, ix_review_queues_entity_id |
| `reviewer_id` | `INTEGER` | YES | `-` | NO | `users.id` / NO ACTION | - |
| `status` | `VARCHAR(16)` | NO | `pending` | NO | - | ix_review_queues_status |
| `priority` | `VARCHAR(16)` | NO | `medium` | NO | - | - |
| `age_days` | `INTEGER` | NO | `0` | NO | - | - |
| `review_round` | `INTEGER` | NO | `1` | NO | - | - |
| `created_at` | `DATETIME` | NO | `<function utcnow at 0x109907380>` | NO | - | - |
| `updated_at` | `DATETIME` | NO | `<function utcnow at 0x109907420>` | NO | - | - |

## `review_suggestions`

| Kolom | Tipe | Null | Default | PK | FK / On Delete | Index |
|---|---|---|---|---|---|---|
| `id` | `INTEGER` | NO | `-` | YES | - | - |
| `engagement_id` | `INTEGER` | NO | `-` | NO | `engagements.id` / CASCADE | ix_review_suggestions_engagement_id |
| `entity_type` | `VARCHAR(24)` | NO | `-` | NO | - | ix_review_suggestions_entity |
| `entity_id` | `INTEGER` | NO | `-` | NO | - | ix_review_suggestions_entity_id, ix_review_suggestions_entity |
| `field_name` | `VARCHAR(64)` | NO | `-` | NO | - | - |
| `original_text` | `TEXT` | NO | `` | NO | - | - |
| `suggested_text` | `TEXT` | NO | `` | NO | - | - |
| `diff_hunks` | `TEXT` | NO | `` | NO | - | - |
| `status` | `VARCHAR(16)` | NO | `pending` | NO | - | ix_review_suggestions_status |
| `suggested_by_id` | `INTEGER` | YES | `-` | NO | `users.id` / NO ACTION | - |
| `reviewed_by_id` | `INTEGER` | YES | `-` | NO | `users.id` / NO ACTION | - |
| `reviewed_at` | `DATETIME` | YES | `-` | NO | - | - |
| `review_note` | `TEXT` | NO | `` | NO | - | - |
| `created_at` | `DATETIME` | NO | `<function utcnow at 0x109928d60>` | NO | - | - |
| `updated_at` | `DATETIME` | NO | `<function utcnow at 0x109928e00>` | NO | - | - |

## `roe_rules`

| Kolom | Tipe | Null | Default | PK | FK / On Delete | Index |
|---|---|---|---|---|---|---|
| `id` | `INTEGER` | NO | `-` | YES | - | - |
| `engagement_id` | `INTEGER` | NO | `-` | NO | `engagements.id` / CASCADE | ix_roe_rules_engagement_id, ix_roe_rules_engagement |
| `active_hours` | `TEXT` | NO | `` | NO | - | - |
| `ip_allowlist` | `TEXT` | NO | `` | NO | - | - |
| `prohibited_targets` | `TEXT` | NO | `` | NO | - | - |
| `auto_enforcement` | `BOOLEAN` | NO | `False` | NO | - | - |
| `version` | `INTEGER` | NO | `1` | NO | - | - |
| `created_by_id` | `INTEGER` | YES | `-` | NO | `users.id` / NO ACTION | - |
| `created_at` | `DATETIME` | NO | `<function utcnow at 0x10984e980>` | NO | - | - |
| `updated_at` | `DATETIME` | NO | `<function utcnow at 0x10984ea20>` | NO | - | - |

## `scope_assets`

| Kolom | Tipe | Null | Default | PK | FK / On Delete | Index |
|---|---|---|---|---|---|---|
| `id` | `INTEGER` | NO | `-` | YES | - | - |
| `engagement_id` | `INTEGER` | NO | `-` | NO | `engagements.id` / CASCADE | ix_scope_assets_engagement_id, ix_scope_assets_engagement_in_scope |
| `asset_type` | `VARCHAR(16)` | NO | `-` | NO | - | - |
| `value` | `VARCHAR(512)` | NO | `-` | NO | - | - |
| `in_scope` | `BOOLEAN` | NO | `True` | NO | - | ix_scope_assets_engagement_in_scope |
| `notes` | `TEXT` | NO | `` | NO | - | - |
| `created_by_id` | `INTEGER` | YES | `-` | NO | `users.id` / NO ACTION | - |
| `created_at` | `DATETIME` | NO | `<function utcnow at 0x10982bba0>` | NO | - | - |
| `updated_at` | `DATETIME` | NO | `<function utcnow at 0x10982bc40>` | NO | - | - |

Unique constraints: engagement_id, asset_type, value

## `sla_policies`

| Kolom | Tipe | Null | Default | PK | FK / On Delete | Index |
|---|---|---|---|---|---|---|
| `id` | `INTEGER` | NO | `-` | YES | - | - |
| `engagement_id` | `INTEGER` | NO | `-` | NO | `engagements.id` / CASCADE | ix_sla_policies_engagement_id |
| `ticket_type` | `VARCHAR(24)` | NO | `-` | NO | - | - |
| `priority` | `VARCHAR(16)` | NO | `-` | NO | - | - |
| `response_hours` | `INTEGER` | NO | `24` | NO | - | - |
| `resolve_hours` | `INTEGER` | NO | `72` | NO | - | - |
| `breach_action` | `VARCHAR(16)` | NO | `notify` | NO | - | - |
| `escalate_to_role` | `VARCHAR(16)` | NO | `lead` | NO | - | - |
| `is_active` | `BOOLEAN` | NO | `True` | NO | - | - |
| `created_at` | `DATETIME` | NO | `<function utcnow at 0x1098dd260>` | NO | - | - |
| `updated_at` | `DATETIME` | NO | `<function utcnow at 0x1098dd300>` | NO | - | - |

Unique constraints: engagement_id, ticket_type, priority

## `stakeholders`

| Kolom | Tipe | Null | Default | PK | FK / On Delete | Index |
|---|---|---|---|---|---|---|
| `id` | `INTEGER` | NO | `-` | YES | - | - |
| `engagement_id` | `INTEGER` | NO | `-` | NO | `engagements.id` / CASCADE | ix_stakeholders_engagement_role, ix_stakeholders_engagement_id |
| `user_id` | `INTEGER` | YES | `-` | NO | `users.id` / NO ACTION | - |
| `name` | `VARCHAR(200)` | NO | `-` | NO | - | - |
| `role` | `VARCHAR(32)` | NO | `-` | NO | - | ix_stakeholders_engagement_role |
| `raci` | `VARCHAR(16)` | NO | `-` | NO | - | - |
| `email` | `VARCHAR(200)` | NO | `` | NO | - | - |
| `phone` | `VARCHAR(50)` | NO | `` | NO | - | - |
| `created_at` | `DATETIME` | NO | `<function utcnow at 0x109880040>` | NO | - | - |
| `updated_at` | `DATETIME` | NO | `<function utcnow at 0x1098800e0>` | NO | - | - |

## `substitutions`

| Kolom | Tipe | Null | Default | PK | FK / On Delete | Index |
|---|---|---|---|---|---|---|
| `id` | `INTEGER` | NO | `-` | YES | - | - |
| `engagement_id` | `INTEGER` | NO | `-` | NO | `engagements.id` / CASCADE | ix_substitutions_engagement, ix_substitutions_engagement_id |
| `original_owner_id` | `INTEGER` | NO | `-` | NO | `users.id` / NO ACTION | ix_substitutions_original_owner_id |
| `substitute_owner_id` | `INTEGER` | NO | `-` | NO | `users.id` / NO ACTION | ix_substitutions_substitute_owner_id |
| `assignable_type` | `VARCHAR(24)` | NO | `-` | NO | - | - |
| `assignable_id` | `INTEGER` | NO | `-` | NO | - | - |
| `reason` | `TEXT` | NO | `` | NO | - | - |
| `start_at` | `DATETIME` | NO | `-` | NO | - | - |
| `end_at` | `DATETIME` | YES | `-` | NO | - | - |
| `is_active` | `BOOLEAN` | NO | `True` | NO | - | - |
| `created_by_id` | `INTEGER` | YES | `-` | NO | `users.id` / NO ACTION | - |
| `created_at` | `DATETIME` | NO | `<function utcnow at 0x1095aeb60>` | NO | - | - |
| `updated_at` | `DATETIME` | NO | `<function utcnow at 0x1095aec00>` | NO | - | - |

## `ticket_templates`

| Kolom | Tipe | Null | Default | PK | FK / On Delete | Index |
|---|---|---|---|---|---|---|
| `id` | `INTEGER` | NO | `-` | YES | - | - |
| `engagement_id` | `INTEGER` | NO | `-` | NO | `engagements.id` / CASCADE | ix_ticket_templates_engagement_id |
| `name` | `VARCHAR(200)` | NO | `-` | NO | - | - |
| `description` | `TEXT` | NO | `` | NO | - | - |
| `type` | `VARCHAR(24)` | NO | `-` | NO | - | - |
| `priority` | `VARCHAR(16)` | NO | `-` | NO | - | - |
| `labels` | `VARCHAR(500)` | NO | `` | NO | - | - |
| `is_recurring` | `BOOLEAN` | NO | `False` | NO | - | - |
| `recurring_cron` | `VARCHAR(100)` | NO | `` | NO | - | - |
| `last_generated_at` | `DATETIME` | YES | `-` | NO | - | - |
| `status` | `VARCHAR(16)` | NO | `active` | NO | - | ix_ticket_templates_status |
| `created_by_id` | `INTEGER` | YES | `-` | NO | `users.id` / NO ACTION | - |
| `created_at` | `DATETIME` | NO | `<function utcnow at 0x1098dff60>` | NO | - | - |
| `updated_at` | `DATETIME` | NO | `<function utcnow at 0x109904040>` | NO | - | - |

## `ticket_workflows`

| Kolom | Tipe | Null | Default | PK | FK / On Delete | Index |
|---|---|---|---|---|---|---|
| `id` | `INTEGER` | NO | `-` | YES | - | - |
| `engagement_id` | `INTEGER` | NO | `-` | NO | `engagements.id` / CASCADE | ix_ticket_workflows_engagement_id |
| `from_status` | `VARCHAR(16)` | NO | `-` | NO | - | - |
| `to_status` | `VARCHAR(16)` | NO | `-` | NO | - | - |
| `allowed_roles` | `VARCHAR(100)` | NO | `` | NO | - | - |
| `required_fields` | `VARCHAR(200)` | NO | `` | NO | - | - |
| `condition_reason_required` | `BOOLEAN` | NO | `False` | NO | - | - |
| `status` | `VARCHAR(16)` | NO | `active` | NO | - | ix_ticket_workflows_status |
| `created_by_id` | `INTEGER` | YES | `-` | NO | `users.id` / NO ACTION | - |
| `created_at` | `DATETIME` | NO | `<function utcnow at 0x1098a7b00>` | NO | - | - |
| `updated_at` | `DATETIME` | NO | `<function utcnow at 0x1098a7ba0>` | NO | - | - |

Unique constraints: engagement_id, from_status, to_status

## `worklogs`

| Kolom | Tipe | Null | Default | PK | FK / On Delete | Index |
|---|---|---|---|---|---|---|
| `id` | `INTEGER` | NO | `-` | YES | - | - |
| `engagement_id` | `INTEGER` | NO | `-` | NO | `engagements.id` / CASCADE | ix_worklogs_engagement_id |
| `entity_type` | `VARCHAR(24)` | NO | `-` | NO | - | ix_worklogs_entity |
| `entity_id` | `INTEGER` | NO | `-` | NO | - | ix_worklogs_entity, ix_worklogs_entity_id |
| `user_id` | `INTEGER` | NO | `-` | NO | `users.id` / NO ACTION | ix_worklogs_user_id |
| `activity` | `VARCHAR(32)` | NO | `-` | NO | - | - |
| `description` | `TEXT` | NO | `` | NO | - | - |
| `started_at` | `DATETIME` | NO | `-` | NO | - | - |
| `stopped_at` | `DATETIME` | YES | `-` | NO | - | - |
| `duration_minutes` | `INTEGER` | NO | `0` | NO | - | - |
| `is_billable` | `BOOLEAN` | NO | `True` | NO | - | - |
| `created_at` | `DATETIME` | NO | `<function utcnow at 0x1099059e0>` | NO | - | - |
| `updated_at` | `DATETIME` | NO | `<function utcnow at 0x109905a80>` | NO | - | - |

## `assets`

| Kolom | Tipe | Null | Default | PK | FK / On Delete | Index |
|---|---|---|---|---|---|---|
| `id` | `INTEGER` | NO | `-` | YES | - | - |
| `engagement_id` | `INTEGER` | NO | `-` | NO | `engagements.id` / CASCADE | ix_assets_engagement_id, ix_assets_engagement_in_scope |
| `name` | `VARCHAR(200)` | NO | `-` | NO | - | - |
| `asset_type` | `VARCHAR(32)` | NO | `-` | NO | - | - |
| `value` | `VARCHAR(500)` | NO | `-` | NO | - | - |
| `in_scope` | `BOOLEAN` | NO | `True` | NO | - | ix_assets_engagement_in_scope |
| `owner_id` | `INTEGER` | YES | `-` | NO | `users.id` / NO ACTION | - |
| `environment` | `VARCHAR(32)` | NO | `` | NO | - | - |
| `criticality` | `VARCHAR(16)` | NO | `medium` | NO | - | - |
| `last_tested` | `DATE` | YES | `-` | NO | - | - |
| `linked_finding_id` | `INTEGER` | YES | `-` | NO | `findings.id` / SET NULL | - |
| `created_at` | `DATETIME` | NO | `<function utcnow at 0x10982a020>` | NO | - | - |
| `updated_at` | `DATETIME` | NO | `<function utcnow at 0x10982a0c0>` | NO | - | - |

## `chat_messages`

| Kolom | Tipe | Null | Default | PK | FK / On Delete | Index |
|---|---|---|---|---|---|---|
| `id` | `INTEGER` | NO | `-` | YES | - | - |
| `channel_id` | `INTEGER` | NO | `-` | NO | `channels.id` / CASCADE | ix_chat_messages_channel_id, ix_chat_channel_created |
| `author_id` | `INTEGER` | YES | `-` | NO | `users.id` / NO ACTION | - |
| `body` | `TEXT` | NO | `-` | NO | - | - |
| `entity_type` | `VARCHAR(24)` | NO | `` | NO | - | - |
| `entity_id` | `INTEGER` | YES | `-` | NO | - | - |
| `read_receipt` | `TEXT` | NO | `` | NO | - | - |
| `edited_at` | `DATETIME` | YES | `-` | NO | - | - |
| `created_at` | `DATETIME` | NO | `<function utcnow at 0x1097fe980>` | NO | - | ix_chat_messages_created_at, ix_chat_channel_created |

## `finding_acknowledgments`

| Kolom | Tipe | Null | Default | PK | FK / On Delete | Index |
|---|---|---|---|---|---|---|
| `id` | `INTEGER` | NO | `-` | YES | - | - |
| `finding_id` | `INTEGER` | NO | `-` | NO | `findings.id` / CASCADE | ix_finding_acknowledgments_finding_id |
| `portal_token_id` | `INTEGER` | YES | `-` | NO | `client_portal_tokens.id` / SET NULL | - |
| `decision` | `VARCHAR(16)` | NO | `-` | NO | - | - |
| `note` | `TEXT` | NO | `` | NO | - | - |
| `client_name` | `VARCHAR(120)` | NO | `` | NO | - | - |
| `valid_until` | `DATE` | YES | `-` | NO | - | - |
| `source_hash` | `VARCHAR(64)` | NO | `` | NO | - | - |
| `acknowledged_at` | `DATETIME` | NO | `<function utcnow at 0x109534cc0>` | NO | - | - |

## `finding_duplicates`

| Kolom | Tipe | Null | Default | PK | FK / On Delete | Index |
|---|---|---|---|---|---|---|
| `id` | `INTEGER` | NO | `-` | YES | - | - |
| `finding_id` | `INTEGER` | NO | `-` | NO | `findings.id` / CASCADE | ix_finding_duplicates_finding_id, ix_finding_duplicates_finding |
| `duplicate_of_id` | `INTEGER` | YES | `-` | NO | `findings.id` / SET NULL | ix_finding_duplicates_duplicate_of_id |
| `action` | `VARCHAR(16)` | NO | `-` | NO | - | - |
| `reason` | `TEXT` | NO | `` | NO | - | - |
| `merged_by_id` | `INTEGER` | YES | `-` | NO | `users.id` / NO ACTION | - |
| `merged_at` | `DATETIME` | YES | `-` | NO | - | - |
| `created_at` | `DATETIME` | NO | `<function utcnow at 0x1099b18a0>` | NO | - | - |

## `finding_relations`

| Kolom | Tipe | Null | Default | PK | FK / On Delete | Index |
|---|---|---|---|---|---|---|
| `id` | `INTEGER` | NO | `-` | YES | - | - |
| `engagement_id` | `INTEGER` | NO | `-` | NO | `engagements.id` / CASCADE | ix_finding_relations_engagement_id |
| `source_finding_id` | `INTEGER` | NO | `-` | NO | `findings.id` / CASCADE | ix_finding_relations_source, ix_finding_relations_source_finding_id |
| `target_finding_id` | `INTEGER` | NO | `-` | NO | `findings.id` / CASCADE | ix_finding_relations_target, ix_finding_relations_target_finding_id |
| `relation_type` | `VARCHAR(32)` | NO | `-` | NO | - | - |
| `description` | `TEXT` | NO | `` | NO | - | - |
| `created_at` | `DATETIME` | NO | `<function utcnow at 0x1099b3060>` | NO | - | - |

## `finding_target_assets`

| Kolom | Tipe | Null | Default | PK | FK / On Delete | Index |
|---|---|---|---|---|---|---|
| `id` | `INTEGER` | NO | `-` | YES | - | - |
| `finding_id` | `INTEGER` | NO | `-` | NO | `findings.id` / CASCADE | ix_finding_target_assets_finding_id |
| `scope_asset_id` | `INTEGER` | NO | `-` | NO | `scope_assets.id` / RESTRICT | ix_finding_target_assets_scope_asset_id |
| `created_by_id` | `INTEGER` | YES | `-` | NO | `users.id` / NO ACTION | - |
| `created_at` | `DATETIME` | NO | `<function utcnow at 0x10984d300>` | NO | - | - |

Unique constraints: finding_id

## `note_versions`

| Kolom | Tipe | Null | Default | PK | FK / On Delete | Index |
|---|---|---|---|---|---|---|
| `id` | `INTEGER` | NO | `-` | YES | - | - |
| `note_id` | `INTEGER` | NO | `-` | NO | `notes.id` / CASCADE | ix_note_versions_note_id |
| `version` | `INTEGER` | NO | `-` | NO | - | - |
| `content` | `TEXT` | NO | `` | NO | - | - |
| `edited_by_id` | `INTEGER` | YES | `-` | NO | `users.id` / NO ACTION | - |
| `created_at` | `DATETIME` | NO | `<function utcnow at 0x1094dbce0>` | NO | - | - |

Unique constraints: note_id, version

## `retests`

| Kolom | Tipe | Null | Default | PK | FK / On Delete | Index |
|---|---|---|---|---|---|---|
| `id` | `INTEGER` | NO | `-` | YES | - | - |
| `finding_id` | `INTEGER` | NO | `-` | NO | `findings.id` / CASCADE | ix_retests_finding_id |
| `round_no` | `INTEGER` | NO | `-` | NO | - | - |
| `result` | `VARCHAR(16)` | NO | `-` | NO | - | - |
| `tested_at` | `DATE` | NO | `-` | NO | - | - |
| `planned_at` | `DATE` | YES | `-` | NO | - | - |
| `checklist` | `TEXT` | NO | `` | NO | - | - |
| `notes` | `TEXT` | NO | `` | NO | - | - |
| `tester_id` | `INTEGER` | YES | `-` | NO | `users.id` / NO ACTION | - |
| `created_at` | `DATETIME` | NO | `<function utcnow at 0x1094a99e0>` | NO | - | - |

Unique constraints: finding_id, round_no

## `severity_overrides`

| Kolom | Tipe | Null | Default | PK | FK / On Delete | Index |
|---|---|---|---|---|---|---|
| `id` | `INTEGER` | NO | `-` | YES | - | - |
| `finding_id` | `INTEGER` | NO | `-` | NO | `findings.id` / CASCADE | ix_severity_overrides_finding, ix_severity_overrides_finding_id |
| `original_severity` | `VARCHAR(12)` | NO | `-` | NO | - | - |
| `overridden_severity` | `VARCHAR(12)` | NO | `-` | NO | - | - |
| `reason` | `TEXT` | NO | `` | NO | - | - |
| `override_by_id` | `INTEGER` | YES | `-` | NO | `users.id` / NO ACTION | - |
| `override_at` | `DATETIME` | YES | `-` | NO | - | - |
| `expiry_at` | `DATETIME` | YES | `-` | NO | - | - |
| `status` | `VARCHAR(16)` | NO | `pending` | NO | - | - |
| `approved_by_id` | `INTEGER` | YES | `-` | NO | `users.id` / NO ACTION | - |
| `approved_at` | `DATETIME` | YES | `-` | NO | - | - |
| `review_note` | `TEXT` | NO | `` | NO | - | - |
| `created_at` | `DATETIME` | NO | `<function utcnow at 0x10997be20>` | NO | - | - |

## `tickets`

| Kolom | Tipe | Null | Default | PK | FK / On Delete | Index |
|---|---|---|---|---|---|---|
| `id` | `INTEGER` | NO | `-` | YES | - | - |
| `engagement_id` | `INTEGER` | NO | `-` | NO | `engagements.id` / CASCADE | ix_tickets_engagement_id |
| `number` | `INTEGER` | NO | `-` | NO | - | - |
| `title` | `VARCHAR(200)` | NO | `-` | NO | - | - |
| `description` | `TEXT` | NO | `` | NO | - | - |
| `type` | `VARCHAR(24)` | NO | `task` | NO | - | - |
| `priority` | `VARCHAR(16)` | NO | `medium` | NO | - | ix_tickets_priority |
| `status` | `VARCHAR(16)` | NO | `todo` | NO | - | ix_tickets_status |
| `reporter_id` | `INTEGER` | YES | `-` | NO | `users.id` / NO ACTION | - |
| `assignee_id` | `INTEGER` | YES | `-` | NO | `users.id` / NO ACTION | ix_tickets_assignee_id |
| `finding_id` | `INTEGER` | YES | `-` | NO | `findings.id` / SET NULL | - |
| `due_date` | `DATE` | YES | `-` | NO | - | - |
| `labels` | `VARCHAR(500)` | NO | `` | NO | - | - |
| `linked_mom_id` | `INTEGER` | YES | `-` | NO | `moms.id` / SET NULL | ix_tickets_linked_mom_id |
| `created_at` | `DATETIME` | NO | `<function utcnow at 0x1095623e0>` | NO | - | - |
| `updated_at` | `DATETIME` | NO | `<function utcnow at 0x109562480>` | NO | - | - |
| `closed_at` | `DATETIME` | YES | `-` | NO | - | - |

Unique constraints: engagement_id, number

## `action_items`

| Kolom | Tipe | Null | Default | PK | FK / On Delete | Index |
|---|---|---|---|---|---|---|
| `id` | `INTEGER` | NO | `-` | YES | - | - |
| `mom_id` | `INTEGER` | YES | `-` | NO | `moms.id` / CASCADE | ix_action_items_mom_id |
| `ticket_id` | `INTEGER` | YES | `-` | NO | `tickets.id` / SET NULL | ix_action_items_ticket_id |
| `engagement_id` | `INTEGER` | NO | `-` | NO | `engagements.id` / CASCADE | ix_action_items_engagement_id |
| `title` | `VARCHAR(200)` | NO | `-` | NO | - | - |
| `description` | `TEXT` | NO | `` | NO | - | - |
| `assignee_id` | `INTEGER` | YES | `-` | NO | `users.id` / NO ACTION | - |
| `due` | `DATE` | YES | `-` | NO | - | - |
| `priority` | `VARCHAR(16)` | NO | `medium` | NO | - | - |
| `status` | `VARCHAR(16)` | NO | `open` | NO | - | ix_action_items_status |
| `created_by_id` | `INTEGER` | YES | `-` | NO | `users.id` / NO ACTION | - |
| `created_at` | `DATETIME` | NO | `<function utcnow at 0x1097a6de0>` | NO | - | - |
| `updated_at` | `DATETIME` | NO | `<function utcnow at 0x1097a6e80>` | NO | - | - |

## `client_submissions`

| Kolom | Tipe | Null | Default | PK | FK / On Delete | Index |
|---|---|---|---|---|---|---|
| `id` | `INTEGER` | NO | `-` | YES | - | - |
| `engagement_id` | `INTEGER` | NO | `-` | NO | `engagements.id` / CASCADE | ix_client_submissions_engagement_id |
| `portal_token_id` | `INTEGER` | YES | `-` | NO | `client_portal_tokens.id` / SET NULL | - |
| `title` | `VARCHAR(200)` | NO | `-` | NO | - | - |
| `body` | `TEXT` | NO | `` | NO | - | - |
| `kind` | `VARCHAR(24)` | NO | `question` | NO | - | - |
| `status` | `VARCHAR(16)` | NO | `open` | NO | - | ix_client_submissions_status |
| `ticket_id` | `INTEGER` | YES | `-` | NO | `tickets.id` / SET NULL | - |
| `created_at` | `DATETIME` | NO | `<function utcnow at 0x109536020>` | NO | - | - |

## `evidence`

| Kolom | Tipe | Null | Default | PK | FK / On Delete | Index |
|---|---|---|---|---|---|---|
| `id` | `INTEGER` | NO | `-` | YES | - | - |
| `finding_id` | `INTEGER` | NO | `-` | NO | `findings.id` / CASCADE | ix_evidence_finding_id |
| `retest_id` | `INTEGER` | YES | `-` | NO | `retests.id` / CASCADE | ix_evidence_retest_id |
| `filename` | `VARCHAR(255)` | NO | `-` | NO | - | - |
| `stored_name` | `VARCHAR(64)` | NO | `-` | NO | - | - |
| `content_type` | `VARCHAR(64)` | NO | `-` | NO | - | - |
| `size` | `INTEGER` | NO | `-` | NO | - | - |
| `data` | `BLOB` | YES | `-` | NO | - | - |
| `uploaded_by_id` | `INTEGER` | YES | `-` | NO | `users.id` / NO ACTION | - |
| `uploaded_at` | `DATETIME` | NO | `<function utcnow at 0x1094a8400>` | NO | - | - |

## `regression_checks`

| Kolom | Tipe | Null | Default | PK | FK / On Delete | Index |
|---|---|---|---|---|---|---|
| `id` | `INTEGER` | NO | `-` | YES | - | - |
| `finding_id` | `INTEGER` | NO | `-` | NO | `findings.id` / CASCADE | ix_regression_checks_finding_id |
| `retest_round_id` | `INTEGER` | NO | `-` | NO | `retests.id` / CASCADE | ix_regression_checks_retest_round_id |
| `round_no` | `INTEGER` | NO | `-` | NO | - | - |
| `status` | `VARCHAR(16)` | NO | `-` | NO | - | - |
| `tested_at` | `DATETIME` | NO | `-` | NO | - | - |
| `tester_id` | `INTEGER` | YES | `-` | NO | `users.id` / NO ACTION | - |
| `notes` | `TEXT` | NO | `` | NO | - | - |
| `created_at` | `DATETIME` | NO | `<function utcnow at 0x109a34680>` | NO | - | - |

## `remediation_tickets`

| Kolom | Tipe | Null | Default | PK | FK / On Delete | Index |
|---|---|---|---|---|---|---|
| `id` | `INTEGER` | NO | `-` | YES | - | - |
| `engagement_id` | `INTEGER` | NO | `-` | NO | `engagements.id` / CASCADE | ix_remediation_tickets_engagement_id |
| `finding_id` | `INTEGER` | NO | `-` | NO | `findings.id` / CASCADE | ix_remediation_tickets_finding_id |
| `ticket_id` | `INTEGER` | YES | `-` | NO | `tickets.id` / SET NULL | ix_remediation_tickets_ticket_id |
| `title` | `VARCHAR(200)` | NO | `-` | NO | - | - |
| `description` | `TEXT` | NO | `` | NO | - | - |
| `status` | `VARCHAR(16)` | NO | `-` | NO | - | ix_remediation_tickets_status |
| `assignee_id` | `INTEGER` | YES | `-` | NO | `users.id` / NO ACTION | - |
| `due_date` | `DATE` | YES | `-` | NO | - | - |
| `created_at` | `DATETIME` | NO | `<function utcnow at 0x1099d3420>` | NO | - | - |
| `updated_at` | `DATETIME` | NO | `<function utcnow at 0x1099d34c0>` | NO | - | - |

## `ticket_slas`

| Kolom | Tipe | Null | Default | PK | FK / On Delete | Index |
|---|---|---|---|---|---|---|
| `id` | `INTEGER` | NO | `-` | YES | - | - |
| `ticket_id` | `INTEGER` | NO | `-` | NO | `tickets.id` / CASCADE | ix_ticket_slas_ticket_id |
| `response_due_at` | `DATETIME` | YES | `-` | NO | - | - |
| `resolve_due_at` | `DATETIME` | YES | `-` | NO | - | - |
| `first_responded_at` | `DATETIME` | YES | `-` | NO | - | - |
| `resolved_at` | `DATETIME` | YES | `-` | NO | - | - |
| `response_breached` | `BOOLEAN` | NO | `False` | NO | - | - |
| `resolve_breached` | `BOOLEAN` | NO | `False` | NO | - | - |
| `escalated_at` | `DATETIME` | YES | `-` | NO | - | - |
| `escalation_count` | `INTEGER` | NO | `0` | NO | - | - |
| `created_at` | `DATETIME` | NO | `<function utcnow at 0x1098de840>` | NO | - | - |
| `updated_at` | `DATETIME` | NO | `<function utcnow at 0x1098de8e0>` | NO | - | - |

Unique constraints: ticket_id

## `evidence_vaults`

| Kolom | Tipe | Null | Default | PK | FK / On Delete | Index |
|---|---|---|---|---|---|---|
| `id` | `INTEGER` | NO | `-` | YES | - | - |
| `evidence_id` | `INTEGER` | NO | `-` | NO | `evidence.id` / CASCADE | ix_evidence_vaults_evidence_id, ix_evidence_vaults_evidence |
| `checksum_sha256` | `VARCHAR(64)` | NO | `` | NO | - | - |
| `thumbnail_path` | `VARCHAR(500)` | NO | `` | NO | - | - |
| `preview_path` | `VARCHAR(500)` | NO | `` | NO | - | - |
| `virus_scan_result` | `VARCHAR(32)` | NO | `` | NO | - | - |
| `virus_scan_at` | `DATETIME` | YES | `-` | NO | - | - |
| `version` | `INTEGER` | NO | `1` | NO | - | - |
| `retention_days` | `INTEGER` | NO | `90` | NO | - | - |
| `download_count` | `INTEGER` | NO | `0` | NO | - | - |
| `last_downloaded_at` | `DATETIME` | YES | `-` | NO | - | - |
| `created_at` | `DATETIME` | NO | `<function utcnow at 0x1099d0680>` | NO | - | - |
| `updated_at` | `DATETIME` | NO | `<function utcnow at 0x1099d0720>` | NO | - | - |

## `fix_verification_matrix`

| Kolom | Tipe | Null | Default | PK | FK / On Delete | Index |
|---|---|---|---|---|---|---|
| `id` | `INTEGER` | NO | `-` | YES | - | - |
| `engagement_id` | `INTEGER` | NO | `-` | NO | `engagements.id` / CASCADE | ix_fix_verification_matrix_engagement_id |
| `finding_id` | `INTEGER` | NO | `-` | NO | `findings.id` / CASCADE | ix_fix_verification_matrix_finding_id |
| `round_no` | `INTEGER` | NO | `-` | NO | - | - |
| `status` | `VARCHAR(16)` | NO | `-` | NO | - | ix_fix_verification_matrix_status |
| `verdict` | `VARCHAR(16)` | YES | `-` | NO | - | - |
| `reason` | `TEXT` | NO | `` | NO | - | - |
| `evidence_id` | `INTEGER` | YES | `-` | NO | `evidence.id` / SET NULL | - |
| `verified_by_id` | `INTEGER` | YES | `-` | NO | `users.id` / NO ACTION | - |
| `verified_at` | `DATETIME` | YES | `-` | NO | - | - |
| `notes` | `TEXT` | NO | `` | NO | - | - |
| `created_at` | `DATETIME` | NO | `<function utcnow at 0x1099fe840>` | NO | - | - |
| `updated_at` | `DATETIME` | NO | `<function utcnow at 0x1099fe8e0>` | NO | - | - |

## `remediation_rounds`

| Kolom | Tipe | Null | Default | PK | FK / On Delete | Index |
|---|---|---|---|---|---|---|
| `id` | `INTEGER` | NO | `-` | YES | - | - |
| `remediation_ticket_id` | `INTEGER` | NO | `-` | NO | `remediation_tickets.id` / CASCADE | - |
| `round_no` | `INTEGER` | NO | `-` | NO | - | - |
| `status` | `VARCHAR(16)` | NO | `-` | NO | - | - |
| `tester_id` | `INTEGER` | YES | `-` | NO | `users.id` / NO ACTION | - |
| `scheduled_at` | `DATETIME` | YES | `-` | NO | - | - |
| `tested_at` | `DATETIME` | YES | `-` | NO | - | - |
| `notes` | `TEXT` | NO | `` | NO | - | - |
| `created_at` | `DATETIME` | NO | `<function utcnow at 0x1099fd080>` | NO | - | - |
| `updated_at` | `DATETIME` | NO | `<function utcnow at 0x1099fd120>` | NO | - | - |

## `evidence_vault_logs`

| Kolom | Tipe | Null | Default | PK | FK / On Delete | Index |
|---|---|---|---|---|---|---|
| `id` | `INTEGER` | NO | `-` | YES | - | - |
| `vault_id` | `INTEGER` | NO | `-` | NO | `evidence_vaults.id` / CASCADE | ix_evidence_vault_logs_vault_id |
| `evidence_id` | `INTEGER` | NO | `-` | NO | - | ix_evidence_vault_logs_evidence_id |
| `action` | `VARCHAR(32)` | NO | `-` | NO | - | - |
| `actor_id` | `INTEGER` | YES | `-` | NO | `users.id` / NO ACTION | - |
| `detail` | `VARCHAR(500)` | NO | `` | NO | - | - |
| `created_at` | `DATETIME` | NO | `<function utcnow at 0x1099d1e40>` | NO | - | - |
