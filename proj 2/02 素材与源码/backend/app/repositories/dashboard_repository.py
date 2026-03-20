from datetime import datetime

from sqlalchemy import case, func
from sqlalchemy.orm import Session

from app.models.cognitive_assessment import CognitiveAssessmentRecord
from app.models.dialog import DialogMessage, DialogSession, MessageRole, SessionStatus
from app.models.eval_snapshot import EvalSnapshot
from app.models.media_asset import MediaAsset
from app.models.projector_task import ProjectorTask, ProjectorTaskStatus
from app.models.user import User, UserRole


class DashboardRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def count_patients(self) -> int:
        return self.db.query(User).filter(User.role == UserRole.PATIENT).count()

    def count_media(self) -> int:
        return self.db.query(MediaAsset).count()

    def count_assessments(self) -> int:
        return self.db.query(CognitiveAssessmentRecord).count()

    def trend_by_day(self, patient_user_id: int):
        return (
            self.db.query(
                func.date(EvalSnapshot.created_at).label("d"),
                func.avg(EvalSnapshot.total_score).label("avg_total"),
                func.count(EvalSnapshot.id).label("cnt"),
            )
            .filter(EvalSnapshot.patient_user_id == patient_user_id)
            .group_by(func.date(EvalSnapshot.created_at))
            .order_by(func.date(EvalSnapshot.created_at).asc())
            .all()
        )

    def trend_by_week(self, patient_user_id: int):
        return (
            self.db.query(
                func.yearweek(EvalSnapshot.created_at).label("yw"),
                func.avg(EvalSnapshot.total_score).label("avg_total"),
                func.count(EvalSnapshot.id).label("cnt"),
            )
            .filter(EvalSnapshot.patient_user_id == patient_user_id)
            .group_by(func.yearweek(EvalSnapshot.created_at))
            .order_by(func.yearweek(EvalSnapshot.created_at).asc())
            .all()
        )

    def count_projector_by_status(self, status: ProjectorTaskStatus) -> int:
        return self.db.query(ProjectorTask).filter(ProjectorTask.status == status).count()

    def count_assistant_messages_like(self, keyword: str) -> int:
        return (
            self.db.query(DialogMessage)
            .filter(DialogMessage.role == MessageRole.ASSISTANT)
            .filter(DialogMessage.content.like(f"%{keyword}%"))
            .count()
        )

    def media_type_distribution(self, patient_user_id: int):
        return (
            self.db.query(MediaAsset.asset_type, func.count(MediaAsset.id).label("cnt"))
            .filter(MediaAsset.patient_user_id == patient_user_id)
            .group_by(MediaAsset.asset_type)
            .all()
        )

    def projector_status_distribution(self, patient_user_id: int):
        return (
            self.db.query(ProjectorTask.status, func.count(ProjectorTask.id).label("cnt"))
            .filter(ProjectorTask.patient_user_id == patient_user_id)
            .group_by(ProjectorTask.status)
            .all()
        )

    def calendar_daily_summary(self, patient_user_id: int, start: datetime, end: datetime):
        return (
            self.db.query(
                func.date(DialogSession.started_at).label("d"),
                func.count(DialogSession.id).label("session_count"),
                func.sum(case((DialogSession.status == SessionStatus.COMPLETED, 1), else_=0)).label(
                    "completed_count"
                ),
                func.avg(EvalSnapshot.total_score).label("avg_total"),
            )
            .outerjoin(EvalSnapshot, EvalSnapshot.session_id == DialogSession.id)
            .filter(
                DialogSession.patient_user_id == patient_user_id,
                DialogSession.started_at >= start,
                DialogSession.started_at < end,
            )
            .group_by(func.date(DialogSession.started_at))
            .order_by(func.date(DialogSession.started_at).asc())
            .all()
        )

    def day_messages(self, patient_user_id: int, start: datetime, end: datetime):
        return (
            self.db.query(DialogMessage)
            .join(DialogSession, DialogSession.id == DialogMessage.session_id)
            .filter(
                DialogSession.patient_user_id == patient_user_id,
                DialogMessage.created_at >= start,
                DialogMessage.created_at < end,
            )
            .order_by(DialogMessage.created_at.asc(), DialogMessage.id.asc())
            .all()
        )

    def day_scores(self, patient_user_id: int, start: datetime, end: datetime):
        return (
            self.db.query(EvalSnapshot)
            .filter(
                EvalSnapshot.patient_user_id == patient_user_id,
                EvalSnapshot.created_at >= start,
                EvalSnapshot.created_at < end,
            )
            .order_by(EvalSnapshot.created_at.asc(), EvalSnapshot.id.asc())
            .all()
        )

    def score_series(self, patient_user_id: int, start: datetime, end: datetime):
        return (
            self.db.query(
                func.date(EvalSnapshot.created_at).label("d"),
                func.avg(EvalSnapshot.total_score).label("avg_total"),
                func.count(EvalSnapshot.id).label("cnt"),
            )
            .filter(
                EvalSnapshot.patient_user_id == patient_user_id,
                EvalSnapshot.created_at >= start,
                EvalSnapshot.created_at < end,
            )
            .group_by(func.date(EvalSnapshot.created_at))
            .order_by(func.date(EvalSnapshot.created_at).asc())
            .all()
        )
