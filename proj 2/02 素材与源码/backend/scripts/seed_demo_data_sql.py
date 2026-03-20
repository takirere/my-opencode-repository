import hashlib
from datetime import datetime

import pymysql


def make_password_hash(password: str) -> str:
    digest = hashlib.sha256(password.encode("utf-8")).hexdigest()
    return f"sha256${digest}"


def main() -> None:
    conn = pymysql.connect(
        host="127.0.0.1",
        port=3306,
        user="root",
        password="root",
        database="echoes_of_time",
        autocommit=True,
    )
    try:
        with conn.cursor() as cur:
            cur.execute("SELECT id FROM user WHERE username=%s", ("patient_demo",))
            row = cur.fetchone()
            if row:
                patient_id = row[0]
            else:
                cur.execute(
                    """
                    INSERT INTO user (username, password_hash, real_name, role, gender, status)
                    VALUES (%s, %s, %s, 'PATIENT', 'OTHER', 1)
                    """,
                    ("patient_demo", make_password_hash("12345678"), "测试患者"),
                )
                patient_id = cur.lastrowid

            cur.execute("SELECT id FROM user WHERE username=%s", ("caregiver_demo",))
            row = cur.fetchone()
            if row:
                caregiver_id = row[0]
            else:
                cur.execute(
                    """
                    INSERT INTO user (username, password_hash, real_name, role, gender, status, patient_user_id)
                    VALUES (%s, %s, %s, 'CAREGIVER', 'OTHER', 1, %s)
                    """,
                    ("caregiver_demo", make_password_hash("12345678"), "测试家属", patient_id),
                )
                caregiver_id = cur.lastrowid

            cur.execute("SELECT id FROM media_asset WHERE patient_user_id=%s LIMIT 1", (patient_id,))
            if cur.fetchone() is None:
                cur.execute(
                    """
                    INSERT INTO media_asset (
                      patient_user_id, uploader_user_id, asset_type, title, description,
                      file_path, location_text, is_deleted
                    ) VALUES (%s, %s, 'PHOTO', %s, %s, %s, %s, 0)
                    """,
                    (
                        patient_id,
                        caregiver_id,
                        "老家院子合影",
                        "春节家庭合影",
                        "/assets/photos/photo_0001.jpg",
                        "河南新野老宅",
                    ),
                )

            cur.execute("SELECT id FROM cognitive_assessment_record WHERE patient_user_id=%s LIMIT 1", (patient_id,))
            if cur.fetchone() is None:
                cur.execute(
                    """
                    INSERT INTO cognitive_assessment_record (
                      patient_user_id, assessor_user_id, assessment_date, assessment_source,
                      total_score, orientation_score, memory_score, language_score,
                      risk_level, summary, suggestion
                    ) VALUES (%s, %s, %s, 'MAILBOX_DIALOG', %s, %s, %s, %s, 'MEDIUM', %s, %s)
                    """,
                    (
                        patient_id,
                        caregiver_id,
                        datetime.utcnow(),
                        78.0,
                        25.0,
                        28.0,
                        25.0,
                        "近期状态平稳，建议持续训练。",
                        "每周保持3次回忆训练。",
                    ),
                )

        print("Seed done.")
    finally:
        conn.close()


if __name__ == "__main__":
    main()
