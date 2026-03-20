from datetime import datetime

from pydantic import BaseModel, Field


class CarePlanBootstrapRequest(BaseModel):
    patient_user_id: int = Field(ge=1)
    profile_text: str = Field(min_length=10, max_length=5000)


class CarePlanProfileSaveRequest(BaseModel):
    patient_user_id: int = Field(ge=1)
    profile_text: str = Field(min_length=10, max_length=5000)


class CarePlanProfileItem(BaseModel):
    patient_user_id: int
    caregiver_user_id: int
    profile_text: str
    created_at: datetime
    updated_at: datetime


class CarePlanProfileResponse(BaseModel):
    profile: CarePlanProfileItem | None


class CarePlanProfileSaveResponse(BaseModel):
    profile: CarePlanProfileItem


class CarePlanStrategyItem(BaseModel):
    strategy_id: int
    patient_user_id: int
    week_index: int
    strategy_prompt: str
    summary_note: str | None
    llm_source: str | None
    status: str
    created_at: datetime
    updated_at: datetime


class CarePlanBootstrapResponse(BaseModel):
    profile_saved: bool = True
    strategy: CarePlanStrategyItem


class CarePlanWeeklyRefreshRequest(BaseModel):
    patient_user_id: int = Field(ge=1)
    days: int = Field(default=7, ge=1, le=30)


class CarePlanWeeklyMetrics(BaseModel):
    user_message_count: int
    session_count: int
    avg_total_score: float
    latest_total_score: float | None


class CarePlanWeeklyRefreshResponse(BaseModel):
    metrics: CarePlanWeeklyMetrics
    strategy: CarePlanStrategyItem


class CarePlanCurrentResponse(BaseModel):
    strategy: CarePlanStrategyItem | None
