# Kamus Data SCOPELINE

Di-generate dari metadata SQLAlchemy. Tipe mengikuti model; constraint
dan index mengikuti migrasi/model aktual.

## `audit_log`

| Kolom | Tipe | Null | Default | PK | FK / On Delete | Index |
|---|---|---|---|---|---|---|
| `id` | `INTEGER` | NO | `-` | YES | - | - |
| `created_at` | `DATETIME` | NO | `<function utcnow at 0x111b7ca40>` | NO | - | ix_audit_log_created_at |
| `user_id` | `INTEGER` | YES | `-` | NO | - | - |
| `username` | `VARCHAR(64)` | NO | `-` | NO | - | - |
| `action` | `VARCHAR(64)` | NO | `-` | NO | - | - |
| `entity` | `VARCHAR(32)` | NO | `` | NO | - | - |
| `entity_id` | `INTEGER` | YES | `-` | NO | - | - |
| `detail` | `VARCHAR(1000)` | NO | `` | NO | - | - |
| `prev_entry_hash` | `VARCHAR(64)` | YES | `-` | NO | - | - |
| `entry_hash` | `VARCHAR(64)` | YES | `-` | NO | - | - |

## `skills`

| Kolom | Tipe | Null | Default | PK | FK / On Delete | Index |
|---|---|---|---|---|---|---|
| `id` | `INTEGER` | NO | `-` | YES | - | - |
| `name` | `VARCHAR(100)` | NO | `-` | NO | - | ix_skills_name |
| `category` | `VARCHAR(50)` | NO | `` | NO | - | - |
| `description` | `TEXT` | NO | `` | NO | - | - |
| `created_at` | `DATETIME` | NO | `<function utcnow at 0x111c54ae0>` | NO | - | - |
| `updated_at` | `DATETIME` | NO | `<function utcnow at 0x111c54b80>` | NO | - | - |

## `tenants`

| Kolom | Tipe | Null | Default | PK | FK / On Delete | Index |
|---|---|---|---|---|---|---|
| `id` | `INTEGER` | NO | `-` | YES | - | - |
| `name` | `VARCHAR(200)` | NO | `-` | NO | - | - |
| `slug` | `VARCHAR(64)` | NO | `-` | NO | - | - |
| `is_active` | `BOOLEAN` | NO | `True` | NO | - | - |
| `created_at` | `DATETIME` | NO | `<function utcnow at 0x111e79620>` | NO | - | - |

Unique constraints: slug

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
| `created_at` | `DATETIME` | NO | `<function utcnow at 0x111ac77e0>` | NO | - | - |

## `api_tokens`

| Kolom | Tipe | Null | Default | PK | FK / On Delete | Index |
|---|---|---|---|---|---|---|
| `id` | `INTEGER` | NO | `-` | YES | - | - |
| `user_id` | `INTEGER` | NO | `-` | NO | `users.id` / CASCADE | ix_api_tokens_user_id |
| `token_hash` | `VARCHAR(64)` | NO | `-` | NO | - | - |
| `name` | `VARCHAR(120)` | NO | `` | NO | - | - |
| `scopes` | `VARCHAR(500)` | NO | `` | NO | - | - |
| `created_by_id` | `INTEGER` | YES | `-` | NO | `users.id` / NO ACTION | - |
| `created_at` | `DATETIME` | NO | `<function utcnow at 0x111e4c720>` | NO | - | - |
| `expires_at` | `DATETIME` | YES | `-` | NO | - | - |
| `revoked_at` | `DATETIME` | YES | `-` | NO | - | - |
| `last_used_at` | `DATETIME` | YES | `-` | NO | - | - |

Unique constraints: token_hash

## `backup_records`

| Kolom | Tipe | Null | Default | PK | FK / On Delete | Index |
|---|---|---|---|---|---|---|
| `id` | `INTEGER` | NO | `-` | YES | - | - |
| `kind` | `VARCHAR(24)` | NO | `snapshot` | NO | - | - |
| `path` | `VARCHAR(500)` | NO | `-` | NO | - | - |
| `checksum_sha256` | `VARCHAR(64)` | NO | `-` | NO | - | - |
| `size_bytes` | `INTEGER` | NO | `0` | NO | - | - |
| `created_by_id` | `INTEGER` | YES | `-` | NO | `users.id` / NO ACTION | - |
| `created_at` | `DATETIME` | NO | `<function utcnow at 0x111e7b380>` | NO | - | - |

## `direct_messages`

| Kolom | Tipe | Null | Default | PK | FK / On Delete | Index |
|---|---|---|---|---|---|---|
| `id` | `INTEGER` | NO | `-` | YES | - | - |
| `conversation_id` | `VARCHAR(100)` | NO | `-` | NO | - | ix_direct_messages_conversation_id, ix_direct_messages_conversation |
| `sender_id` | `INTEGER` | NO | `-` | NO | `users.id` / NO ACTION | ix_direct_messages_sender_id |
| `recipient_id` | `INTEGER` | NO | `-` | NO | `users.id` / NO ACTION | ix_direct_messages_recipient_id |
| `body` | `TEXT` | NO | `-` | NO | - | - |
| `read_at` | `DATETIME` | YES | `-` | NO | - | - |
| `created_at` | `DATETIME` | NO | `<function utcnow at 0x11207c2c0>` | NO | - | ix_direct_messages_conversation, ix_direct_messages_created_at |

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
| `tenant_id` | `INTEGER` | YES | `-` | NO | `tenants.id` / SET NULL | ix_engagements_tenant_id |
| `status` | `VARCHAR(16)` | NO | `draft` | NO | - | ix_engagements_status |
| `brand_name` | `VARCHAR(120)` | NO | `` | NO | - | - |
| `brand_color` | `VARCHAR(16)` | NO | `` | NO | - | - |
| `brand_logo` | `VARCHAR(500)` | NO | `` | NO | - | - |
| `classification` | `VARCHAR(16)` | NO | `confidential` | NO | - | - |
| `created_by_id` | `INTEGER` | YES | `-` | NO | `users.id` / NO ACTION | - |
| `created_at` | `DATETIME` | NO | `<function utcnow at 0x111aee7a0>` | NO | - | - |

## `feature_flags`

| Kolom | Tipe | Null | Default | PK | FK / On Delete | Index |
|---|---|---|---|---|---|---|
| `id` | `INTEGER` | NO | `-` | YES | - | - |
| `key` | `VARCHAR(64)` | NO | `-` | NO | - | - |
| `enabled` | `BOOLEAN` | NO | `False` | NO | - | - |
| `description` | `VARCHAR(500)` | NO | `` | NO | - | - |
| `updated_by_id` | `INTEGER` | YES | `-` | NO | `users.id` / NO ACTION | - |
| `updated_at` | `DATETIME` | NO | `<function utcnow at 0x111e7a520>` | NO | - | - |

Unique constraints: key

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
| `created_at` | `DATETIME` | YES | `<function utcnow at 0x111b4f600>` | NO | - | - |

## `note_templates`

| Kolom | Tipe | Null | Default | PK | FK / On Delete | Index |
|---|---|---|---|---|---|---|
| `id` | `INTEGER` | NO | `-` | YES | - | - |
| `name` | `VARCHAR(120)` | NO | `-` | NO | - | - |
| `content` | `TEXT` | NO | `` | NO | - | - |
| `is_default` | `BOOLEAN` | NO | `False` | NO | - | - |
| `updated_by_id` | `INTEGER` | YES | `-` | NO | `users.id` / NO ACTION | - |
| `created_at` | `DATETIME` | NO | `<function utcnow at 0x111b7dc60>` | NO | - | - |
| `updated_at` | `DATETIME` | NO | `<function utcnow at 0x111b7dd00>` | NO | - | - |

Unique constraints: name

## `notification_digests`

| Kolom | Tipe | Null | Default | PK | FK / On Delete | Index |
|---|---|---|---|---|---|---|
| `id` | `INTEGER` | NO | `-` | YES | - | - |
| `user_id` | `INTEGER` | NO | `-` | NO | `users.id` / CASCADE | ix_notification_digests_user_id, ix_notification_digests_user_date |
| `digest_type` | `VARCHAR(16)` | NO | `-` | NO | - | - |
| `digest_date` | `DATE` | NO | `-` | NO | - | ix_notification_digests_user_date |
| `notification_count` | `INTEGER` | NO | `0` | NO | - | - |
| `sent_at` | `DATETIME` | YES | `-` | NO | - | - |
| `created_at` | `DATETIME` | NO | `<function utcnow at 0x11207ff60>` | NO | - | - |

## `notification_preferences`

| Kolom | Tipe | Null | Default | PK | FK / On Delete | Index |
|---|---|---|---|---|---|---|
| `id` | `INTEGER` | NO | `-` | YES | - | - |
| `user_id` | `INTEGER` | NO | `-` | NO | `users.id` / CASCADE | ix_notification_preferences_user_id, ix_notification_preferences_user |
| `kind` | `VARCHAR(24)` | NO | `-` | NO | - | - |
| `channel` | `VARCHAR(24)` | NO | `in_app` | NO | - | - |
| `enabled` | `BOOLEAN` | NO | `True` | NO | - | - |
| `dnd_start` | `VARCHAR(5)` | NO | `` | NO | - | - |
| `dnd_end` | `VARCHAR(5)` | NO | `` | NO | - | - |
| `created_at` | `DATETIME` | NO | `<function utcnow at 0x11207eca0>` | NO | - | - |
| `updated_at` | `DATETIME` | NO | `<function utcnow at 0x11207ed40>` | NO | - | - |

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
| `created_at` | `DATETIME` | NO | `<function utcnow at 0x111dff1a0>` | NO | - | ix_notifications_created_at |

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
| `created_at` | `DATETIME` | NO | `<function utcnow at 0x111fa93a0>` | NO | - | - |
| `updated_at` | `DATETIME` | NO | `<function utcnow at 0x111fa9440>` | NO | - | - |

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
| `created_at` | `DATETIME` | NO | `<function utcnow at 0x111bd7ba0>` | NO | - | - |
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
| `created_at` | `DATETIME` | NO | `<function utcnow at 0x111ef63e0>` | NO | - | - |

## `tester_unavailability`

| Kolom | Tipe | Null | Default | PK | FK / On Delete | Index |
|---|---|---|---|---|---|---|
| `id` | `INTEGER` | NO | `-` | YES | - | - |
| `user_id` | `INTEGER` | NO | `-` | NO | `users.id` / CASCADE | ix_tester_unavailability_user_id, ix_tester_unavailability_user_range |
| `start_date` | `DATE` | NO | `-` | NO | - | ix_tester_unavailability_user_range |
| `end_date` | `DATE` | NO | `-` | NO | - | ix_tester_unavailability_user_range |
| `period_type` | `VARCHAR(24)` | NO | `other` | NO | - | - |
| `reason` | `TEXT` | NO | `` | NO | - | - |
| `created_by_id` | `INTEGER` | YES | `-` | NO | `users.id` / NO ACTION | - |
| `created_at` | `DATETIME` | NO | `<function utcnow at 0x111b24ae0>` | NO | - | - |
| `updated_at` | `DATETIME` | NO | `<function utcnow at 0x111b24b80>` | NO | - | - |

## `user_skills`

| Kolom | Tipe | Null | Default | PK | FK / On Delete | Index |
|---|---|---|---|---|---|---|
| `id` | `INTEGER` | NO | `-` | YES | - | - |
| `user_id` | `INTEGER` | NO | `-` | NO | `users.id` / CASCADE | ix_user_skills_user_id |
| `skill_id` | `INTEGER` | NO | `-` | NO | `skills.id` / CASCADE | ix_user_skills_skill_id |
| `proficiency` | `VARCHAR(20)` | NO | `intermediate` | NO | - | - |
| `created_at` | `DATETIME` | NO | `<function utcnow at 0x111c55bc0>` | NO | - | - |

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
| `created_at` | `DATETIME` | NO | `<function utcnow at 0x111dfd440>` | NO | - | - |
| `updated_at` | `DATETIME` | NO | `<function utcnow at 0x111dfd4e0>` | NO | - | - |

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
| `created_at` | `DATETIME` | NO | `<function utcnow at 0x11215b6a0>` | NO | - | ix_assignment_histories_engagement |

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
| `created_at` | `DATETIME` | NO | `<function utcnow at 0x111c36fc0>` | NO | - | - |
| `updated_at` | `DATETIME` | NO | `<function utcnow at 0x111c37060>` | NO | - | - |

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
| `created_at` | `DATETIME` | NO | `<function utcnow at 0x11207d800>` | NO | - | ix_auto_bot_notifications_created_at, ix_auto_bot_notifications_channel |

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
| `created_at` | `DATETIME` | NO | `<function utcnow at 0x111fccc20>` | NO | - | - |
| `updated_at` | `DATETIME` | NO | `<function utcnow at 0x111fcccc0>` | NO | - | - |

## `change_requests`

| Kolom | Tipe | Null | Default | PK | FK / On Delete | Index |
|---|---|---|---|---|---|---|
| `id` | `INTEGER` | NO | `-` | YES | - | - |
| `engagement_id` | `INTEGER` | NO | `-` | NO | `engagements.id` / CASCADE | ix_change_requests_engagement_status, ix_change_requests_engagement_id |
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
| `created_at` | `DATETIME` | NO | `<function utcnow at 0x111f2fe20>` | NO | - | - |
| `updated_at` | `DATETIME` | NO | `<function utcnow at 0x111f2fec0>` | NO | - | - |

## `channels`

| Kolom | Tipe | Null | Default | PK | FK / On Delete | Index |
|---|---|---|---|---|---|---|
| `id` | `INTEGER` | NO | `-` | YES | - | - |
| `engagement_id` | `INTEGER` | NO | `-` | NO | `engagements.id` / CASCADE | ix_channels_engagement_id |
| `name` | `VARCHAR(100)` | NO | `-` | NO | - | - |
| `type` | `VARCHAR(16)` | NO | `general` | NO | - | - |
| `created_by_id` | `INTEGER` | YES | `-` | NO | `users.id` / NO ACTION | - |
| `created_at` | `DATETIME` | NO | `<function utcnow at 0x111f2d580>` | NO | - | - |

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
| `created_at` | `DATETIME` | NO | `<function utcnow at 0x111ba3ce0>` | NO | - | - |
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
| `created_at` | `DATETIME` | NO | `<function utcnow at 0x111c35260>` | NO | - | - |
| `updated_at` | `DATETIME` | NO | `<function utcnow at 0x111c35300>` | NO | - | - |

## `contracts`

| Kolom | Tipe | Null | Default | PK | FK / On Delete | Index |
|---|---|---|---|---|---|---|
| `id` | `INTEGER` | NO | `-` | YES | - | - |
| `engagement_id` | `INTEGER` | NO | `-` | NO | `engagements.id` / CASCADE | ix_contracts_engagement_id |
| `client_name` | `VARCHAR(200)` | NO | `` | NO | - | - |
| `value` | `FLOAT` | NO | `0` | NO | - | - |
| `currency` | `VARCHAR(8)` | NO | `IDR` | NO | - | - |
| `billing_model` | `VARCHAR(24)` | NO | `fixed_price` | NO | - | - |
| `rate_card` | `FLOAT` | YES | `-` | NO | - | - |
| `start_date` | `DATE` | YES | `-` | NO | - | - |
| `end_date` | `DATE` | YES | `-` | NO | - | - |
| `status` | `VARCHAR(16)` | NO | `active` | NO | - | ix_contracts_status |
| `notes` | `TEXT` | NO | `` | NO | - | - |
| `created_by_id` | `INTEGER` | YES | `-` | NO | `users.id` / NO ACTION | - |
| `created_at` | `DATETIME` | NO | `<function utcnow at 0x111e4db20>` | NO | - | - |
| `updated_at` | `DATETIME` | NO | `<function utcnow at 0x111e4dbc0>` | NO | - | - |

## `dashboard_views`

| Kolom | Tipe | Null | Default | PK | FK / On Delete | Index |
|---|---|---|---|---|---|---|
| `id` | `INTEGER` | NO | `-` | YES | - | - |
| `user_id` | `INTEGER` | NO | `-` | NO | `users.id` / CASCADE | ix_dashboard_views_user_id |
| `engagement_id` | `INTEGER` | YES | `-` | NO | `engagements.id` / CASCADE | - |
| `name` | `VARCHAR(120)` | NO | `` | NO | - | - |
| `widgets` | `TEXT` | NO | `` | NO | - | - |
| `created_at` | `DATETIME` | NO | `<function utcnow at 0x111ea82c0>` | NO | - | - |
| `updated_at` | `DATETIME` | NO | `<function utcnow at 0x111ea8360>` | NO | - | - |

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
| `created_at` | `DATETIME` | NO | `<function utcnow at 0x111ef4d60>` | NO | - | - |

## `engagement_members`

| Kolom | Tipe | Null | Default | PK | FK / On Delete | Index |
|---|---|---|---|---|---|---|
| `engagement_id` | `INTEGER` | NO | `-` | YES | `engagements.id` / CASCADE | - |
| `user_id` | `INTEGER` | NO | `-` | YES | `users.id` / CASCADE | - |
| `conflict_warning` | `BOOLEAN` | NO | `False` | NO | - | - |
| `conflict_override_reason` | `TEXT` | NO | `` | NO | - | - |
| `conflict_details` | `TEXT` | NO | `` | NO | - | - |
| `added_by_id` | `INTEGER` | YES | `-` | NO | `users.id` / NO ACTION | - |
| `added_at` | `DATETIME` | YES | `<function utcnow at 0x111ac7420>` | NO | - | - |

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
| `created_at` | `DATETIME` | NO | `<function utcnow at 0x111fce020>` | NO | - | - |
| `updated_at` | `DATETIME` | NO | `<function utcnow at 0x111fce0c0>` | NO | - | - |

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
| `created_at` | `DATETIME` | NO | `<function utcnow at 0x111b26020>` | NO | - | - |
| `updated_at` | `DATETIME` | NO | `<function utcnow at 0x111b260c0>` | NO | - | - |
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
| `created_at` | `DATETIME` | NO | `<function utcnow at 0x111e20860>` | NO | - | - |
| `updated_at` | `DATETIME` | NO | `<function utcnow at 0x111e20900>` | NO | - | - |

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
| `created_at` | `DATETIME` | NO | `<function utcnow at 0x111ed51c0>` | NO | - | - |
| `updated_at` | `DATETIME` | NO | `<function utcnow at 0x111ed5260>` | NO | - | - |

## `milestones`

| Kolom | Tipe | Null | Default | PK | FK / On Delete | Index |
|---|---|---|---|---|---|---|
| `id` | `INTEGER` | NO | `-` | YES | - | - |
| `engagement_id` | `INTEGER` | NO | `-` | NO | `engagements.id` / CASCADE | ix_milestones_engagement_id, ix_milestones_engagement_status |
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
| `created_at` | `DATETIME` | NO | `<function utcnow at 0x111faade0>` | NO | - | - |
| `updated_at` | `DATETIME` | NO | `<function utcnow at 0x111faae80>` | NO | - | - |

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
| `created_at` | `DATETIME` | NO | `<function utcnow at 0x111eab920>` | NO | - | - |
| `updated_at` | `DATETIME` | NO | `<function utcnow at 0x111eab9c0>` | NO | - | - |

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
| `created_at` | `DATETIME` | NO | `<function utcnow at 0x111ea9580>` | NO | - | - |
| `updated_at` | `DATETIME` | NO | `<function utcnow at 0x111ea9620>` | NO | - | - |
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
| `created_at` | `DATETIME` | NO | `<function utcnow at 0x111b7ed40>` | NO | - | - |
| `updated_at` | `DATETIME` | NO | `<function utcnow at 0x111b7ede0>` | NO | - | - |
| `updated_by_id` | `INTEGER` | YES | `-` | NO | `users.id` / NO ACTION | - |

## `notification_deliveries`

| Kolom | Tipe | Null | Default | PK | FK / On Delete | Index |
|---|---|---|---|---|---|---|
| `id` | `INTEGER` | NO | `-` | YES | - | - |
| `notification_id` | `INTEGER` | NO | `-` | NO | `notifications.id` / CASCADE | ix_notification_deliveries_notification, ix_notification_deliveries_notification_id |
| `user_id` | `INTEGER` | NO | `-` | NO | `users.id` / CASCADE | ix_notification_deliveries_user_id |
| `channel` | `VARCHAR(24)` | NO | `-` | NO | - | - |
| `target` | `VARCHAR(255)` | NO | `` | NO | - | - |
| `status` | `VARCHAR(16)` | NO | `sent` | NO | - | - |
| `reason` | `VARCHAR(64)` | NO | `` | NO | - | - |
| `provider` | `VARCHAR(64)` | NO | `` | NO | - | - |
| `attempts` | `INTEGER` | NO | `1` | NO | - | - |
| `last_error` | `TEXT` | NO | `` | NO | - | - |
| `sent_at` | `DATETIME` | YES | `-` | NO | - | - |
| `created_at` | `DATETIME` | NO | `<function utcnow at 0x1120a60c0>` | NO | - | - |
| `updated_at` | `DATETIME` | NO | `<function utcnow at 0x1120a6160>` | NO | - | - |

## `notification_escalations`

| Kolom | Tipe | Null | Default | PK | FK / On Delete | Index |
|---|---|---|---|---|---|---|
| `id` | `INTEGER` | NO | `-` | YES | - | - |
| `notification_id` | `INTEGER` | NO | `-` | NO | `notifications.id` / CASCADE | ix_notification_escalations_notification_id, ix_notification_escalations_notification |
| `escalation_level` | `INTEGER` | NO | `0` | NO | - | - |
| `escalated_at` | `DATETIME` | YES | `-` | NO | - | - |
| `resolved_at` | `DATETIME` | YES | `-` | NO | - | - |
| `created_at` | `DATETIME` | NO | `<function utcnow at 0x1120a4fe0>` | NO | - | - |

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
| `created_at` | `DATETIME` | NO | `<function utcnow at 0x112159b20>` | NO | - | - |
| `updated_at` | `DATETIME` | NO | `<function utcnow at 0x112159bc0>` | NO | - | - |

## `published_reports`

| Kolom | Tipe | Null | Default | PK | FK / On Delete | Index |
|---|---|---|---|---|---|---|
| `id` | `INTEGER` | NO | `-` | YES | - | - |
| `engagement_id` | `INTEGER` | NO | `-` | NO | `engagements.id` / CASCADE | ix_published_reports_engagement_id |
| `kind` | `VARCHAR(24)` | NO | `-` | NO | - | - |
| `fingerprint` | `VARCHAR(64)` | NO | `-` | NO | - | - |
| `checksum_sha256` | `VARCHAR(64)` | NO | `-` | NO | - | - |
| `published_by_id` | `INTEGER` | YES | `-` | NO | `users.id` / NO ACTION | - |
| `published_at` | `DATETIME` | NO | `<function utcnow at 0x111ba27a0>` | NO | - | - |

## `report_approvals`

| Kolom | Tipe | Null | Default | PK | FK / On Delete | Index |
|---|---|---|---|---|---|---|
| `id` | `INTEGER` | NO | `-` | YES | - | - |
| `engagement_id` | `INTEGER` | NO | `-` | NO | `engagements.id` / CASCADE | ix_report_approvals_engagement_id |
| `kind` | `VARCHAR(16)` | NO | `-` | NO | - | - |
| `approver_role` | `VARCHAR(16)` | NO | `-` | NO | - | - |
| `approved_by_id` | `INTEGER` | NO | `-` | NO | `users.id` / NO ACTION | - |
| `fingerprint` | `VARCHAR(64)` | NO | `-` | NO | - | - |
| `approved_at` | `DATETIME` | NO | `<function utcnow at 0x111ba1580>` | NO | - | - |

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
| `created_at` | `DATETIME` | NO | `<function utcnow at 0x111ef7b00>` | NO | - | - |
| `updated_at` | `DATETIME` | NO | `<function utcnow at 0x111ef7ba0>` | NO | - | - |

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
| `created_at` | `DATETIME` | NO | `<function utcnow at 0x111c00fe0>` | NO | - | - |

## `review_checklists`

| Kolom | Tipe | Null | Default | PK | FK / On Delete | Index |
|---|---|---|---|---|---|---|
| `id` | `INTEGER` | NO | `-` | YES | - | - |
| `engagement_id` | `INTEGER` | NO | `-` | NO | `engagements.id` / CASCADE | ix_review_checklists_engagement_id |
| `entity_type` | `VARCHAR(24)` | NO | `-` | NO | - | ix_review_checklists_entity |
| `entity_id` | `INTEGER` | NO | `-` | NO | - | ix_review_checklists_entity, ix_review_checklists_entity_id |
| `checklist_type` | `VARCHAR(64)` | NO | `-` | NO | - | - |
| `item_name` | `VARCHAR(200)` | NO | `-` | NO | - | - |
| `is_required` | `BOOLEAN` | NO | `True` | NO | - | - |
| `is_passed` | `BOOLEAN` | NO | `False` | NO | - | - |
| `notes` | `TEXT` | NO | `` | NO | - | - |
| `checked_by_id` | `INTEGER` | YES | `-` | NO | `users.id` / NO ACTION | - |
| `checked_at` | `DATETIME` | YES | `-` | NO | - | - |
| `created_at` | `DATETIME` | NO | `<function utcnow at 0x112052980>` | NO | - | - |
| `updated_at` | `DATETIME` | NO | `<function utcnow at 0x112052a20>` | NO | - | - |

## `review_queues`

| Kolom | Tipe | Null | Default | PK | FK / On Delete | Index |
|---|---|---|---|---|---|---|
| `id` | `INTEGER` | NO | `-` | YES | - | - |
| `engagement_id` | `INTEGER` | NO | `-` | NO | `engagements.id` / CASCADE | ix_review_queues_engagement_id |
| `entity_type` | `VARCHAR(24)` | NO | `-` | NO | - | ix_review_queues_entity |
| `entity_id` | `INTEGER` | NO | `-` | NO | - | ix_review_queues_entity_id, ix_review_queues_entity |
| `reviewer_id` | `INTEGER` | YES | `-` | NO | `users.id` / NO ACTION | - |
| `status` | `VARCHAR(16)` | NO | `pending` | NO | - | ix_review_queues_status |
| `priority` | `VARCHAR(16)` | NO | `medium` | NO | - | - |
| `age_days` | `INTEGER` | NO | `0` | NO | - | - |
| `review_round` | `INTEGER` | NO | `1` | NO | - | - |
| `created_at` | `DATETIME` | NO | `<function utcnow at 0x11202b060>` | NO | - | - |
| `updated_at` | `DATETIME` | NO | `<function utcnow at 0x11202b100>` | NO | - | - |

## `review_suggestions`

| Kolom | Tipe | Null | Default | PK | FK / On Delete | Index |
|---|---|---|---|---|---|---|
| `id` | `INTEGER` | NO | `-` | YES | - | - |
| `engagement_id` | `INTEGER` | NO | `-` | NO | `engagements.id` / CASCADE | ix_review_suggestions_engagement_id |
| `entity_type` | `VARCHAR(24)` | NO | `-` | NO | - | ix_review_suggestions_entity |
| `entity_id` | `INTEGER` | NO | `-` | NO | - | ix_review_suggestions_entity, ix_review_suggestions_entity_id |
| `field_name` | `VARCHAR(64)` | NO | `-` | NO | - | - |
| `original_text` | `TEXT` | NO | `` | NO | - | - |
| `suggested_text` | `TEXT` | NO | `` | NO | - | - |
| `diff_hunks` | `TEXT` | NO | `` | NO | - | - |
| `status` | `VARCHAR(16)` | NO | `pending` | NO | - | ix_review_suggestions_status |
| `suggested_by_id` | `INTEGER` | YES | `-` | NO | `users.id` / NO ACTION | - |
| `reviewed_by_id` | `INTEGER` | YES | `-` | NO | `users.id` / NO ACTION | - |
| `reviewed_at` | `DATETIME` | YES | `-` | NO | - | - |
| `review_note` | `TEXT` | NO | `` | NO | - | - |
| `created_at` | `DATETIME` | NO | `<function utcnow at 0x112050a40>` | NO | - | - |
| `updated_at` | `DATETIME` | NO | `<function utcnow at 0x112050ae0>` | NO | - | - |

## `roe_rules`

| Kolom | Tipe | Null | Default | PK | FK / On Delete | Index |
|---|---|---|---|---|---|---|
| `id` | `INTEGER` | NO | `-` | YES | - | - |
| `engagement_id` | `INTEGER` | NO | `-` | NO | `engagements.id` / CASCADE | ix_roe_rules_engagement, ix_roe_rules_engagement_id |
| `active_hours` | `TEXT` | NO | `` | NO | - | - |
| `ip_allowlist` | `TEXT` | NO | `` | NO | - | - |
| `prohibited_targets` | `TEXT` | NO | `` | NO | - | - |
| `auto_enforcement` | `BOOLEAN` | NO | `False` | NO | - | - |
| `version` | `INTEGER` | NO | `1` | NO | - | - |
| `created_by_id` | `INTEGER` | YES | `-` | NO | `users.id` / NO ACTION | - |
| `created_at` | `DATETIME` | NO | `<function utcnow at 0x111f8a7a0>` | NO | - | - |
| `updated_at` | `DATETIME` | NO | `<function utcnow at 0x111f8a840>` | NO | - | - |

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
| `created_at` | `DATETIME` | NO | `<function utcnow at 0x111f539c0>` | NO | - | - |
| `updated_at` | `DATETIME` | NO | `<function utcnow at 0x111f53a60>` | NO | - | - |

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
| `created_at` | `DATETIME` | NO | `<function utcnow at 0x111ffcf40>` | NO | - | - |
| `updated_at` | `DATETIME` | NO | `<function utcnow at 0x111ffcfe0>` | NO | - | - |

Unique constraints: engagement_id, ticket_type, priority

## `stakeholders`

| Kolom | Tipe | Null | Default | PK | FK / On Delete | Index |
|---|---|---|---|---|---|---|
| `id` | `INTEGER` | NO | `-` | YES | - | - |
| `engagement_id` | `INTEGER` | NO | `-` | NO | `engagements.id` / CASCADE | ix_stakeholders_engagement_id, ix_stakeholders_engagement_role |
| `user_id` | `INTEGER` | YES | `-` | NO | `users.id` / NO ACTION | - |
| `name` | `VARCHAR(200)` | NO | `-` | NO | - | - |
| `role` | `VARCHAR(32)` | NO | `-` | NO | - | ix_stakeholders_engagement_role |
| `raci` | `VARCHAR(16)` | NO | `-` | NO | - | - |
| `email` | `VARCHAR(200)` | NO | `` | NO | - | - |
| `phone` | `VARCHAR(50)` | NO | `` | NO | - | - |
| `created_at` | `DATETIME` | NO | `<function utcnow at 0x111f8be20>` | NO | - | - |
| `updated_at` | `DATETIME` | NO | `<function utcnow at 0x111f8bec0>` | NO | - | - |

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
| `created_at` | `DATETIME` | NO | `<function utcnow at 0x111c572e0>` | NO | - | - |
| `updated_at` | `DATETIME` | NO | `<function utcnow at 0x111c57380>` | NO | - | - |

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
| `created_at` | `DATETIME` | NO | `<function utcnow at 0x111fffc40>` | NO | - | - |
| `updated_at` | `DATETIME` | NO | `<function utcnow at 0x111fffce0>` | NO | - | - |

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
| `created_at` | `DATETIME` | NO | `<function utcnow at 0x111fcf7e0>` | NO | - | - |
| `updated_at` | `DATETIME` | NO | `<function utcnow at 0x111fcf880>` | NO | - | - |

Unique constraints: engagement_id, from_status, to_status

## `webhooks`

| Kolom | Tipe | Null | Default | PK | FK / On Delete | Index |
|---|---|---|---|---|---|---|
| `id` | `INTEGER` | NO | `-` | YES | - | - |
| `engagement_id` | `INTEGER` | YES | `-` | NO | `engagements.id` / CASCADE | ix_webhooks_engagement_id |
| `url` | `VARCHAR(2000)` | NO | `-` | NO | - | - |
| `secret_encrypted` | `TEXT` | NO | `-` | NO | - | - |
| `events` | `TEXT` | NO | `` | NO | - | - |
| `active` | `BOOLEAN` | NO | `True` | NO | - | - |
| `created_by_id` | `INTEGER` | YES | `-` | NO | `users.id` / NO ACTION | - |
| `created_at` | `DATETIME` | NO | `<function utcnow at 0x111e22020>` | NO | - | - |

## `worklogs`

| Kolom | Tipe | Null | Default | PK | FK / On Delete | Index |
|---|---|---|---|---|---|---|
| `id` | `INTEGER` | NO | `-` | YES | - | - |
| `engagement_id` | `INTEGER` | NO | `-` | NO | `engagements.id` / CASCADE | ix_worklogs_engagement_id |
| `entity_type` | `VARCHAR(24)` | NO | `-` | NO | - | ix_worklogs_entity |
| `entity_id` | `INTEGER` | NO | `-` | NO | - | ix_worklogs_entity_id, ix_worklogs_entity |
| `user_id` | `INTEGER` | NO | `-` | NO | `users.id` / NO ACTION | ix_worklogs_user_id |
| `activity` | `VARCHAR(32)` | NO | `-` | NO | - | - |
| `description` | `TEXT` | NO | `` | NO | - | - |
| `started_at` | `DATETIME` | NO | `-` | NO | - | - |
| `stopped_at` | `DATETIME` | YES | `-` | NO | - | - |
| `duration_minutes` | `INTEGER` | NO | `0` | NO | - | - |
| `is_billable` | `BOOLEAN` | NO | `True` | NO | - | - |
| `created_at` | `DATETIME` | NO | `<function utcnow at 0x1120296c0>` | NO | - | - |
| `updated_at` | `DATETIME` | NO | `<function utcnow at 0x112029760>` | NO | - | - |

## `assets`

| Kolom | Tipe | Null | Default | PK | FK / On Delete | Index |
|---|---|---|---|---|---|---|
| `id` | `INTEGER` | NO | `-` | YES | - | - |
| `engagement_id` | `INTEGER` | NO | `-` | NO | `engagements.id` / CASCADE | ix_assets_engagement_in_scope, ix_assets_engagement_id |
| `name` | `VARCHAR(200)` | NO | `-` | NO | - | - |
| `asset_type` | `VARCHAR(32)` | NO | `-` | NO | - | - |
| `value` | `VARCHAR(500)` | NO | `-` | NO | - | - |
| `in_scope` | `BOOLEAN` | NO | `True` | NO | - | ix_assets_engagement_in_scope |
| `owner_id` | `INTEGER` | YES | `-` | NO | `users.id` / NO ACTION | - |
| `environment` | `VARCHAR(32)` | NO | `` | NO | - | - |
| `criticality` | `VARCHAR(16)` | NO | `medium` | NO | - | - |
| `last_tested` | `DATE` | YES | `-` | NO | - | - |
| `linked_finding_id` | `INTEGER` | YES | `-` | NO | `findings.id` / SET NULL | - |
| `created_at` | `DATETIME` | NO | `<function utcnow at 0x111f51da0>` | NO | - | - |
| `updated_at` | `DATETIME` | NO | `<function utcnow at 0x111f51e40>` | NO | - | - |

## `chat_messages`

| Kolom | Tipe | Null | Default | PK | FK / On Delete | Index |
|---|---|---|---|---|---|---|
| `id` | `INTEGER` | NO | `-` | YES | - | - |
| `channel_id` | `INTEGER` | NO | `-` | NO | `channels.id` / CASCADE | ix_chat_channel_created, ix_chat_messages_channel_id |
| `author_id` | `INTEGER` | YES | `-` | NO | `users.id` / NO ACTION | - |
| `body` | `TEXT` | NO | `-` | NO | - | - |
| `entity_type` | `VARCHAR(24)` | NO | `` | NO | - | - |
| `entity_id` | `INTEGER` | YES | `-` | NO | - | - |
| `read_receipt` | `TEXT` | NO | `` | NO | - | - |
| `edited_at` | `DATETIME` | YES | `-` | NO | - | - |
| `created_at` | `DATETIME` | NO | `<function utcnow at 0x111f2e7a0>` | NO | - | ix_chat_messages_created_at, ix_chat_channel_created |

## `contract_milestones`

| Kolom | Tipe | Null | Default | PK | FK / On Delete | Index |
|---|---|---|---|---|---|---|
| `id` | `INTEGER` | NO | `-` | YES | - | - |
| `contract_id` | `INTEGER` | NO | `-` | NO | `contracts.id` / CASCADE | ix_contract_milestones_contract_id |
| `name` | `VARCHAR(200)` | NO | `-` | NO | - | - |
| `amount` | `FLOAT` | NO | `0` | NO | - | - |
| `due_date` | `DATE` | YES | `-` | NO | - | - |
| `status` | `VARCHAR(16)` | NO | `pending` | NO | - | - |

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
| `acknowledged_at` | `DATETIME` | NO | `<function utcnow at 0x111bd53a0>` | NO | - | - |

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
| `created_at` | `DATETIME` | NO | `<function utcnow at 0x1120e1580>` | NO | - | - |

## `finding_relations`

| Kolom | Tipe | Null | Default | PK | FK / On Delete | Index |
|---|---|---|---|---|---|---|
| `id` | `INTEGER` | NO | `-` | YES | - | - |
| `engagement_id` | `INTEGER` | NO | `-` | NO | `engagements.id` / CASCADE | ix_finding_relations_engagement_id |
| `source_finding_id` | `INTEGER` | NO | `-` | NO | `findings.id` / CASCADE | ix_finding_relations_source, ix_finding_relations_source_finding_id |
| `target_finding_id` | `INTEGER` | NO | `-` | NO | `findings.id` / CASCADE | ix_finding_relations_target_finding_id, ix_finding_relations_target |
| `relation_type` | `VARCHAR(32)` | NO | `-` | NO | - | - |
| `description` | `TEXT` | NO | `` | NO | - | - |
| `created_at` | `DATETIME` | NO | `<function utcnow at 0x1120e2d40>` | NO | - | - |

## `finding_target_assets`

| Kolom | Tipe | Null | Default | PK | FK / On Delete | Index |
|---|---|---|---|---|---|---|
| `id` | `INTEGER` | NO | `-` | YES | - | - |
| `finding_id` | `INTEGER` | NO | `-` | NO | `findings.id` / CASCADE | ix_finding_target_assets_finding_id |
| `scope_asset_id` | `INTEGER` | NO | `-` | NO | `scope_assets.id` / RESTRICT | ix_finding_target_assets_scope_asset_id |
| `created_by_id` | `INTEGER` | YES | `-` | NO | `users.id` / NO ACTION | - |
| `created_at` | `DATETIME` | NO | `<function utcnow at 0x111f89120>` | NO | - | - |

Unique constraints: finding_id

## `invoices`

| Kolom | Tipe | Null | Default | PK | FK / On Delete | Index |
|---|---|---|---|---|---|---|
| `id` | `INTEGER` | NO | `-` | YES | - | - |
| `contract_id` | `INTEGER` | NO | `-` | NO | `contracts.id` / CASCADE | ix_invoices_contract_id |
| `number` | `VARCHAR(64)` | NO | `` | NO | - | - |
| `amount` | `FLOAT` | NO | `0` | NO | - | - |
| `currency` | `VARCHAR(8)` | NO | `IDR` | NO | - | - |
| `status` | `VARCHAR(16)` | NO | `draft` | NO | - | ix_invoices_status |
| `due_date` | `DATE` | YES | `-` | NO | - | - |
| `issued_at` | `DATETIME` | YES | `-` | NO | - | - |
| `paid_at` | `DATETIME` | YES | `-` | NO | - | - |
| `notes` | `TEXT` | NO | `` | NO | - | - |

## `note_versions`

| Kolom | Tipe | Null | Default | PK | FK / On Delete | Index |
|---|---|---|---|---|---|---|
| `id` | `INTEGER` | NO | `-` | YES | - | - |
| `note_id` | `INTEGER` | NO | `-` | NO | `notes.id` / CASCADE | ix_note_versions_note_id |
| `version` | `INTEGER` | NO | `-` | NO | - | - |
| `content` | `TEXT` | NO | `` | NO | - | - |
| `edited_by_id` | `INTEGER` | YES | `-` | NO | `users.id` / NO ACTION | - |
| `created_at` | `DATETIME` | NO | `<function utcnow at 0x111ba04a0>` | NO | - | - |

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
| `created_at` | `DATETIME` | NO | `<function utcnow at 0x111b4e020>` | NO | - | - |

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
| `created_at` | `DATETIME` | NO | `<function utcnow at 0x1120a7b00>` | NO | - | - |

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
| `created_at` | `DATETIME` | NO | `<function utcnow at 0x111c02b60>` | NO | - | - |
| `updated_at` | `DATETIME` | NO | `<function utcnow at 0x111c02c00>` | NO | - | - |
| `closed_at` | `DATETIME` | YES | `-` | NO | - | - |

Unique constraints: engagement_id, number

## `webhook_deliveries`

| Kolom | Tipe | Null | Default | PK | FK / On Delete | Index |
|---|---|---|---|---|---|---|
| `id` | `INTEGER` | NO | `-` | YES | - | - |
| `webhook_id` | `INTEGER` | NO | `-` | NO | `webhooks.id` / CASCADE | ix_webhook_deliveries_webhook_id |
| `event` | `VARCHAR(64)` | NO | `-` | NO | - | - |
| `payload` | `TEXT` | NO | `` | NO | - | - |
| `signature` | `VARCHAR(128)` | NO | `` | NO | - | - |
| `status` | `VARCHAR(16)` | NO | `pending` | NO | - | - |
| `attempts` | `INTEGER` | NO | `0` | NO | - | - |
| `response_code` | `INTEGER` | YES | `-` | NO | - | - |
| `last_error` | `TEXT` | NO | `` | NO | - | - |
| `created_at` | `DATETIME` | NO | `<function utcnow at 0x111e23380>` | NO | - | - |
| `delivered_at` | `DATETIME` | YES | `-` | NO | - | - |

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
| `created_at` | `DATETIME` | NO | `<function utcnow at 0x111ed6ca0>` | NO | - | - |
| `updated_at` | `DATETIME` | NO | `<function utcnow at 0x111ed6d40>` | NO | - | - |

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
| `created_at` | `DATETIME` | NO | `<function utcnow at 0x111bd67a0>` | NO | - | - |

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
| `uploaded_at` | `DATETIME` | NO | `<function utcnow at 0x111b4ca40>` | NO | - | - |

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
| `created_at` | `DATETIME` | NO | `<function utcnow at 0x112158360>` | NO | - | - |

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
| `created_at` | `DATETIME` | NO | `<function utcnow at 0x11210f100>` | NO | - | - |
| `updated_at` | `DATETIME` | NO | `<function utcnow at 0x11210f1a0>` | NO | - | - |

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
| `created_at` | `DATETIME` | NO | `<function utcnow at 0x111ffe520>` | NO | - | - |
| `updated_at` | `DATETIME` | NO | `<function utcnow at 0x111ffe5c0>` | NO | - | - |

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
| `created_at` | `DATETIME` | NO | `<function utcnow at 0x11210c360>` | NO | - | - |
| `updated_at` | `DATETIME` | NO | `<function utcnow at 0x11210c400>` | NO | - | - |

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
| `created_at` | `DATETIME` | NO | `<function utcnow at 0x112136520>` | NO | - | - |
| `updated_at` | `DATETIME` | NO | `<function utcnow at 0x1121365c0>` | NO | - | - |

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
| `created_at` | `DATETIME` | NO | `<function utcnow at 0x112134d60>` | NO | - | - |
| `updated_at` | `DATETIME` | NO | `<function utcnow at 0x112134e00>` | NO | - | - |

## `evidence_vault_logs`

| Kolom | Tipe | Null | Default | PK | FK / On Delete | Index |
|---|---|---|---|---|---|---|
| `id` | `INTEGER` | NO | `-` | YES | - | - |
| `vault_id` | `INTEGER` | NO | `-` | NO | `evidence_vaults.id` / CASCADE | ix_evidence_vault_logs_vault_id |
| `evidence_id` | `INTEGER` | NO | `-` | NO | - | ix_evidence_vault_logs_evidence_id |
| `action` | `VARCHAR(32)` | NO | `-` | NO | - | - |
| `actor_id` | `INTEGER` | YES | `-` | NO | `users.id` / NO ACTION | - |
| `detail` | `VARCHAR(500)` | NO | `` | NO | - | - |
| `created_at` | `DATETIME` | NO | `<function utcnow at 0x11210db20>` | NO | - | - |
