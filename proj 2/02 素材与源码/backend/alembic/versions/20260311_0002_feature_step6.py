"""feature step6 tables

Revision ID: 20260311_0002
Revises: 20260311_0001
Create Date: 2026-03-11
"""

from alembic import op


revision = "20260311_0002"
down_revision = "20260311_0001"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("""
    CREATE TABLE IF NOT EXISTS projector_task (
      id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
      patient_user_id BIGINT UNSIGNED NOT NULL,
      media_asset_id BIGINT UNSIGNED NOT NULL,
      created_by_user_id BIGINT UNSIGNED NOT NULL,
      status ENUM('PENDING','RUNNING','SUCCESS','FAILED') NOT NULL DEFAULT 'PENDING',
      prompt_text TEXT DEFAULT NULL,
      voice_name VARCHAR(64) DEFAULT NULL,
      result_media_path VARCHAR(500) DEFAULT NULL,
      error_message VARCHAR(500) DEFAULT NULL,
      created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
      updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
      PRIMARY KEY (id),
      KEY idx_projector_patient_user_id (patient_user_id),
      KEY idx_projector_media_asset_id (media_asset_id),
      KEY idx_projector_created_by_user_id (created_by_user_id),
      KEY idx_projector_status (status),
      CONSTRAINT fk_projector_patient_user_id FOREIGN KEY (patient_user_id) REFERENCES user (id)
        ON UPDATE CASCADE ON DELETE RESTRICT,
      CONSTRAINT fk_projector_media_asset_id FOREIGN KEY (media_asset_id) REFERENCES media_asset (id)
        ON UPDATE CASCADE ON DELETE RESTRICT,
      CONSTRAINT fk_projector_created_by_user_id FOREIGN KEY (created_by_user_id) REFERENCES user (id)
        ON UPDATE CASCADE ON DELETE RESTRICT
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci
    """)

    op.execute("""
    CREATE TABLE IF NOT EXISTS dialog_session (
      id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
      patient_user_id BIGINT UNSIGNED NOT NULL,
      created_by_user_id BIGINT UNSIGNED NOT NULL,
      status ENUM('ACTIVE','COMPLETED') NOT NULL DEFAULT 'ACTIVE',
      started_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
      ended_at DATETIME DEFAULT NULL,
      PRIMARY KEY (id),
      KEY idx_dialog_session_patient_user_id (patient_user_id),
      KEY idx_dialog_session_created_by_user_id (created_by_user_id),
      KEY idx_dialog_session_status (status),
      CONSTRAINT fk_dialog_session_patient_user_id FOREIGN KEY (patient_user_id) REFERENCES user (id)
        ON UPDATE CASCADE ON DELETE RESTRICT,
      CONSTRAINT fk_dialog_session_created_by_user_id FOREIGN KEY (created_by_user_id) REFERENCES user (id)
        ON UPDATE CASCADE ON DELETE RESTRICT
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci
    """)

    op.execute("""
    CREATE TABLE IF NOT EXISTS dialog_message (
      id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
      session_id BIGINT UNSIGNED NOT NULL,
      role ENUM('USER','ASSISTANT') NOT NULL,
      content TEXT NOT NULL,
      response_ms INT DEFAULT NULL,
      created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
      PRIMARY KEY (id),
      KEY idx_dialog_message_session_id (session_id),
      KEY idx_dialog_message_role (role),
      CONSTRAINT fk_dialog_message_session_id FOREIGN KEY (session_id) REFERENCES dialog_session (id)
        ON UPDATE CASCADE ON DELETE CASCADE
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci
    """)

    op.execute("""
    CREATE TABLE IF NOT EXISTS eval_snapshot (
      id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
      patient_user_id BIGINT UNSIGNED NOT NULL,
      session_id BIGINT UNSIGNED DEFAULT NULL,
      source VARCHAR(32) NOT NULL DEFAULT 'MAILBOX',
      memory_score DECIMAL(5,2) NOT NULL,
      orientation_score DECIMAL(5,2) NOT NULL,
      language_score DECIMAL(5,2) NOT NULL,
      total_score DECIMAL(5,2) NOT NULL,
      mood_tag VARCHAR(32) DEFAULT NULL,
      created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
      PRIMARY KEY (id),
      KEY idx_eval_snapshot_patient_user_id (patient_user_id),
      KEY idx_eval_snapshot_session_id (session_id),
      KEY idx_eval_snapshot_total_score (total_score),
      KEY idx_eval_snapshot_created_at (created_at),
      CONSTRAINT fk_eval_snapshot_patient_user_id FOREIGN KEY (patient_user_id) REFERENCES user (id)
        ON UPDATE CASCADE ON DELETE RESTRICT,
      CONSTRAINT fk_eval_snapshot_session_id FOREIGN KEY (session_id) REFERENCES dialog_session (id)
        ON UPDATE CASCADE ON DELETE SET NULL
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci
    """)


def downgrade() -> None:
    op.execute("DROP TABLE IF EXISTS eval_snapshot")
    op.execute("DROP TABLE IF EXISTS dialog_message")
    op.execute("DROP TABLE IF EXISTS dialog_session")
    op.execute("DROP TABLE IF EXISTS projector_task")
