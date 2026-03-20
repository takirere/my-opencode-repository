from datetime import datetime

from pydantic import BaseModel, Field


class ProjectorTaskCreateRequest(BaseModel):
    patient_user_id: int = Field(ge=1)
    media_asset_id: int = Field(ge=1)
    prompt_text: str | None = Field(default=None, max_length=1000)
    voice_name: str | None = Field(default="zh-CN-XiaoxiaoNeural", max_length=64)


class ProjectorTaskCreateResponse(BaseModel):
    task_id: int
    status: str
    mode: str
    callback_endpoint: str


class ProjectorTaskUpdateRequest(BaseModel):
    status: str = Field(pattern="^(SUCCESS|FAILED)$")
    result_media_path: str | None = Field(default=None, max_length=500)
    error_message: str | None = Field(default=None, max_length=500)


class ProjectorTaskStatusResponse(BaseModel):
    task_id: int
    status: str
    result_media_path: str | None
    error_message: str | None
    updated_at: datetime


class ProjectorCallbackRequest(BaseModel):
    task_id: int = Field(ge=1)
    status: str = Field(pattern="^(SUCCESS|FAILED)$")
    result_media_path: str | None = Field(default=None, max_length=500)
    error_message: str | None = Field(default=None, max_length=500)
