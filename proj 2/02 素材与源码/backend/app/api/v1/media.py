import logging

from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile, status
from sqlalchemy.orm import Session

from app.api.deps import CurrentUser, require_roles
from app.api.response_docs import ERROR_401, ERROR_403, ERROR_422, ERROR_500
from app.db.mysql import get_db
from app.models.user import UserRole
from app.schemas.graph import GraphRelationUpsertRequest
from app.schemas.media import (
    MediaAssetCreateRequest,
    MediaAssetCreateResponse,
    MediaAssetListResponse,
    MediaUploadResponse,
)
from app.services.graph_service import GraphService
from app.services.media_service import MediaService
from app.services.storage_service import StorageService
from app.db.neo4j import driver

router = APIRouter(prefix="/media", tags=["media"])
logger = logging.getLogger("eot.api")


@router.get(
    "",
    summary="List media assets by patient",
    operation_id="mediaList",
    response_model=MediaAssetListResponse,
    responses={**ERROR_401, **ERROR_403, **ERROR_422, **ERROR_500},
)
def list_media(
    patient_user_id: int = Query(..., ge=1),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db),
    current_user: CurrentUser = Depends(require_roles(UserRole.CAREGIVER, UserRole.PATIENT)),
) -> MediaAssetListResponse:
    if current_user.role == UserRole.PATIENT and current_user.id != patient_user_id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Permission denied")
    return MediaService(db).list_assets(patient_user_id=patient_user_id, page=page, page_size=page_size)


@router.post(
    "",
    summary="Create a media asset",
    operation_id="mediaCreate",
    response_model=MediaAssetCreateResponse,
    responses={**ERROR_401, **ERROR_403, **ERROR_422, **ERROR_500},
)
def create_media(
    payload: MediaAssetCreateRequest,
    db: Session = Depends(get_db),
    current_user: CurrentUser = Depends(require_roles(UserRole.CAREGIVER, UserRole.PATIENT)),
) -> MediaAssetCreateResponse:
    if current_user.role == UserRole.PATIENT and current_user.id != payload.patient_user_id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Permission denied")

    result = MediaService(db).create_asset(uploader_user_id=current_user.id, payload=payload)

    if payload.asset_type == "PHOTO":
        graph_payload = GraphRelationUpsertRequest(
            media_id=result.id,
            photo_id=f"photo_{result.id}",
            title=payload.title,
            file_path=payload.file_path,
            person_id=f"person_patient_{payload.patient_user_id}",
            person_name="待补充",
            relation_to_patient="本人",
            time_id=f"time_media_{result.id}",
            time_label="待补充",
            year=payload.captured_at.year if payload.captured_at else None,
            place_id=f"place_media_{result.id}",
            place_name=payload.location_text or "待补充",
            city=None,
        )
        try:
            GraphService(driver).upsert_photo_relations(graph_payload.model_dump())
        except Exception as exc:
            logger.warning("graph_upsert_failed media_id=%s error=%s", result.id, str(exc))

    return result


@router.post(
    "/upload",
    summary="Upload media file and return storage path",
    operation_id="mediaUpload",
    response_model=MediaUploadResponse,
    responses={**ERROR_401, **ERROR_403, **ERROR_422, **ERROR_500},
)
def upload_media_file(
    file: UploadFile = File(...),
    _: CurrentUser = Depends(require_roles(UserRole.CAREGIVER, UserRole.PATIENT)),
) -> MediaUploadResponse:
    ext = (file.filename or "").lower()
    category = "photos" if ext.endswith((".jpg", ".jpeg", ".png", ".webp")) else "media"
    file_path = StorageService.save_upload(file=file, category=category)
    return MediaUploadResponse(file_path=file_path)
