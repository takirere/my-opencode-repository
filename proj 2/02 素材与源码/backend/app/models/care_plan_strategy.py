from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Integer, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base


class CarePlanStrategy(Base):
    __tablename__ = "care_plan_strategy"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    patient_user_id: Mapped[int] = mapped_column(ForeignKey("user.id"), index=True)
    generated_by_user_id: Mapped[int | None] = mapped_column(ForeignKey("user.id"), index=True)
    week_index: Mapped[int] = mapped_column(Integer, default=1)
    strategy_prompt: Mapped[str] = mapped_column(Text)
    summary_note: Mapped[str | None] = mapped_column(String(1000))
    status: Mapped[str] = mapped_column(String(16), default="ACTIVE", index=True)
    llm_source: Mapped[str | None] = mapped_column(String(32))
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now(), onupdate=func.now())
