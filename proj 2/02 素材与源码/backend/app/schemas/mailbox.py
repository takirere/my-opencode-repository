from datetime import datetime

from pydantic import BaseModel, Field


class MailboxSessionCreateRequest(BaseModel):
    patient_user_id: int = Field(ge=1)


class MailboxSessionCreateResponse(BaseModel):
    session_id: int
    status: str


class MailboxMessageRequest(BaseModel):
    content: str = Field(min_length=1, max_length=2000)
    response_ms: int | None = Field(default=None, ge=0)
    voice_name: str | None = Field(default=None, min_length=1, max_length=64)


class MailboxMessageResponse(BaseModel):
    message_id: int
    assistant_reply: str
    reply_source: str = "mock"
    assistant_audio_url: str | None = None
    tts_source: str | None = None


class MailboxASRResponse(BaseModel):
    text: str
    source: str = "mock"
    note: str = ""


class MailboxCompleteResponse(BaseModel):
    session_id: int
    status: str
    snapshot_id: int


class MailboxSessionDetailResponse(BaseModel):
    session_id: int
    patient_user_id: int
    status: str
    started_at: datetime
    ended_at: datetime | None
    messages: list[dict]


class MailboxSessionListItem(BaseModel):
    session_id: int
    status: str
    started_at: datetime
    ended_at: datetime | None
    message_count: int


class MailboxSessionListResponse(BaseModel):
    total: int
    items: list[MailboxSessionListItem]
