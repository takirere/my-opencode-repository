from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Numeric, String, func
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base


class EvalSnapshot(Base):
    __tablename__ = "eval_snapshot"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    patient_user_id: Mapped[int] = mapped_column(ForeignKey("user.id"), index=True)
    session_id: Mapped[int | None] = mapped_column(ForeignKey("dialog_session.id"), index=True)
    source: Mapped[str] = mapped_column(String(32), default="MAILBOX")
    memory_score: Mapped[float] = mapped_column(Numeric(5, 2))
    orientation_score: Mapped[float] = mapped_column(Numeric(5, 2))
    language_score: Mapped[float] = mapped_column(Numeric(5, 2))
    total_score: Mapped[float] = mapped_column(Numeric(5, 2), index=True)
    mood_tag: Mapped[str | None] = mapped_column(String(32))
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now(), index=True)
