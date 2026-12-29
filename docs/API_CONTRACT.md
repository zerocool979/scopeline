# Kontrak API SCOPELINE

Di-generate dari route FastAPI yang aktif di `app.main`. Route yang tidak
di-import ke `main.py` tidak muncul di kontrak ini.

## Konvensi

- Base path: `/api`.
- Autentikasi default: `Authorization: Bearer <JWT>`.
- Error mengikuti format FastAPI: `{"detail": "..."}`.
- Endpoint publik yang memakai link klien memiliki aturan tersendiri bila
  fitur tersebut diaktifkan.

## Daftar Endpoint Aktif

| Method | Path | Handler | Tags | Response model |
|---|---|---|---|---|
| GET | `/api/assignments` | `collab.list_my_assignments` | collaboration | - |
| DELETE | `/api/assignments/{aid}` | `collab.delete_assignment` | collaboration | - |
| PATCH | `/api/assignments/{aid}` | `collab.update_assignment` | collaboration | - |
| GET | `/api/audit` | `reports.audit_log` | reports | - |
| POST | `/api/auth/change-password` | `auth.change_password` | auth | - |
| POST | `/api/auth/login` | `auth.login` | auth | - |
| GET | `/api/auth/me` | `auth.me` | auth | UserOut |
| POST | `/api/auth/mfa/disable` | `auth.mfa_disable` | auth | - |
| POST | `/api/auth/mfa/enable` | `auth.mfa_enable` | auth | - |
| POST | `/api/auth/mfa/setup` | `auth.mfa_setup` | auth | - |
| GET | `/api/automation` | `automation.list_automations` | automation | - |
| POST | `/api/automation/meeting-sweep` | `automation.run_meeting_sweep` | automation | dict |
| POST | `/api/automation/sla-sweep` | `automation.run_global_sla_sweep` | automation | dict |
| POST | `/api/automation/webhook` | `automation.register_webhook` | automation | - |
| GET | `/api/availability` | `availability.list_availability` | availability | list |
| POST | `/api/availability` | `availability.create_availability` | availability | AvailabilityOut |
| DELETE | `/api/availability/{aid}` | `availability.delete_availability` | availability | - |
| GET | `/api/client-portal` | `client_portal.client_portal` | client_portal | - |
| GET | `/api/client-portal/acknowledgment/{finding_id}` | `client_portal.acknowledge_finding` | client_portal | - |
| DELETE | `/api/comments/{cid}` | `collab.delete_comment` | collaboration | - |
| PATCH | `/api/comments/{cid}` | `collab.update_comment` | collaboration | - |
| POST | `/api/comments/{cid}/pin` | `collab.pin_comment` | collaboration | - |
| POST | `/api/comments/{cid}/resolve` | `collab.resolve_comment` | collaboration | - |
| GET | `/api/commercial` | `commercial.get_commercial_overview` | commercial | - |
| GET | `/api/commercial/contracts` | `commercial.list_contracts` | commercial | - |
| POST | `/api/cvss/calc` | `findings.cvss_calc` | findings | - |
| GET | `/api/dashboard` | `reports.dashboard` | reports | - |
| GET | `/api/direct-messages` | `direct_message.list_direct_messages` | direct_message | list |
| POST | `/api/direct-messages` | `direct_message.send_direct_message` | direct_message | DirectMessageOut |
| DELETE | `/api/direct-messages/{mid}` | `direct_message.delete_direct_message` | direct_message | - |
| GET | `/api/direct-messages/{mid}` | `direct_message.get_direct_message` | direct_message | DirectMessageOut |
| PATCH | `/api/direct-messages/{mid}/read` | `direct_message.mark_as_read` | direct_message | DirectMessageOut |
| GET | `/api/engagements` | `engagements.list_engagements` | engagements | - |
| POST | `/api/engagements` | `engagements.create_engagement` | engagements | - |
| GET | `/api/engagements/{eid}` | `engagements.get_engagement` | engagements | - |
| PATCH | `/api/engagements/{eid}` | `engagements.update_engagement` | engagements | - |
| GET | `/api/engagements/{eid}/action-items` | `action_items.list_action_items` | action_items, decision_log, review | list |
| POST | `/api/engagements/{eid}/action-items` | `action_items.create_action_item` | action_items, decision_log, review | ActionItemOut |
| DELETE | `/api/engagements/{eid}/action-items/{aid}` | `action_items.delete_action_item` | action_items, decision_log, review | - |
| PATCH | `/api/engagements/{eid}/action-items/{aid}` | `action_items.update_action_item` | action_items, decision_log, review | ActionItemOut |
| POST | `/api/engagements/{eid}/action-items/{aid}/to-ticket` | `action_items.action_item_to_ticket` | action_items, decision_log, review | ActionItemOut |
| GET | `/api/engagements/{eid}/approval-delegations` | `approval_delegation.list_approval_delegations` | approval_delegations | list |
| POST | `/api/engagements/{eid}/approval-delegations` | `approval_delegation.create_approval_delegation` | approval_delegations | ApprovalDelegationOut |
| DELETE | `/api/engagements/{eid}/approval-delegations/{did}` | `approval_delegation.delete_approval_delegation` | approval_delegations | - |
| GET | `/api/engagements/{eid}/approval-delegations/{did}` | `approval_delegation.get_approval_delegation` | approval_delegations | ApprovalDelegationOut |
| PATCH | `/api/engagements/{eid}/approval-delegations/{did}` | `approval_delegation.update_approval_delegation` | approval_delegations | ApprovalDelegationOut |
| GET | `/api/engagements/{eid}/assets` | `assets.list_assets` | assets | list |
| POST | `/api/engagements/{eid}/assets` | `assets.create_asset` | assets | AssetOut |
| DELETE | `/api/engagements/{eid}/assets/{aid}` | `assets.delete_asset` | assets | - |
| PATCH | `/api/engagements/{eid}/assets/{aid}` | `assets.update_asset` | assets | AssetOut |
| GET | `/api/engagements/{eid}/assignments` | `collab.list_assignments` | collaboration | - |
| POST | `/api/engagements/{eid}/assignments` | `collab.create_assignment` | collaboration | - |
| GET | `/api/engagements/{eid}/assignments/history` | `collab.list_assignment_history` | collaboration | list |
| GET | `/api/engagements/{eid}/auto-bot-notifications` | `auto_bot_notification.list_auto_bot_notifications` | auto_bot_notification | list |
| POST | `/api/engagements/{eid}/auto-bot-notifications` | `auto_bot_notification.create_auto_bot_notification` | auto_bot_notification | AutoBotNotificationOut |
| DELETE | `/api/engagements/{eid}/auto-bot-notifications/{n_id}` | `auto_bot_notification.delete_auto_bot_notification` | auto_bot_notification | - |
| PATCH | `/api/engagements/{eid}/auto-bot-notifications/{n_id}/deliver` | `auto_bot_notification.mark_as_delivered` | auto_bot_notification | AutoBotNotificationOut |
| GET | `/api/engagements/{eid}/board-columns` | `board_columns.list_board_columns` | board_columns | list |
| POST | `/api/engagements/{eid}/board-columns` | `board_columns.create_board_column` | board_columns | BoardColumnOut |
| DELETE | `/api/engagements/{eid}/board-columns/{cid}` | `board_columns.delete_board_column` | board_columns | - |
| PATCH | `/api/engagements/{eid}/board-columns/{cid}` | `board_columns.update_board_column` | board_columns | BoardColumnOut |
| GET | `/api/engagements/{eid}/board-columns/{cid}/tickets` | `board_columns.get_column_tickets` | board_columns | - |
| GET | `/api/engagements/{eid}/burndown` | `tracker.get_burndown` | tracker | BurndownOut |
| GET | `/api/engagements/{eid}/change-requests` | `change_requests.list_change_requests` | change_requests | list |
| POST | `/api/engagements/{eid}/change-requests` | `change_requests.create_change_request` | change_requests | ChangeRequestOut |
| PATCH | `/api/engagements/{eid}/change-requests/{cid}` | `change_requests.update_change_request` | change_requests | ChangeRequestOut |
| POST | `/api/engagements/{eid}/change-requests/{cid}/action` | `change_requests.change_request_action` | change_requests | ChangeRequestOut |
| GET | `/api/engagements/{eid}/change-requests/{cid}/diff` | `change_requests.change_request_diff` | change_requests | - |
| GET | `/api/engagements/{eid}/chat/channels` | `chat.list_channels` | chat | list |
| POST | `/api/engagements/{eid}/chat/channels` | `chat.create_channel` | chat | ChannelOut |
| GET | `/api/engagements/{eid}/chat/channels/{cid}/messages` | `chat.list_messages` | chat | list |
| POST | `/api/engagements/{eid}/chat/channels/{cid}/messages` | `chat.post_message` | chat | ChatMessageOut |
| GET | `/api/engagements/{eid}/chat/channels/{cid}/presence` | `chat.get_presence` | chat | dict |
| GET | `/api/engagements/{eid}/chat/channels/{cid}/stream` | `chat.stream_messages` | chat | - |
| POST | `/api/engagements/{eid}/chat/channels/{cid}/typing` | `chat.set_typing` | chat | dict |
| DELETE | `/api/engagements/{eid}/chat/messages/{mid}` | `chat.delete_message` | chat | - |
| PATCH | `/api/engagements/{eid}/chat/messages/{mid}` | `chat.edit_message` | chat | ChatMessageOut |
| POST | `/api/engagements/{eid}/chat/messages/{mid}/read` | `chat.mark_message_read` | chat | ChatMessageOut |
| GET | `/api/engagements/{eid}/comments` | `collab.list_comments` | collaboration | - |
| POST | `/api/engagements/{eid}/comments` | `collab.create_comment` | collaboration | - |
| GET | `/api/engagements/{eid}/comparison` | `reports.comparison` | reports | - |
| GET | `/api/engagements/{eid}/decisions` | `action_items.list_decisions` | action_items, decision_log, review | list |
| POST | `/api/engagements/{eid}/decisions` | `action_items.create_decision` | action_items, decision_log, review | DecisionLogOut |
| GET | `/api/engagements/{eid}/decisions/{did}` | `action_items.get_decision` | action_items, decision_log, review | DecisionLogOut |
| PATCH | `/api/engagements/{eid}/decisions/{did}` | `action_items.update_decision` | action_items, decision_log, review | DecisionLogOut |
| POST | `/api/engagements/{eid}/decisions/{did}/supersede` | `action_items.supersede_decision` | action_items, decision_log, review | DecisionLogOut |
| GET | `/api/engagements/{eid}/evidence-vaults` | `evidence_vaults.list_evidence_vaults` | evidence_vaults | list |
| POST | `/api/engagements/{eid}/evidence-vaults` | `evidence_vaults.create_evidence_vault` | evidence_vaults | EvidenceVaultOut |
| DELETE | `/api/engagements/{eid}/evidence-vaults/{vid}` | `evidence_vaults.delete_evidence_vault` | evidence_vaults | - |
| PATCH | `/api/engagements/{eid}/evidence-vaults/{vid}` | `evidence_vaults.update_evidence_vault` | evidence_vaults | EvidenceVaultOut |
| GET | `/api/engagements/{eid}/evidence-vaults/{vid}/logs` | `evidence_vaults.list_vault_logs` | evidence_vaults | list |
| POST | `/api/engagements/{eid}/evidence-vaults/{vid}/scan` | `evidence_vaults.scan_evidence_vault` | evidence_vaults | EvidenceVaultOut |
| GET | `/api/engagements/{eid}/finding-duplicates` | `finding_duplicates.list_finding_duplicates` | finding_duplicates | list |
| POST | `/api/engagements/{eid}/finding-duplicates` | `finding_duplicates.create_finding_duplicate` | finding_duplicates | FindingDuplicateOut |
| POST | `/api/engagements/{eid}/finding-duplicates/merge` | `finding_duplicates.merge_findings` | finding_duplicates | FindingDuplicateOut |
| POST | `/api/engagements/{eid}/finding-duplicates/split` | `finding_duplicates.split_finding` | finding_duplicates | - |
| DELETE | `/api/engagements/{eid}/finding-duplicates/{did}` | `finding_duplicates.delete_finding_duplicate` | finding_duplicates | - |
| PATCH | `/api/engagements/{eid}/finding-duplicates/{did}` | `finding_duplicates.update_finding_duplicate` | finding_duplicates | FindingDuplicateOut |
| GET | `/api/engagements/{eid}/finding-relations` | `finding_relations.list_finding_relations` | finding_relations | list |
| POST | `/api/engagements/{eid}/finding-relations` | `finding_relations.create_finding_relation` | finding_relations | FindingRelationOut |
| GET | `/api/engagements/{eid}/finding-relations/graph` | `finding_relations.finding_relation_graph` | finding_relations | - |
| DELETE | `/api/engagements/{eid}/finding-relations/{rid}` | `finding_relations.delete_finding_relation` | finding_relations | - |
| PATCH | `/api/engagements/{eid}/finding-relations/{rid}` | `finding_relations.update_finding_relation` | finding_relations | FindingRelationOut |
| GET | `/api/engagements/{eid}/findings` | `findings.list_findings` | findings | - |
| POST | `/api/engagements/{eid}/findings` | `findings.create_finding` | findings | - |
| POST | `/api/engagements/{eid}/findings/import` | `findings.import_findings` | findings | - |
| GET | `/api/engagements/{eid}/findings/{fid}/retests` | `retest_rounds.list_retests` | retests | list |
| POST | `/api/engagements/{eid}/findings/{fid}/retests` | `findings.add_retest` | findings | - |
| POST | `/api/engagements/{eid}/findings/{fid}/retests` | `retest_rounds.create_retest` | retests | RetestOut |
| DELETE | `/api/engagements/{eid}/findings/{fid}/retests/{rt_id}` | `retest_rounds.delete_retest` | retests | - |
| GET | `/api/engagements/{eid}/findings/{fid}/retests/{rt_id}` | `retest_rounds.get_retest` | retests | RetestOut |
| GET | `/api/engagements/{eid}/fix-verification` | `fix_verification.list_fix_verification` | fix_verification | list |
| POST | `/api/engagements/{eid}/fix-verification` | `fix_verification.create_fix_verification` | fix_verification | FixVerificationMatrixOut |
| DELETE | `/api/engagements/{eid}/fix-verification/{vid}` | `fix_verification.delete_fix_verification` | fix_verification | - |
| PATCH | `/api/engagements/{eid}/fix-verification/{vid}` | `fix_verification.update_fix_verification` | fix_verification | FixVerificationMatrixOut |
| GET | `/api/engagements/{eid}/kickoff` | `kickoff.list_kickoff_items` | kickoff | list |
| POST | `/api/engagements/{eid}/kickoff` | `kickoff.create_kickoff_item` | kickoff | KickoffItemOut |
| DELETE | `/api/engagements/{eid}/kickoff/{kid}` | `kickoff.delete_kickoff_item` | kickoff | - |
| PATCH | `/api/engagements/{eid}/kickoff/{kid}` | `kickoff.update_kickoff_item` | kickoff | KickoffItemOut |
| GET | `/api/engagements/{eid}/meeting-schedules` | `meeting_schedules.list_meeting_schedules` | meeting_schedules | list |
| POST | `/api/engagements/{eid}/meeting-schedules` | `meeting_schedules.create_meeting_schedule` | meeting_schedules | MeetingScheduleOut |
| DELETE | `/api/engagements/{eid}/meeting-schedules/{sid}` | `meeting_schedules.delete_meeting_schedule` | meeting_schedules | - |
| PATCH | `/api/engagements/{eid}/meeting-schedules/{sid}` | `meeting_schedules.update_meeting_schedule` | meeting_schedules | MeetingScheduleOut |
| PUT | `/api/engagements/{eid}/members` | `engagements.set_members` | engagements | - |
| GET | `/api/engagements/{eid}/milestones` | `milestones.list_milestones` | milestones | list |
| POST | `/api/engagements/{eid}/milestones` | `milestones.create_milestone` | milestones | MilestoneOut |
| DELETE | `/api/engagements/{eid}/milestones/{mid}` | `milestones.delete_milestone` | milestones | - |
| PATCH | `/api/engagements/{eid}/milestones/{mid}` | `milestones.update_milestone` | milestones | MilestoneOut |
| POST | `/api/engagements/{eid}/milestones/{mid}/gate` | `milestones.approve_milestone_gate` | milestones | MilestoneOut |
| GET | `/api/engagements/{eid}/mom-templates` | `mom_templates.list_mom_templates` | mom_templates | list |
| POST | `/api/engagements/{eid}/mom-templates` | `mom_templates.create_mom_template` | mom_templates | MoMTemplateOut |
| DELETE | `/api/engagements/{eid}/mom-templates/{tid}` | `mom_templates.delete_mom_template` | mom_templates | - |
| GET | `/api/engagements/{eid}/mom-templates/{tid}` | `mom_templates.get_mom_template` | mom_templates | MoMTemplateOut |
| PATCH | `/api/engagements/{eid}/mom-templates/{tid}` | `mom_templates.update_mom_template` | mom_templates | MoMTemplateOut |
| POST | `/api/engagements/{eid}/mom-templates/{tid}/render` | `mom_templates.render_mom_template` | mom_templates | MoMTemplateRenderOut |
| GET | `/api/engagements/{eid}/moms` | `action_items.list_moms` | action_items, decision_log, review | list |
| POST | `/api/engagements/{eid}/moms` | `action_items.create_mom` | action_items, decision_log, review | MoMOut |
| GET | `/api/engagements/{eid}/moms/{mid}` | `action_items.get_mom` | action_items, decision_log, review | MoMOut |
| PATCH | `/api/engagements/{eid}/moms/{mid}` | `action_items.update_mom` | action_items, decision_log, review | MoMOut |
| POST | `/api/engagements/{eid}/moms/{mid}/publish` | `action_items.publish_mom` | action_items, decision_log, review | MoMOut |
| POST | `/api/engagements/{eid}/moms/{mid}/sign` | `action_items.sign_mom` | action_items, decision_log, review | MoMOut |
| GET | `/api/engagements/{eid}/notes` | `notes.list_notes` | notes | - |
| POST | `/api/engagements/{eid}/notes` | `notes.create_personal_note` | notes | - |
| GET | `/api/engagements/{eid}/oncall` | `oncall.list_oncall` | oncall | list |
| POST | `/api/engagements/{eid}/oncall` | `oncall.create_oncall` | oncall | OnCallShiftOut |
| GET | `/api/engagements/{eid}/oncall/current` | `oncall.current_oncall` | oncall | list |
| DELETE | `/api/engagements/{eid}/oncall/{sid}` | `oncall.delete_oncall` | oncall | - |
| PATCH | `/api/engagements/{eid}/oncall/{sid}` | `oncall.update_oncall` | oncall | OnCallShiftOut |
| GET | `/api/engagements/{eid}/rag` | `rag_health.get_rag_status` | rag_health | RAGStatusOut |
| GET | `/api/engagements/{eid}/rag/all` | `rag_health.get_all_rag_status` | rag_health | list |
| GET | `/api/engagements/{eid}/rag/executive-summary` | `rag_health.get_executive_summary` | rag_health, executive_summary | ExecutiveSummaryOut |
| GET | `/api/engagements/{eid}/rag/health-score` | `rag_health.get_health_score` | rag_health | dict |
| GET | `/api/engagements/{eid}/rag/risk-radar` | `rag_health.get_risk_radar` | rag_health | RiskRadarOut |
| GET | `/api/engagements/{eid}/regression-checks` | `regression_checks.list_regression_checks` | regression_checks | list |
| POST | `/api/engagements/{eid}/regression-checks` | `regression_checks.create_regression_check` | regression_checks | RegressionCheckOut |
| DELETE | `/api/engagements/{eid}/regression-checks/{rc_id}` | `regression_checks.delete_regression_check` | regression_checks | - |
| GET | `/api/engagements/{eid}/regression-checks/{rc_id}` | `regression_checks.get_regression_check` | regression_checks | RegressionCheckOut |
| PATCH | `/api/engagements/{eid}/regression-checks/{rc_id}` | `regression_checks.update_regression_check` | regression_checks | RegressionCheckOut |
| GET | `/api/engagements/{eid}/remediation-tickets` | `remediation_tickets.list_remediation_tickets` | remediation_tickets | list |
| POST | `/api/engagements/{eid}/remediation-tickets` | `remediation_tickets.create_remediation_ticket` | remediation_tickets | RemediationTicketOut |
| DELETE | `/api/engagements/{eid}/remediation-tickets/{rt_id}` | `remediation_tickets.delete_remediation_ticket` | remediation_tickets | - |
| GET | `/api/engagements/{eid}/remediation-tickets/{rt_id}` | `remediation_tickets.get_remediation_ticket` | remediation_tickets | RemediationTicketOut |
| PATCH | `/api/engagements/{eid}/remediation-tickets/{rt_id}` | `remediation_tickets.update_remediation_ticket` | remediation_tickets | RemediationTicketOut |
| GET | `/api/engagements/{eid}/remediation-tickets/{rt_id}/rounds` | `remediation_tickets.list_remediation_rounds` | remediation_tickets | list |
| POST | `/api/engagements/{eid}/remediation-tickets/{rt_id}/rounds` | `remediation_tickets.create_remediation_round` | remediation_tickets | RemediationRoundOut |
| GET | `/api/engagements/{eid}/report` | `reports.export_report` | reports | - |
| GET | `/api/engagements/{eid}/report-links` | `report_links.list_report_links` | report_links | list |
| POST | `/api/engagements/{eid}/report-links` | `report_links.create_report_link` | report_links | ReportLinkCreatedOut |
| DELETE | `/api/engagements/{eid}/report-links/{lid}` | `report_links.revoke_report_link` | report_links | - |
| GET | `/api/engagements/{eid}/report-sections` | `report_sections.list_report_sections` | report_sections | list |
| POST | `/api/engagements/{eid}/report-sections` | `report_sections.create_report_section` | report_sections | ReportSectionOut |
| GET | `/api/engagements/{eid}/report-sections/{section}` | `report_sections.get_report_section` | report_sections | ReportSectionOut |
| PATCH | `/api/engagements/{eid}/report-sections/{section}` | `report_sections.update_report_section` | report_sections | ReportSectionOut |
| POST | `/api/engagements/{eid}/report-sections/{section}/approve` | `report_sections.approve_report_section` | report_sections | ReportSectionOut |
| GET | `/api/engagements/{eid}/reports/{kind}/approvals` | `reports.report_approvals` | reports | - |
| POST | `/api/engagements/{eid}/reports/{kind}/approve` | `reports.approve_report` | reports | - |
| DELETE | `/api/engagements/{eid}/retests/{rt_id}` | `findings.delete_retest_legacy` | findings | - |
| GET | `/api/engagements/{eid}/retests/{rt_id}` | `findings.get_retest_by_id` | findings | RetestOut |
| GET | `/api/engagements/{eid}/review-checklists` | `review_checklist.list_review_checklists` | review_checklist | list |
| POST | `/api/engagements/{eid}/review-checklists` | `review_checklist.create_review_checklist` | review_checklist | ReviewChecklistOut |
| DELETE | `/api/engagements/{eid}/review-checklists/{rc_id}` | `review_checklist.delete_review_checklist` | review_checklist | - |
| PATCH | `/api/engagements/{eid}/review-checklists/{rc_id}` | `review_checklist.update_review_checklist` | review_checklist | ReviewChecklistOut |
| GET | `/api/engagements/{eid}/review-queues` | `review_queue.list_review_queues` | review_queue | list |
| POST | `/api/engagements/{eid}/review-queues` | `review_queue.create_review_queue` | review_queue | ReviewQueueOut |
| GET | `/api/engagements/{eid}/review-queues/dashboard` | `review_queue.four_eyes_dashboard` | review_queue | dict |
| DELETE | `/api/engagements/{eid}/review-queues/{rq_id}` | `review_queue.delete_review_queue` | review_queue | - |
| PATCH | `/api/engagements/{eid}/review-queues/{rq_id}` | `review_queue.update_review_queue` | review_queue | ReviewQueueOut |
| GET | `/api/engagements/{eid}/review-rounds` | `action_items.list_review_rounds` | action_items, decision_log, review | list |
| POST | `/api/engagements/{eid}/review-rounds` | `action_items.create_review_round` | action_items, decision_log, review | ReviewRoundOut |
| POST | `/api/engagements/{eid}/review-rounds/{rid}/sign-off` | `action_items.sign_off_review_round` | action_items, decision_log, review | ReviewRoundOut |
| GET | `/api/engagements/{eid}/review-suggestions` | `review_suggestion.list_review_suggestions` | review_suggestions | list |
| POST | `/api/engagements/{eid}/review-suggestions` | `review_suggestion.create_review_suggestion` | review_suggestions | ReviewSuggestionOut |
| DELETE | `/api/engagements/{eid}/review-suggestions/{rs_id}` | `review_suggestion.delete_review_suggestion` | review_suggestions | - |
| PATCH | `/api/engagements/{eid}/review-suggestions/{rs_id}` | `review_suggestion.update_review_suggestion` | review_suggestions | ReviewSuggestionOut |
| POST | `/api/engagements/{eid}/review-suggestions/{rs_id}/action` | `review_suggestion.review_suggestion_action` | review_suggestions | ReviewSuggestionOut |
| GET | `/api/engagements/{eid}/roe-rules` | `roe_rules.get_roe_rule` | roe_rules | RoERuleOut |
| PATCH | `/api/engagements/{eid}/roe-rules` | `roe_rules.update_roe_rule` | roe_rules | RoERuleOut |
| POST | `/api/engagements/{eid}/roe-rules` | `roe_rules.create_roe_rule` | roe_rules | RoERuleOut |
| POST | `/api/engagements/{eid}/roe/approve` | `engagements.approve_roe` | engagements | - |
| GET | `/api/engagements/{eid}/scope-assets` | `scope_assets.list_scope_assets` | scope_assets | list |
| POST | `/api/engagements/{eid}/scope-assets` | `scope_assets.create_scope_asset` | scope_assets | ScopeAssetOut |
| DELETE | `/api/engagements/{eid}/scope-assets/{aid}` | `scope_assets.delete_scope_asset` | scope_assets | - |
| GET | `/api/engagements/{eid}/scope-assets/{aid}` | `scope_assets.get_scope_asset` | scope_assets | ScopeAssetOut |
| PATCH | `/api/engagements/{eid}/scope-assets/{aid}` | `scope_assets.update_scope_asset` | scope_assets | ScopeAssetOut |
| GET | `/api/engagements/{eid}/severity-overrides` | `severity_overrides.list_severity_overrides` | severity_overrides | list |
| POST | `/api/engagements/{eid}/severity-overrides` | `severity_overrides.create_severity_override` | severity_overrides | SeverityOverrideOut |
| DELETE | `/api/engagements/{eid}/severity-overrides/{sid}` | `severity_overrides.delete_severity_override` | severity_overrides | - |
| PATCH | `/api/engagements/{eid}/severity-overrides/{sid}` | `severity_overrides.update_severity_override` | severity_overrides | SeverityOverrideOut |
| POST | `/api/engagements/{eid}/severity-overrides/{sid}/review` | `severity_overrides.review_severity_override` | severity_overrides | SeverityOverrideOut |
| GET | `/api/engagements/{eid}/sla-policies` | `sla_policy.list_sla_policies` | sla_policies | list |
| POST | `/api/engagements/{eid}/sla-policies` | `sla_policy.create_sla_policy` | sla_policies | SLAPolicyOut |
| POST | `/api/engagements/{eid}/sla-policies/sweep` | `sla_policy.sweep_engagement_sla` | sla_policies | dict |
| GET | `/api/engagements/{eid}/sla-policies/tickets/{tid}` | `sla_policy.get_ticket_sla` | sla_policies | TicketSLAOut |
| POST | `/api/engagements/{eid}/sla-policies/tickets/{tid}/sla` | `sla_policy.init_ticket_sla` | sla_policies | TicketSLAOut |
| DELETE | `/api/engagements/{eid}/sla-policies/{pid}` | `sla_policy.delete_sla_policy` | sla_policies | - |
| PATCH | `/api/engagements/{eid}/sla-policies/{pid}` | `sla_policy.update_sla_policy` | sla_policies | SLAPolicyOut |
| GET | `/api/engagements/{eid}/stakeholders` | `stakeholders.list_stakeholders` | stakeholders | list |
| POST | `/api/engagements/{eid}/stakeholders` | `stakeholders.create_stakeholder` | stakeholders | StakeholderOut |
| DELETE | `/api/engagements/{eid}/stakeholders/{sid}` | `stakeholders.delete_stakeholder` | stakeholders | - |
| PATCH | `/api/engagements/{eid}/stakeholders/{sid}` | `stakeholders.update_stakeholder` | stakeholders | StakeholderOut |
| POST | `/api/engagements/{eid}/status` | `engagements.set_status` | engagements | - |
| GET | `/api/engagements/{eid}/substitutions` | `substitution.list_substitutions` | substitutions | list |
| POST | `/api/engagements/{eid}/substitutions` | `substitution.create_substitution` | substitutions | SubstitutionOut |
| DELETE | `/api/engagements/{eid}/substitutions/{sid}` | `substitution.delete_substitution` | substitutions | - |
| GET | `/api/engagements/{eid}/substitutions/{sid}` | `substitution.get_substitution` | substitutions | SubstitutionOut |
| PATCH | `/api/engagements/{eid}/substitutions/{sid}` | `substitution.update_substitution` | substitutions | SubstitutionOut |
| GET | `/api/engagements/{eid}/ticket-templates` | `ticket_template.list_ticket_templates` | ticket_templates | list |
| POST | `/api/engagements/{eid}/ticket-templates` | `ticket_template.create_ticket_template` | ticket_templates | TicketTemplateOut |
| DELETE | `/api/engagements/{eid}/ticket-templates/{tid}` | `ticket_template.delete_ticket_template` | ticket_templates | - |
| GET | `/api/engagements/{eid}/ticket-templates/{tid}` | `ticket_template.get_ticket_template` | ticket_templates | TicketTemplateOut |
| PATCH | `/api/engagements/{eid}/ticket-templates/{tid}` | `ticket_template.update_ticket_template` | ticket_templates | TicketTemplateOut |
| POST | `/api/engagements/{eid}/ticket-templates/{tid}/instantiate` | `ticket_template.instantiate_template` | ticket_templates | - |
| GET | `/api/engagements/{eid}/ticket-workflow` | `ticket_workflow.list_workflows` | ticket_workflow | list |
| POST | `/api/engagements/{eid}/ticket-workflow` | `ticket_workflow.create_workflow` | ticket_workflow | TicketWorkflowOut |
| POST | `/api/engagements/{eid}/ticket-workflow/tickets/{tid}/transition` | `ticket_workflow.transition_ticket_status` | ticket_workflow | TicketWorkflowOut |
| DELETE | `/api/engagements/{eid}/ticket-workflow/{wid}` | `ticket_workflow.delete_workflow` | ticket_workflow | - |
| PATCH | `/api/engagements/{eid}/ticket-workflow/{wid}` | `ticket_workflow.update_workflow` | ticket_workflow | TicketWorkflowOut |
| GET | `/api/engagements/{eid}/tickets` | `collab.list_tickets` | collaboration | - |
| POST | `/api/engagements/{eid}/tickets` | `collab.create_ticket` | collaboration | - |
| POST | `/api/engagements/{eid}/tickets/bulk` | `bulk_actions.bulk_action` | bulk_actions | BulkTicketResult |
| GET | `/api/engagements/{eid}/velocity` | `tracker.get_velocity` | tracker | VelocityOut |
| GET | `/api/engagements/{eid}/workload` | `workload.get_workload_matrix` | workload | WorkloadMatrixOut |
| GET | `/api/engagements/{eid}/workload-calendar` | `availability.get_workload_calendar` | availability | dict |
| GET | `/api/engagements/{eid}/workload/weekly` | `workload.get_weekly_workload` | workload | WeeklyWorkloadOut |
| GET | `/api/engagements/{eid}/worklogs` | `worklog.list_worklogs` | worklogs | list |
| POST | `/api/engagements/{eid}/worklogs` | `worklog.create_worklog` | worklogs | WorklogOut |
| GET | `/api/engagements/{eid}/worklogs/summary` | `worklog.worklog_summary` | worklogs | dict |
| GET | `/api/engagements/{eid}/worklogs/worklogs-summary` | `worklog.worklog_summary` | worklogs | dict |
| DELETE | `/api/engagements/{eid}/worklogs/{wid}` | `worklog.delete_worklog` | worklogs | - |
| GET | `/api/engagements/{eid}/worklogs/{wid}` | `worklog.get_worklog` | worklogs | WorklogOut |
| PATCH | `/api/engagements/{eid}/worklogs/{wid}` | `worklog.update_worklog` | worklogs | WorklogOut |
| POST | `/api/engagements/{eid}/worklogs/{wid}/stop` | `worklog.stop_worklog` | worklogs | WorklogOut |
| DELETE | `/api/evidence/{evid}` | `findings.delete_evidence` | findings | - |
| GET | `/api/evidence/{evid}/download` | `findings.download_evidence` | findings | - |
| GET | `/api/evidence/{evid}/preview` | `findings.preview_evidence` | findings | - |
| GET | `/api/executive-summary` | `executive_summary.get_global_executive_summary` | executive_summary | ExecutiveSummaryOut |
| GET | `/api/finding-templates` | `findings.list_templates` | findings | - |
| POST | `/api/finding-templates` | `findings.create_template` | findings | - |
| DELETE | `/api/finding-templates/{tid}` | `findings.delete_template` | findings | - |
| POST | `/api/finding-templates/{tid}/new-version` | `findings.new_template_version` | findings | - |
| GET | `/api/finding-templates/{tid}/versions` | `findings.template_versions` | findings | - |
| DELETE | `/api/findings/{fid}` | `findings.delete_finding` | findings | - |
| GET | `/api/findings/{fid}` | `findings.get_finding` | findings | - |
| PATCH | `/api/findings/{fid}` | `findings.update_finding` | findings | - |
| POST | `/api/findings/{fid}/evidence` | `findings.upload_evidence` | findings | - |
| GET | `/api/findings/{fid}/history` | `findings.finding_history` | findings | - |
| POST | `/api/findings/{fid}/retests` | `findings.add_retest_legacy` | findings | - |
| POST | `/api/findings/{fid}/review` | `findings.review_finding` | findings | - |
| POST | `/api/findings/{fid}/status` | `findings.set_finding_status` | findings | - |
| GET | `/api/health` | `main.health` | - | - |
| GET | `/api/note-templates` | `notes.list_note_templates` | notes | - |
| POST | `/api/note-templates` | `notes.create_note_template` | notes | - |
| GET | `/api/note-templates/builtin` | `notes.builtin_template` | notes | - |
| POST | `/api/note-templates/upload` | `notes.upload_note_template` | notes | - |
| DELETE | `/api/note-templates/{tid}` | `notes.delete_note_template` | notes | - |
| GET | `/api/note-templates/{tid}` | `notes.get_note_template` | notes | - |
| PUT | `/api/note-templates/{tid}` | `notes.update_note_template` | notes | - |
| POST | `/api/note-templates/{tid}/default` | `notes.set_default_note_template` | notes | - |
| DELETE | `/api/notes/{nid}` | `notes.delete_note` | notes | - |
| GET | `/api/notes/{nid}` | `notes.get_note` | notes | - |
| PUT | `/api/notes/{nid}` | `notes.update_note` | notes | - |
| GET | `/api/notes/{nid}/export` | `notes.export_note` | notes | - |
| GET | `/api/notes/{nid}/versions` | `notes.note_versions` | notes | - |
| GET | `/api/notes/{nid}/versions/{ver}` | `notes.note_version` | notes | - |
| GET | `/api/notifications` | `notifications.list_notifications` | notifications | list |
| POST | `/api/notifications` | `notifications.create_notification` | notifications | NotificationOut |
| GET | `/api/notifications/digests` | `notifications.list_notification_digests` | notifications | list |
| POST | `/api/notifications/digests` | `notifications.create_notification_digest` | notifications | NotificationDigestOut |
| GET | `/api/notifications/escalations` | `notifications.list_notification_escalations` | notifications | list |
| POST | `/api/notifications/escalations` | `notifications.create_notification_escalation` | notifications | NotificationEscalationOut |
| PATCH | `/api/notifications/escalations/{eid}` | `notifications.update_notification_escalation` | notifications | NotificationEscalationOut |
| GET | `/api/notifications/preferences` | `notifications.list_notification_preferences` | notifications | list |
| POST | `/api/notifications/preferences` | `notifications.create_notification_preference` | notifications | NotificationPreferenceOut |
| DELETE | `/api/notifications/preferences/{pid}` | `notifications.delete_notification_preference` | notifications | - |
| PATCH | `/api/notifications/preferences/{pid}` | `notifications.update_notification_preference` | notifications | NotificationPreferenceOut |
| POST | `/api/notifications/read-all` | `notifications.mark_all_notifications_read` | notifications | dict |
| GET | `/api/notifications/stream` | `notifications.stream_notifications` | notifications | - |
| GET | `/api/notifications/unread-count` | `notifications.count_unread_notifications` | notifications | dict |
| DELETE | `/api/notifications/{nid}` | `notifications.delete_notification` | notifications | - |
| PATCH | `/api/notifications/{nid}` | `notifications.update_notification` | notifications | NotificationOut |
| POST | `/api/notifications/{nid}/deliver` | `notifications.deliver_notification` | notifications | NotificationDeliveryOut |
| GET | `/api/notifications/{nid}/deliveries` | `notifications.list_notification_deliveries` | notifications | list |
| POST | `/api/notifications/{nid}/read` | `notifications.mark_notification_read` | notifications | NotificationOut |
| GET | `/api/platform` | `platform.get_platform_status` | platform | - |
| GET | `/api/platform/metrics` | `platform.get_platform_metrics` | platform | - |
| GET | `/api/programs` | `programs.list_programs` | programs | list |
| POST | `/api/programs` | `programs.create_program` | programs | ProgramOut |
| DELETE | `/api/programs/{pid}` | `programs.delete_program` | programs | - |
| GET | `/api/programs/{pid}` | `programs.get_program` | programs | ProgramOut |
| PATCH | `/api/programs/{pid}` | `programs.update_program` | programs | ProgramOut |
| POST | `/api/public/report-links/{token}/download` | `report_links.download_report_link` | report_links | - |
| GET | `/api/report-templates` | `templates.list_templates` | report-templates | - |
| POST | `/api/report-templates` | `templates.upload_template` | report-templates | - |
| GET | `/api/report-templates/active` | `templates.active_templates` | report-templates | - |
| DELETE | `/api/report-templates/{tid}` | `templates.delete_template` | report-templates | - |
| POST | `/api/report-templates/{tid}/activate` | `templates.activate_template` | report-templates | - |
| GET | `/api/report-templates/{tid}/download` | `templates.download_template` | report-templates | - |
| GET | `/api/report-templates/{tid}/validate` | `templates.validate_template` | report-templates | - |
| GET | `/api/reports/{engagement_id}/download` | `reports.download_report` | reports | - |
| POST | `/api/retests/{rid}/evidence` | `findings.upload_retest_evidence` | findings | - |
| GET | `/api/security` | `security_compliance.get_security_status` | security | - |
| GET | `/api/security/compliance` | `security_compliance.get_compliance` | security | - |
| GET | `/api/skills` | `skills.list_skills` | skills | list |
| POST | `/api/skills` | `skills.create_skill` | skills | SkillOut |
| GET | `/api/skills/match` | `skills.match_skills` | skills | SkillMatchOut |
| GET | `/api/skills/users` | `skills.list_user_skills` | skills | list |
| POST | `/api/skills/users` | `skills.create_user_skill` | skills | UserSkillOut |
| DELETE | `/api/skills/users/{us_id}` | `skills.delete_user_skill` | skills | - |
| GET | `/api/skills/users/{us_id}` | `skills.get_user_skill` | skills | UserSkillOut |
| PATCH | `/api/skills/users/{us_id}` | `skills.update_user_skill` | skills | UserSkillOut |
| DELETE | `/api/skills/{sid}` | `skills.delete_skill` | skills | - |
| GET | `/api/skills/{sid}` | `skills.get_skill` | skills | SkillOut |
| PATCH | `/api/skills/{sid}` | `skills.update_skill` | skills | SkillOut |
| GET | `/api/tickets` | `collab.list_all_tickets` | collaboration | - |
| DELETE | `/api/tickets/{tid}` | `collab.delete_ticket` | collaboration | - |
| GET | `/api/tickets/{tid}` | `collab.get_ticket` | collaboration | - |
| PATCH | `/api/tickets/{tid}` | `collab.update_ticket` | collaboration | - |
| POST | `/api/tickets/{tid}/status` | `collab.set_ticket_status` | collaboration | - |
| GET | `/api/users` | `users.list_users` | users | list |
| POST | `/api/users` | `users.create_user` | users | UserCreateOut |
| PATCH | `/api/users/{uid}` | `users.update_user` | users | UserOut |
