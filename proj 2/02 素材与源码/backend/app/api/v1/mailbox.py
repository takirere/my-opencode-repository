from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile, status
from sqlalchemy.orm import Session

from app.api.deps import CurrentUser, require_roles
from app.api.response_docs import ERROR_401, ERROR_403, ERROR_404, ERROR_422, ERROR_500
from app.db.mysql import get_db
from app.models.user import UserRole
from app.schemas.mailbox import (
    MailboxASRResponse,
    MailboxCompleteResponse,
    MailboxMessageRequest,
    MailboxMessageResponse,
    MailboxSessionCreateRequest,
    MailboxSessionCreateResponse,
    MailboxSessionListResponse,
    MailboxSessionDetailResponse,
)
from app.services.asr_service import ASRService
from app.services.mailbox_service import MailboxService

router = APIRouter(prefix="/mailbox", tags=["mailbox"])


@router.post(
    "/sessions",
    summary="Create mailbox dialog session",
    operation_id="mailboxCreateSession",
    response_model=MailboxSessionCreateResponse,
    responses={**ERROR_401, **ERROR_403, **ERROR_422, **ERROR_500},
)
def create_session(
    payload: MailboxSessionCreateRequest,
    db: Session = Depends(get_db),
    current_user: CurrentUser = Depends(require_roles(UserRole.CAREGIVER, UserRole.PATIENT)),
) -> MailboxSessionCreateResponse:
    if current_user.role == UserRole.PATIENT and current_user.id != payload.patient_user_id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Permission denied")
    return MailboxService(db).create_session(current_user.id, payload)


@router.post(
    "/sessions/{session_id}/messages",
    summary="Send mailbox message and get assistant reply",
    operation_id="mailboxSendMessage",
    response_model=MailboxMessageResponse,
    responses={**ERROR_401, **ERROR_403, **ERROR_404, **ERROR_422, **ERROR_500},
)
def send_message(
    session_id: int,
    payload: MailboxMessageRequest,
    db: Session = Depends(get_db),
    current_user: CurrentUser = Depends(require_roles(UserRole.CAREGIVER, UserRole.PATIENT)),
) -> MailboxMessageResponse:
    try:
        if current_user.role == UserRole.PATIENT:
            detail = MailboxService(db).get_session_detail(session_id)
            if current_user.id != detail.patient_user_id:
                raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Permission denied")
        return MailboxService(db).add_user_message(session_id, payload)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc


@router.post(
    "/asr",
    summary="Transcribe uploaded speech to text",
    operation_id="mailboxSpeechToText",
    response_model=MailboxASRResponse,
    responses={**ERROR_401, **ERROR_403, **ERROR_422, **ERROR_500},
)
def speech_to_text(
    file: UploadFile = File(...),
    _: CurrentUser = Depends(require_roles(UserRole.CAREGIVER, UserRole.PATIENT)),
) -> MailboxASRResponse:
    result = ASRService.transcribe_upload(file)
    return MailboxASRResponse(text=result["text"], source=result["source"], note=result["note"])


@router.post(
    "/sessions/{session_id}/complete",
    summary="Complete mailbox session and generate snapshot",
    operation_id="mailboxCompleteSession",
    response_model=MailboxCompleteResponse,
    responses={**ERROR_401, **ERROR_403, **ERROR_404, **ERROR_500},
)
def complete_session(
    session_id: int,
    db: Session = Depends(get_db),
    current_user: CurrentUser = Depends(require_roles(UserRole.CAREGIVER, UserRole.PATIENT)),
) -> MailboxCompleteResponse:
    try:
        if current_user.role == UserRole.PATIENT:
            detail = MailboxService(db).get_session_detail(session_id)
            if current_user.id != detail.patient_user_id:
                raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Permission denied")
        return MailboxService(db).complete_session(session_id)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc


@router.get(
    "/sessions",
    summary="List mailbox sessions by patient",
    operation_id="mailboxListSessions",
    response_model=MailboxSessionListResponse,
    responses={**ERROR_401, **ERROR_403, **ERROR_422, **ERROR_500},
)
def list_sessions(
    patient_user_id: int = Query(..., ge=1),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db),
    current_user: CurrentUser = Depends(require_roles(UserRole.CAREGIVER, UserRole.PATIENT)),
) -> MailboxSessionListResponse:
    if current_user.role == UserRole.PATIENT and current_user.id != patient_user_id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Permission denied")
    return MailboxService(db).list_sessions(patient_user_id=patient_user_id, page=page, page_size=page_size)


@router.get(
    "/sessions/{session_id}",
    summary="Get mailbox session detail",
    operation_id="mailboxGetSession",
    response_model=MailboxSessionDetailResponse,
    responses={**ERROR_401, **ERROR_403, **ERROR_404, **ERROR_500},
)
def get_session(
    session_id: int,
    db: Session = Depends(get_db),
    current_user: CurrentUser = Depends(require_roles(UserRole.CAREGIVER, UserRole.PATIENT)),
) -> MailboxSessionDetailResponse:
    try:
        detail = MailboxService(db).get_session_detail(session_id)
        if current_user.role == UserRole.PATIENT and current_user.id != detail.patient_user_id:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Permission denied")
        return detail
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
