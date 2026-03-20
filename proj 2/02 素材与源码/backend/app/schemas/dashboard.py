from pydantic import BaseModel


class DashboardOverviewResponse(BaseModel):
    patient_count: int
    media_count: int
    assessment_count: int
    projector_success_count: int
    projector_failed_count: int
    llm_source_qwen_count: int
    llm_source_fallback_count: int


class TrendPoint(BaseModel):
    date: str
    avg_total_score: float
    session_count: int


class DashboardTrendResponse(BaseModel):
    patient_user_id: int
    granularity: str
    points: list[TrendPoint]


class DashboardDistributionItem(BaseModel):
    label: str
    value: int


class DashboardDistributionResponse(BaseModel):
    patient_user_id: int
    media_type_distribution: list[DashboardDistributionItem]
    projector_status_distribution: list[DashboardDistributionItem]


class CalendarDayItem(BaseModel):
    date: str
    session_count: int
    completed_session_count: int
    avg_total_score: float | None
    has_checkin: bool


class DashboardCalendarResponse(BaseModel):
    patient_user_id: int
    year: int
    month: int
    days: list[CalendarDayItem]


class DayMessageItem(BaseModel):
    id: int
    session_id: int
    role: str
    content: str
    created_at: str


class DayScoreItem(BaseModel):
    snapshot_id: int
    total_score: float
    memory_score: float
    orientation_score: float
    language_score: float
    mood_tag: str | None
    created_at: str


class DashboardDayDetailResponse(BaseModel):
    patient_user_id: int
    date: str
    session_count: int
    user_message_count: int
    assistant_message_count: int
    avg_total_score: float | None
    summary_text: str
    scores: list[DayScoreItem]
    messages: list[DayMessageItem]


class ScoreSeriesPoint(BaseModel):
    date: str
    avg_total_score: float
    session_count: int


class DashboardScoreSeriesResponse(BaseModel):
    patient_user_id: int
    days: int
    points: list[ScoreSeriesPoint]
