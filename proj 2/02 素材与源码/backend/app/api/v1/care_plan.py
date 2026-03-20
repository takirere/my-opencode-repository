from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.api.deps import CurrentUser, require_roles
from app.api.response_docs import ERROR_401, ERROR_403, ERROR_404, ERROR_422, ERROR_500
from app.db.mysql import get_db
from app.models.user import UserRole
from app.schemas.care_plan import (
    CarePlanBootstrapRequest,
    CarePlanBootstrapResponse,
    CarePlanCurrentResponse,
    CarePlanProfileResponse,
    CarePlanProfileSaveRequest,
    CarePlanProfileSaveResponse,
    CarePlanWeeklyRefreshRequest,
    CarePlanWeeklyRefreshResponse,
)
from app.services.care_plan_service import CarePlanService

router = APIRouter(prefix="/care-plan", tags=["care-plan"])


@router.post(
    "/profile",
    summary="Save or update patient profile only",
    operation_id="carePlanSaveProfile",
    response_model=CarePlanProfileSaveResponse,
    responses={**ERROR_401, **ERROR_403, **ERROR_422, **ERROR_500},
)
def save_care_plan_profile(
    payload: CarePlanProfileSaveRequest,
    db: Session = Depends(get_db),
    current_user: CurrentUser = Depends(require_roles(UserRole.CAREGIVER)),
) -> CarePlanProfileSaveResponse:
    return CarePlanService(db).save_profile(caregiver_user_id=current_user.id, payload=payload)


@router.get(
    "/profile",
    summary="Get patient profile",
    operation_id="carePlanGetProfile",
    response_model=CarePlanProfileResponse,
    responses={**ERROR_401, **ERROR_403, **ERROR_422, **ERROR_500},
)
def get_care_plan_profile(
    patient_user_id: int = Query(..., ge=1),
    db: Session = Depends(get_db),
    current_user: CurrentUser = Depends(require_roles(UserRole.CAREGIVER, UserRole.PATIENT)),
) -> CarePlanProfileResponse:
    if current_user.role == UserRole.PATIENT and current_user.id != patient_user_id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Permission denied")
    return CarePlanService(db).get_profile(patient_user_id=patient_user_id)


@router.post(
    "/bootstrap",
    summary="Save patient profile and generate initial strategy",
    operation_id="carePlanBootstrap",
    response_model=CarePlanBootstrapResponse,
    responses={**ERROR_401, **ERROR_403, **ERROR_422, **ERROR_500},
)
def bootstrap_care_plan(
    payload: CarePlanBootstrapRequest,
    db: Session = Depends(get_db),
    current_user: CurrentUser = Depends(require_roles(UserRole.CAREGIVER)),
) -> CarePlanBootstrapResponse:
    return CarePlanService(db).bootstrap_profile_and_strategy(
        caregiver_user_id=current_user.id,
        payload=payload,
    )


@router.post(
    "/weekly-refresh",
    summary="Analyze last week and generate next strategy",
    operation_id="carePlanWeeklyRefresh",
    response_model=CarePlanWeeklyRefreshResponse,
    responses={**ERROR_401, **ERROR_403, **ERROR_404, **ERROR_422, **ERROR_500},
)
def refresh_weekly_care_plan(
    payload: CarePlanWeeklyRefreshRequest,
    db: Session = Depends(get_db),
    current_user: CurrentUser = Depends(require_roles(UserRole.CAREGIVER)),
) -> CarePlanWeeklyRefreshResponse:
    try:
        return CarePlanService(db).refresh_weekly_strategy(
            trigger_user_id=current_user.id,
            payload=payload,
        )
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc


@router.get(
    "/current",
    summary="Get current active strategy prompt",
    operation_id="carePlanCurrent",
    response_model=CarePlanCurrentResponse,
    responses={**ERROR_401, **ERROR_403, **ERROR_422, **ERROR_500},
)
def get_current_strategy(
    patient_user_id: int = Query(..., ge=1),
    db: Session = Depends(get_db),
    current_user: CurrentUser = Depends(require_roles(UserRole.CAREGIVER, UserRole.PATIENT)),
) -> CarePlanCurrentResponse:
    if current_user.role == UserRole.PATIENT and current_user.id != patient_user_id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Permission denied")
    return CarePlanService(db).get_current_strategy(patient_user_id=patient_user_id)
