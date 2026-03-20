from datetime import date, datetime, timedelta

from sqlalchemy.orm import Session

from app.models.dialog import MessageRole
from app.models.projector_task import ProjectorTaskStatus
from app.repositories.dashboard_repository import DashboardRepository
from app.schemas.dashboard import (
    CalendarDayItem,
    DashboardCalendarResponse,
    DashboardDayDetailResponse,
    DashboardDistributionItem,
    DashboardDistributionResponse,
    DashboardOverviewResponse,
    DashboardScoreSeriesResponse,
    DashboardTrendResponse,
    DayMessageItem,
    DayScoreItem,
    ScoreSeriesPoint,
    TrendPoint,
)


class DashboardService:
    def __init__(self, db: Session) -> None:
        self.repo = DashboardRepository(db)

    def get_overview(self) -> DashboardOverviewResponse:
        projector_success_count = self.repo.count_projector_by_status(ProjectorTaskStatus.SUCCESS)
        projector_failed_count = self.repo.count_projector_by_status(ProjectorTaskStatus.FAILED)
        llm_source_qwen_count = self.repo.count_assistant_messages_like("[source:qwen]")
        llm_source_fallback_count = self.repo.count_assistant_messages_like("[source:fallback]")

        return DashboardOverviewResponse(
            patient_count=self.repo.count_patients(),
            media_count=self.repo.count_media(),
            assessment_count=self.repo.count_assessments(),
            projector_success_count=projector_success_count,
            projector_failed_count=projector_failed_count,
            llm_source_qwen_count=llm_source_qwen_count,
            llm_source_fallback_count=llm_source_fallback_count,
        )

    def get_trend(self, patient_user_id: int, granularity: str) -> DashboardTrendResponse:
        if granularity == "week":
            rows = self.repo.trend_by_week(patient_user_id)
            points = [
                TrendPoint(
                    date=str(row[0]),
                    avg_total_score=round(float(row[1] or 0.0), 2),
                    session_count=int(row[2] or 0),
                )
                for row in rows
            ]
        else:
            rows = self.repo.trend_by_day(patient_user_id)
            points = [
                TrendPoint(
                    date=str(row[0]),
                    avg_total_score=round(float(row[1] or 0.0), 2),
                    session_count=int(row[2] or 0),
                )
                for row in rows
            ]

        return DashboardTrendResponse(patient_user_id=patient_user_id, granularity=granularity, points=points)

    def get_distribution(self, patient_user_id: int) -> DashboardDistributionResponse:
        media_rows = self.repo.media_type_distribution(patient_user_id)
        projector_rows = self.repo.projector_status_distribution(patient_user_id)

        media_items = [DashboardDistributionItem(label=str(row[0]), value=int(row[1] or 0)) for row in media_rows]
        projector_items = [
            DashboardDistributionItem(label=str(row[0]), value=int(row[1] or 0)) for row in projector_rows
        ]

        for item in media_items:
            if item.label.startswith("AssetType."):
                item.label = item.label.split(".", 1)[1]
        for item in projector_items:
            if item.label.startswith("ProjectorTaskStatus."):
                item.label = item.label.split(".", 1)[1]

        return DashboardDistributionResponse(
            patient_user_id=patient_user_id,
            media_type_distribution=media_items,
            projector_status_distribution=projector_items,
        )

    @staticmethod
    def _month_bounds(year: int, month: int) -> tuple[datetime, datetime]:
        start = datetime(year, month, 1)
        if month == 12:
            end = datetime(year + 1, 1, 1)
        else:
            end = datetime(year, month + 1, 1)
        return start, end

    @staticmethod
    def _day_bounds(day: date) -> tuple[datetime, datetime]:
        start = datetime(day.year, day.month, day.day)
        end = start + timedelta(days=1)
        return start, end

    def get_calendar(self, patient_user_id: int, year: int, month: int) -> DashboardCalendarResponse:
        start, end = self._month_bounds(year, month)
        rows = self.repo.calendar_daily_summary(patient_user_id, start, end)
        items = []
        for row in rows:
            avg_total = float(row[3]) if row[3] is not None else None
            items.append(
                CalendarDayItem(
                    date=str(row[0]),
                    session_count=int(row[1] or 0),
                    completed_session_count=int(row[2] or 0),
                    avg_total_score=round(avg_total, 2) if avg_total is not None else None,
                    has_checkin=int(row[1] or 0) > 0,
                )
            )

        return DashboardCalendarResponse(
            patient_user_id=patient_user_id,
            year=year,
            month=month,
            days=items,
        )

    def get_day_detail(self, patient_user_id: int, target_day: date) -> DashboardDayDetailResponse:
        start, end = self._day_bounds(target_day)
        messages = self.repo.day_messages(patient_user_id, start, end)
        scores = self.repo.day_scores(patient_user_id, start, end)

        user_message_count = sum(1 for m in messages if m.role == MessageRole.USER)
        assistant_message_count = sum(1 for m in messages if m.role == MessageRole.ASSISTANT)

        score_values = [float(s.total_score) for s in scores]
        avg_total = round(sum(score_values) / len(score_values), 2) if score_values else None

        if avg_total is None:
            summary = "当日暂无评分记录，可先完成一次训练。"
        elif avg_total >= 80:
            summary = "当日状态较稳定，建议继续维持熟悉话题回忆训练。"
        elif avg_total >= 60:
            summary = "当日表现中等，建议增加提示词和图片辅助回忆。"
        else:
            summary = "当日分数偏低，建议降低问题难度并增加情绪支持。"

        session_ids = {m.session_id for m in messages}

        return DashboardDayDetailResponse(
            patient_user_id=patient_user_id,
            date=str(target_day),
            session_count=len(session_ids),
            user_message_count=user_message_count,
            assistant_message_count=assistant_message_count,
            avg_total_score=avg_total,
            summary_text=summary,
            scores=[
                DayScoreItem(
                    snapshot_id=s.id,
                    total_score=round(float(s.total_score), 2),
                    memory_score=round(float(s.memory_score), 2),
                    orientation_score=round(float(s.orientation_score), 2),
                    language_score=round(float(s.language_score), 2),
                    mood_tag=s.mood_tag,
                    created_at=s.created_at.isoformat(),
                )
                for s in scores
            ],
            messages=[
                DayMessageItem(
                    id=m.id,
                    session_id=m.session_id,
                    role=m.role.value,
                    content=m.content,
                    created_at=m.created_at.isoformat(),
                )
                for m in messages
            ],
        )

    def get_score_series(self, patient_user_id: int, days: int) -> DashboardScoreSeriesResponse:
        end = datetime.utcnow() + timedelta(days=1)
        start = end - timedelta(days=days)
        rows = self.repo.score_series(patient_user_id, start, end)
        points = [
            ScoreSeriesPoint(
                date=str(row[0]),
                avg_total_score=round(float(row[1] or 0.0), 2),
                session_count=int(row[2] or 0),
            )
            for row in rows
        ]
        return DashboardScoreSeriesResponse(patient_user_id=patient_user_id, days=days, points=points)
