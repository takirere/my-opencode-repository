"""init schema

Revision ID: 20260311_0001
Revises:
Create Date: 2026-03-11
"""

from alembic import op


revision = "20260311_0001"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("""
    CREATE TABLE IF NOT EXISTS user (
      id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
      username VARCHAR(64) NOT NULL,
      password_hash VARCHAR(255) NOT NULL,
      real_name VARCHAR(64) NOT NULL,
      phone VARCHAR(20) DEFAULT NULL,
      role ENUM('PATIENT','CAREGIVER') NOT NULL,
      gender ENUM('MALE','FEMALE','OTHER') DEFAULT 'OTHER',
      birthday DATE DEFAULT NULL,
      patient_user_id BIGINT UNSIGNED DEFAULT NULL,
      status TINYINT NOT NULL DEFAULT 1,
      created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
      updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
      PRIMARY KEY (id),
      UNIQUE KEY uk_user_username (username),
      UNIQUE KEY uk_user_phone (phone),
      KEY idx_user_role (role),
      KEY idx_user_patient_user_id (patient_user_id),
      CONSTRAINT fk_user_patient_user_id FOREIGN KEY (patient_user_id) REFERENCES user (id)
      ON UPDATE CASCADE ON DELETE SET NULL
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci
    """)

    op.execute("""
    CREATE TABLE IF NOT EXISTS media_asset (
      id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
      patient_user_id BIGINT UNSIGNED NOT NULL,
      uploader_user_id BIGINT UNSIGNED NOT NULL,
      asset_type ENUM('PHOTO','AUDIO') NOT NULL,
      title VARCHAR(128) NOT NULL,
      description VARCHAR(500) DEFAULT NULL,
      file_path VARCHAR(500) NOT NULL,
      thumbnail_path VARCHAR(500) DEFAULT NULL,
      captured_at DATETIME DEFAULT NULL,
      location_text VARCHAR(255) DEFAULT NULL,
      is_deleted TINYINT NOT NULL DEFAULT 0,
      created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
      updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
      PRIMARY KEY (id),
      KEY idx_media_patient_user_id (patient_user_id),
      KEY idx_media_uploader_user_id (uploader_user_id),
      KEY idx_media_asset_type (asset_type),
      KEY idx_media_created_at (created_at),
      CONSTRAINT fk_media_patient_user_id FOREIGN KEY (patient_user_id) REFERENCES user (id)
      ON UPDATE CASCADE ON DELETE RESTRICT,
      CONSTRAINT fk_media_uploader_user_id FOREIGN KEY (uploader_user_id) REFERENCES user (id)
      ON UPDATE CASCADE ON DELETE RESTRICT
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci
    """)

    op.execute("""
    CREATE TABLE IF NOT EXISTS cognitive_assessment_record (
      id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
      patient_user_id BIGINT UNSIGNED NOT NULL,
      assessor_user_id BIGINT UNSIGNED DEFAULT NULL,
      assessment_date DATETIME NOT NULL,
      assessment_source ENUM('MAILBOX_DIALOG','MANUAL_SCALE') NOT NULL DEFAULT 'MAILBOX_DIALOG',
      total_score DECIMAL(5,2) NOT NULL,
      orientation_score DECIMAL(5,2) DEFAULT NULL,
      memory_score DECIMAL(5,2) DEFAULT NULL,
      language_score DECIMAL(5,2) DEFAULT NULL,
      risk_level ENUM('LOW','MEDIUM','HIGH') NOT NULL,
      summary VARCHAR(1000) DEFAULT NULL,
      suggestion VARCHAR(1000) DEFAULT NULL,
      created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
      PRIMARY KEY (id),
      KEY idx_assessment_patient_user_id (patient_user_id),
      KEY idx_assessment_assessor_user_id (assessor_user_id),
      KEY idx_assessment_date (assessment_date),
      KEY idx_assessment_risk_level (risk_level),
      CONSTRAINT fk_assessment_patient_user_id FOREIGN KEY (patient_user_id) REFERENCES user (id)
      ON UPDATE CASCADE ON DELETE RESTRICT,
      CONSTRAINT fk_assessment_assessor_user_id FOREIGN KEY (assessor_user_id) REFERENCES user (id)
      ON UPDATE CASCADE ON DELETE SET NULL
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci
    """)


def downgrade() -> None:
    op.execute("DROP TABLE IF EXISTS cognitive_assessment_record")
    op.execute("DROP TABLE IF EXISTS media_asset")
    op.execute("DROP TABLE IF EXISTS user")
