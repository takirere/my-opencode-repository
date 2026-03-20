from datetime import date

from fastapi import APIRouter, Depends
from fastapi import Query
from sqlalchemy.orm import Session

from app.api.deps import CurrentUser, require_roles
from app.api.response_docs import ERROR_401, ERROR_403, ERROR_422, ERROR_500
from app.db.mysql import get_db
from app.models.user import UserRole
from app.schemas.dashboard import (
    DashboardCalendarResponse,
    DashboardDayDetailResponse,
    DashboardDistributionResponse,
    DashboardOverviewResponse,
    DashboardScoreSeriesResponse,
    DashboardTrendResponse,
)
from app.services.dashboard_service import DashboardService

router = APIRouter(prefix="/dashboard", tags=["dashboard"])


@router.get(
    "/overview",
    summary="Get dashboard overview counters",
    operation_id="dashboardOverview",
    response_model=DashboardOverviewResponse,
    responses={**ERROR_401, **ERROR_403, **ERROR_500},
)
def get_dashboard_overview(
    db: Session = Depends(get_db),
    _: CurrentUser = Depends(require_roles(UserRole.CAREGIVER)),
) -> DashboardOverviewResponse:
    return DashboardService(db).get_overview()


@router.get(
    "/trend",
    summary="Get dashboard trend by day or week",
    operation_id="dashboardTrend",
    response_model=DashboardTrendResponse,
    responses={**ERROR_401, **ERROR_403, **ERROR_422, **ERROR_500},
)
def get_dashboard_trend(
    patient_user_id: int = Query(..., ge=1),
    granularity: str = Query(default="day", pattern="^(day|week)$"),
    db: Session = Depends(get_db),
    _: CurrentUser = Depends(require_roles(UserRole.CAREGIVER)),
) -> DashboardTrendResponse:
    return DashboardService(db).get_trend(patient_user_id=patient_user_id, granularity=granularity)


@router.get(
    "/distribution",
    summary="Get media and projector distribution",
    operation_id="dashboardDistribution",
    response_model=DashboardDistributionResponse,
    responses={**ERROR_401, **ERROR_403, **ERROR_422, **ERROR_500},
)
def get_dashboard_distribution(
    patient_user_id: int = Query(..., ge=1),
    db: Session = Depends(get_db),
    _: CurrentUser = Depends(require_roles(UserRole.CAREGIVER)),
) -> DashboardDistributionResponse:
    return DashboardService(db).get_distribution(patient_user_id=patient_user_id)


@router.get(
    "/calendar",
    summary="Get monthly check-in calendar",
    operation_id="dashboardCalendar",
    response_model=DashboardCalendarResponse,
    responses={**ERROR_401, **ERROR_403, **ERROR_422, **ERROR_500},
)
def get_dashboard_calendar(
    patient_user_id: int = Query(..., ge=1),
    year: int = Query(..., ge=2000, le=2100),
    month: int = Query(..., ge=1, le=12),
    db: Session = Depends(get_db),
    _: CurrentUser = Depends(require_roles(UserRole.CAREGIVER)),
) -> DashboardCalendarResponse:
    return DashboardService(db).get_calendar(patient_user_id=patient_user_id, year=year, month=month)


@router.get(
    "/day-detail",
    summary="Get one day chat and score detail",
    operation_id="dashboardDayDetail",
    response_model=DashboardDayDetailResponse,
    responses={**ERROR_401, **ERROR_403, **ERROR_422, **ERROR_500},
)
def get_dashboard_day_detail(
    patient_user_id: int = Query(..., ge=1),
    target_date: date = Query(...),
    db: Session = Depends(get_db),
    _: CurrentUser = Depends(require_roles(UserRole.CAREGIVER)),
) -> DashboardDayDetailResponse:
    return DashboardService(db).get_day_detail(patient_user_id=patient_user_id, target_day=target_date)


@router.get(
    "/score-series",
    summary="Get score series for trend chart",
    operation_id="dashboardScoreSeries",
    response_model=DashboardScoreSeriesResponse,
    responses={**ERROR_401, **ERROR_403, **ERROR_422, **ERROR_500},
)
def get_dashboard_score_series(
    patient_user_id: int = Query(..., ge=1),
    days: int = Query(default=90, ge=7, le=365),
    db: Session = Depends(get_db),
    _: CurrentUser = Depends(require_roles(UserRole.CAREGIVER)),
) -> DashboardScoreSeriesResponse:
    return DashboardService(db).get_score_series(patient_user_id=patient_user_id, days=days)
