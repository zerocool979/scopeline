"""Align index names and add missing indexes for current ORM models."""
from alembic import op

revision = "0018"
down_revision = "0017"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.drop_index("ix_finding_duplicates_duplicate_of", table_name="finding_duplicates")
    op.create_index("ix_finding_duplicates_duplicate_of_id", "finding_duplicates", ["duplicate_of_id"])
    op.create_index("ix_finding_duplicates_finding_id", "finding_duplicates", ["finding_id"])

    op.drop_index("ix_finding_relations_engagement", table_name="finding_relations")
    op.create_index("ix_finding_relations_engagement_id", "finding_relations", ["engagement_id"])
    op.create_index("ix_finding_relations_source_finding_id", "finding_relations", ["source_finding_id"])
    op.create_index("ix_finding_relations_target_finding_id", "finding_relations", ["target_finding_id"])

    op.drop_index("ix_fix_verification_engagement_id", table_name="fix_verification_matrix")
    op.drop_index("ix_fixing_matrix_finding_id", table_name="fix_verification_matrix")
    op.create_index("ix_fix_verification_matrix_engagement_id", "fix_verification_matrix", ["engagement_id"])
    op.create_index("ix_fix_verification_matrix_finding_id", "fix_verification_matrix", ["finding_id"])

    op.create_index("ix_evidence_vaults_evidence_id", "evidence_vaults", ["evidence_id"])
    op.create_index("ix_notification_digests_user_id", "notification_digests", ["user_id"])
    op.create_index("ix_notification_escalations_notification_id", "notification_escalations", ["notification_id"])
    op.create_index("ix_notification_preferences_user_id", "notification_preferences", ["user_id"])

    op.drop_index("ix_regression_checks_retest_id", table_name="regression_checks")
    op.create_index("ix_regression_checks_retest_round_id", "regression_checks", ["retest_round_id"])
    op.drop_index("ix_remediation_rounds_ticket_id", table_name="remediation_rounds")
    op.create_index("ix_severity_overrides_finding_id", "severity_overrides", ["finding_id"])


def downgrade() -> None:
    op.drop_index("ix_severity_overrides_finding_id", table_name="severity_overrides")
    op.create_index("ix_remediation_rounds_ticket_id", "remediation_rounds", ["remediation_ticket_id"])
    op.drop_index("ix_regression_checks_retest_round_id", table_name="regression_checks")
    op.create_index("ix_regression_checks_retest_id", "regression_checks", ["retest_round_id"])

    op.drop_index("ix_notification_preferences_user_id", table_name="notification_preferences")
    op.drop_index("ix_notification_escalations_notification_id", table_name="notification_escalations")
    op.drop_index("ix_notification_digests_user_id", table_name="notification_digests")
    op.drop_index("ix_evidence_vaults_evidence_id", table_name="evidence_vaults")

    op.drop_index("ix_fix_verification_matrix_finding_id", table_name="fix_verification_matrix")
    op.drop_index("ix_fix_verification_matrix_engagement_id", table_name="fix_verification_matrix")
    op.create_index("ix_fixing_matrix_finding_id", "fix_verification_matrix", ["finding_id"])
    op.create_index("ix_fix_verification_engagement_id", "fix_verification_matrix", ["engagement_id"])

    op.drop_index("ix_finding_relations_target_finding_id", table_name="finding_relations")
    op.drop_index("ix_finding_relations_source_finding_id", table_name="finding_relations")
    op.drop_index("ix_finding_relations_engagement_id", table_name="finding_relations")
    op.create_index("ix_finding_relations_engagement", "finding_relations", ["engagement_id"])

    op.drop_index("ix_finding_duplicates_finding_id", table_name="finding_duplicates")
    op.drop_index("ix_finding_duplicates_duplicate_of_id", table_name="finding_duplicates")
    op.create_index("ix_finding_duplicates_duplicate_of", "finding_duplicates", ["duplicate_of_id"])
