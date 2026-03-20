from datetime import datetime

from sqlalchemy import and_
from sqlalchemy.orm import Session

from app.models.care_plan_strategy import CarePlanStrategy
from app.models.dialog import DialogMessage, DialogSession, MessageRole
from app.models.eval_snapshot import EvalSnapshot
from app.models.patient_profile import PatientProfile


class CarePlanRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def upsert_patient_profile(self, patient_user_id: int, caregiver_user_id: int, profile_text: str) -> PatientProfile:
        row = self.get_patient_profile(patient_user_id)
        if row is None:
            row = PatientProfile(
                patient_user_id=patient_user_id,
                caregiver_user_id=caregiver_user_id,
                profile_text=profile_text,
            )
            self.db.add(row)
        else:
            row.caregiver_user_id = caregiver_user_id
            row.profile_text = profile_text
        self.db.commit()
        self.db.refresh(row)
        return row

    def get_patient_profile(self, patient_user_id: int) -> PatientProfile | None:
        return (
            self.db.query(PatientProfile)
            .filter(PatientProfile.patient_user_id == patient_user_id)
            .first()
        )

    def get_latest_strategy(self, patient_user_id: int) -> CarePlanStrategy | None:
        return (
            self.db.query(CarePlanStrategy)
            .filter(CarePlanStrategy.patient_user_id == patient_user_id)
            .order_by(CarePlanStrategy.week_index.desc(), CarePlanStrategy.id.desc())
            .first()
        )

    def create_strategy(
        self,
        *,
        patient_user_id: int,
        generated_by_user_id: int | None,
        week_index: int,
        strategy_prompt: str,
        summary_note: str | None,
        llm_source: str | None,
    ) -> CarePlanStrategy:
        self.db.query(CarePlanStrategy).filter(
            CarePlanStrategy.patient_user_id == patient_user_id,
            CarePlanStrategy.status == "ACTIVE",
        ).update({"status": "ARCHIVED"}, synchronize_session=False)

        row = CarePlanStrategy(
            patient_user_id=patient_user_id,
            generated_by_user_id=generated_by_user_id,
            week_index=week_index,
            strategy_prompt=strategy_prompt,
            summary_note=summary_note,
            status="ACTIVE",
            llm_source=llm_source,
        )
        self.db.add(row)
        self.db.commit()
        self.db.refresh(row)
        return row

    def list_recent_messages_for_patient(
        self,
        patient_user_id: int,
        since: datetime,
    ) -> list[DialogMessage]:
        return (
            self.db.query(DialogMessage)
            .join(DialogSession, DialogSession.id == DialogMessage.session_id)
            .filter(
                DialogSession.patient_user_id == patient_user_id,
                DialogMessage.created_at >= since,
            )
            .order_by(DialogMessage.id.asc())
            .all()
        )

    def list_recent_snapshots_for_patient(self, patient_user_id: int, since: datetime) -> list[EvalSnapshot]:
        return (
            self.db.query(EvalSnapshot)
            .filter(
                and_(
                    EvalSnapshot.patient_user_id == patient_user_id,
                    EvalSnapshot.created_at >= since,
                )
            )
            .order_by(EvalSnapshot.created_at.asc())
            .all()
        )

    def count_user_messages_since(self, patient_user_id: int, since: datetime) -> int:
        return (
            self.db.query(DialogMessage)
            .join(DialogSession, DialogSession.id == DialogMessage.session_id)
            .filter(
                DialogSession.patient_user_id == patient_user_id,
                DialogMessage.role == MessageRole.USER,
                DialogMessage.created_at >= since,
            )
            .count()
        )
