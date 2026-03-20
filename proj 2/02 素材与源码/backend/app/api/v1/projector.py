from fastapi import APIRouter, Depends, Header, HTTPException, status
from sqlalchemy.orm import Session

from app.api.deps import CurrentUser, require_roles
from app.api.response_docs import ERROR_401, ERROR_403, ERROR_404, ERROR_422, ERROR_500
from app.core.config import settings
from app.db.mysql import get_db
from app.models.user import UserRole
from app.schemas.projector import (
    ProjectorCallbackRequest,
    ProjectorTaskCreateRequest,
    ProjectorTaskCreateResponse,
    ProjectorTaskStatusResponse,
    ProjectorTaskUpdateRequest,
)
from app.services.projector_service import ProjectorService

router = APIRouter(prefix="/projector", tags=["projector"])


@router.post(
    "/tasks",
    summary="Create projector generation task",
    operation_id="projectorCreateTask",
    response_model=ProjectorTaskCreateResponse,
    responses={**ERROR_401, **ERROR_403, **ERROR_422, **ERROR_500},
)
def create_projector_task(
    payload: ProjectorTaskCreateRequest,
    db: Session = Depends(get_db),
    current_user: CurrentUser = Depends(require_roles(UserRole.CAREGIVER, UserRole.PATIENT)),
) -> ProjectorTaskCreateResponse:
    if current_user.role == UserRole.PATIENT and current_user.id != payload.patient_user_id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Permission denied")
    return ProjectorService(db).create_task(current_user.id, payload)


@router.get(
    "/tasks/{task_id}",
    summary="Get projector task status",
    operation_id="projectorGetTask",
    response_model=ProjectorTaskStatusResponse,
    responses={**ERROR_401, **ERROR_403, **ERROR_404, **ERROR_500},
)
def get_projector_task(
    task_id: int,
    db: Session = Depends(get_db),
    current_user: CurrentUser = Depends(require_roles(UserRole.CAREGIVER, UserRole.PATIENT)),
) -> ProjectorTaskStatusResponse:
    if current_user.role == UserRole.PATIENT:
        patient_user_id = ProjectorService(db).get_task_patient_user_id(task_id)
        if patient_user_id is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Task not found")
        if current_user.id != patient_user_id:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Permission denied")

    result = ProjectorService(db).get_task_status(task_id)
    if result is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Task not found")
    return result


@router.post(
    "/tasks/{task_id}/status",
    summary="Update projector task status manually",
    operation_id="projectorUpdateTask",
    response_model=ProjectorTaskStatusResponse,
    responses={**ERROR_401, **ERROR_403, **ERROR_404, **ERROR_422, **ERROR_500},
)
def update_projector_task(
    task_id: int,
    payload: ProjectorTaskUpdateRequest,
    db: Session = Depends(get_db),
    current_user: CurrentUser = Depends(require_roles(UserRole.CAREGIVER, UserRole.PATIENT)),
) -> ProjectorTaskStatusResponse:
    if current_user.role == UserRole.PATIENT:
        patient_user_id = ProjectorService(db).get_task_patient_user_id(task_id)
        if patient_user_id is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Task not found")
        if current_user.id != patient_user_id:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Permission denied")

    result = ProjectorService(db).update_task(task_id, payload)
    if result is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Task not found")
    return result


@router.post(
    "/tasks/{task_id}/execute",
    summary="Execute projector task immediately (for acceptance)",
    operation_id="projectorExecuteTask",
    response_model=ProjectorTaskStatusResponse,
    responses={**ERROR_401, **ERROR_403, **ERROR_404, **ERROR_500},
)
def execute_projector_task(
    task_id: int,
    db: Session = Depends(get_db),
    current_user: CurrentUser = Depends(require_roles(UserRole.CAREGIVER, UserRole.PATIENT)),
) -> ProjectorTaskStatusResponse:
    if current_user.role == UserRole.PATIENT:
        patient_user_id = ProjectorService(db).get_task_patient_user_id(task_id)
        if patient_user_id is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Task not found")
        if current_user.id != patient_user_id:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Permission denied")

    result = ProjectorService(db).execute_task(task_id)
    if result is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Task not found")
    return result


@router.post(
    "/callback",
    summary="Receive external projector callback",
    operation_id="projectorCallback",
    response_model=ProjectorTaskStatusResponse,
    responses={**ERROR_401, **ERROR_404, **ERROR_422, **ERROR_500},
)
def projector_callback(
    payload: ProjectorCallbackRequest,
    db: Session = Depends(get_db),
    x_callback_token: str | None = Header(default=None, alias="X-Callback-Token"),
) -> ProjectorTaskStatusResponse:
    expected = settings.projector_callback_token
    if expected and x_callback_token != expected:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid callback token")

    return ProjectorService(db).apply_callback(
        task_id=payload.task_id,
        callback_status=payload.status,
        result_media_path=payload.result_media_path,
        error_message=payload.error_message,
    )
