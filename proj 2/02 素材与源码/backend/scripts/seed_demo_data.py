from datetime import datetime

from sqlalchemy.orm import Session

from app.core.security import hash_password
from app.db.mysql import SessionLocal
from app.models.cognitive_assessment import (
    AssessmentSource,
    CognitiveAssessmentRecord,
    RiskLevel,
)
from app.models.media_asset import AssetType, MediaAsset
from app.models.user import Gender, User, UserRole


def seed(db: Session) -> None:
    patient = db.query(User).filter(User.username == "patient_demo").first()
    caregiver = db.query(User).filter(User.username == "caregiver_demo").first()

    if patient is None:
        patient = User(
            username="patient_demo",
            password_hash=hash_password("12345678"),
            real_name="测试患者",
            phone=None,
            role=UserRole.PATIENT,
            gender=Gender.OTHER,
            status=1,
        )
        db.add(patient)
        db.flush()

    if caregiver is None:
        caregiver = User(
            username="caregiver_demo",
            password_hash=hash_password("12345678"),
            real_name="测试家属",
            phone=None,
            role=UserRole.CAREGIVER,
            gender=Gender.OTHER,
            patient_user_id=patient.id,
            status=1,
        )
        db.add(caregiver)
        db.flush()

    media_exists = db.query(MediaAsset).filter(MediaAsset.patient_user_id == patient.id).first()
    if media_exists is None:
        db.add(
            MediaAsset(
                patient_user_id=patient.id,
                uploader_user_id=caregiver.id,
                asset_type=AssetType.PHOTO,
                title="老家院子合影",
                description="春节家庭合影",
                file_path="/assets/photos/photo_0001.jpg",
                location_text="河南新野老宅",
                is_deleted=0,
            )
        )

    assessment_exists = db.query(CognitiveAssessmentRecord).filter(
        CognitiveAssessmentRecord.patient_user_id == patient.id
    ).first()
    if assessment_exists is None:
        db.add(
            CognitiveAssessmentRecord(
                patient_user_id=patient.id,
                assessor_user_id=caregiver.id,
                assessment_date=datetime.utcnow(),
                assessment_source=AssessmentSource.MAILBOX_DIALOG,
                total_score=78.0,
                orientation_score=25.0,
                memory_score=28.0,
                language_score=25.0,
                risk_level=RiskLevel.MEDIUM,
                summary="近期状态平稳，建议持续训练。",
                suggestion="每周保持3次回忆训练。",
            )
        )

    db.commit()


if __name__ == "__main__":
    session = SessionLocal()
    try:
        seed(session)
    finally:
        session.close()
