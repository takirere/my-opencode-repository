"""add patient profile and care strategy

Revision ID: 20260319_0003
Revises: 20260311_0002
Create Date: 2026-03-19
"""

from alembic import op


revision = "20260319_0003"
down_revision = "20260311_0002"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute(
        """
    CREATE TABLE IF NOT EXISTS patient_profile (
      id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
      patient_user_id BIGINT UNSIGNED NOT NULL,
      caregiver_user_id BIGINT UNSIGNED NOT NULL,
      profile_text TEXT NOT NULL,
      created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
      updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
      PRIMARY KEY (id),
      UNIQUE KEY uk_patient_profile_patient_user_id (patient_user_id),
      KEY idx_patient_profile_caregiver_user_id (caregiver_user_id),
      CONSTRAINT fk_patient_profile_patient_user_id FOREIGN KEY (patient_user_id) REFERENCES user (id)
        ON UPDATE CASCADE ON DELETE RESTRICT,
      CONSTRAINT fk_patient_profile_caregiver_user_id FOREIGN KEY (caregiver_user_id) REFERENCES user (id)
        ON UPDATE CASCADE ON DELETE RESTRICT
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci
    """
    )

    op.execute(
        """
    CREATE TABLE IF NOT EXISTS care_plan_strategy (
      id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
      patient_user_id BIGINT UNSIGNED NOT NULL,
      generated_by_user_id BIGINT UNSIGNED DEFAULT NULL,
      week_index INT NOT NULL DEFAULT 1,
      strategy_prompt TEXT NOT NULL,
      summary_note VARCHAR(1000) DEFAULT NULL,
      status VARCHAR(16) NOT NULL DEFAULT 'ACTIVE',
      llm_source VARCHAR(32) DEFAULT NULL,
      created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
      updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
      PRIMARY KEY (id),
      KEY idx_care_plan_strategy_patient_user_id (patient_user_id),
      KEY idx_care_plan_strategy_generated_by_user_id (generated_by_user_id),
      KEY idx_care_plan_strategy_status (status),
      KEY idx_care_plan_strategy_created_at (created_at),
      CONSTRAINT fk_care_plan_strategy_patient_user_id FOREIGN KEY (patient_user_id) REFERENCES user (id)
        ON UPDATE CASCADE ON DELETE RESTRICT,
      CONSTRAINT fk_care_plan_strategy_generated_by_user_id FOREIGN KEY (generated_by_user_id) REFERENCES user (id)
        ON UPDATE CASCADE ON DELETE SET NULL
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci
    """
    )


def downgrade() -> None:
    op.execute("DROP TABLE IF EXISTS care_plan_strategy")
    op.execute("DROP TABLE IF EXISTS patient_profile")
