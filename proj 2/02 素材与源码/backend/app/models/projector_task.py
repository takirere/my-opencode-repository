from datetime import datetime
from enum import Enum

from sqlalchemy import DateTime, Enum as SqlEnum, ForeignKey, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base


class ProjectorTaskStatus(str, Enum):
    PENDING = "PENDING"
    RUNNING = "RUNNING"
    SUCCESS = "SUCCESS"
    FAILED = "FAILED"


class ProjectorTask(Base):
    __tablename__ = "projector_task"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    patient_user_id: Mapped[int] = mapped_column(ForeignKey("user.id"), index=True)
    media_asset_id: Mapped[int] = mapped_column(ForeignKey("media_asset.id"), index=True)
    created_by_user_id: Mapped[int] = mapped_column(ForeignKey("user.id"), index=True)
    status: Mapped[ProjectorTaskStatus] = mapped_column(
        SqlEnum(ProjectorTaskStatus), default=ProjectorTaskStatus.PENDING, index=True
    )
    prompt_text: Mapped[str | None] = mapped_column(Text)
    voice_name: Mapped[str | None] = mapped_column(String(64))
    result_media_path: Mapped[str | None] = mapped_column(String(500))
    error_message: Mapped[str | None] = mapped_column(String(500))
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now(), onupdate=func.now())
