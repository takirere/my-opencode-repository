from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api.response_docs import ERROR_401, ERROR_403, ERROR_422, ERROR_500
from app.api.deps import CurrentUser, get_current_user, require_roles
from app.db.mysql import get_db
from app.models.user import UserRole
from app.repositories.user_repository import UserRepository
from app.schemas.auth import (
    CurrentUserResponse,
    LinkedPatientItem,
    LinkedPatientListResponse,
    LoginRequest,
    LoginResponse,
)
from app.services.auth_service import AuthService

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post(
    "/login",
    summary="Login with username and password",
    operation_id="authLogin",
    response_model=LoginResponse,
    responses={**ERROR_401, **ERROR_422, **ERROR_500},
)
def login(payload: LoginRequest, db: Session = Depends(get_db)) -> LoginResponse:
    login_result = AuthService(db).login(payload.username, payload.password)
    if login_result is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid credentials")
    token, user_id, role = login_result
    return LoginResponse(access_token=token, user_id=user_id, role=role)


@router.get(
    "/me",
    summary="Get current authenticated user",
    operation_id="authMe",
    response_model=CurrentUserResponse,
    responses={**ERROR_401, **ERROR_500},
)
def me(current_user: CurrentUser = Depends(get_current_user)) -> CurrentUserResponse:
    return CurrentUserResponse(user_id=current_user.id, username=current_user.username, role=current_user.role.value)


@router.get(
    "/linked-patients",
    summary="Get caregiver linked patients",
    operation_id="authLinkedPatients",
    response_model=LinkedPatientListResponse,
    responses={**ERROR_401, **ERROR_403, **ERROR_500},
)
def linked_patients(
    db: Session = Depends(get_db),
    current_user: CurrentUser = Depends(require_roles(UserRole.CAREGIVER)),
) -> LinkedPatientListResponse:
    patients = UserRepository(db).list_linked_patients(current_user.id)
    items = [
        LinkedPatientItem(user_id=item.id, username=item.username, real_name=item.real_name)
        for item in patients
    ]
    return LinkedPatientListResponse(items=items)
