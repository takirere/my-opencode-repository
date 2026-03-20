from datetime import datetime
from enum import Enum

from sqlalchemy import DateTime, Enum as SqlEnum, ForeignKey, Numeric, String, func
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base


class RiskLevel(str, Enum):
    LOW = "LOW"
    MEDIUM = "MEDIUM"
    HIGH = "HIGH"


class AssessmentSource(str, Enum):
    MAILBOX_DIALOG = "MAILBOX_DIALOG"
    MANUAL_SCALE = "MANUAL_SCALE"


class CognitiveAssessmentRecord(Base):
    __tablename__ = "cognitive_assessment_record"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    patient_user_id: Mapped[int] = mapped_column(ForeignKey("user.id"), index=True)
    assessor_user_id: Mapped[int | None] = mapped_column(ForeignKey("user.id"), index=True)
    assessment_date: Mapped[datetime] = mapped_column(DateTime, index=True)
    assessment_source: Mapped[AssessmentSource] = mapped_column(
        SqlEnum(AssessmentSource), default=AssessmentSource.MAILBOX_DIALOG
    )
    total_score: Mapped[float] = mapped_column(Numeric(5, 2))
    orientation_score: Mapped[float | None] = mapped_column(Numeric(5, 2))
    memory_score: Mapped[float | None] = mapped_column(Numeric(5, 2))
    language_score: Mapped[float | None] = mapped_column(Numeric(5, 2))
    risk_level: Mapped[RiskLevel] = mapped_column(SqlEnum(RiskLevel), index=True)
    summary: Mapped[str | None] = mapped_column(String(1000))
    suggestion: Mapped[str | None] = mapped_column(String(1000))
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
