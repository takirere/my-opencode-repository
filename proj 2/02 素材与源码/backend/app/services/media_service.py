from sqlalchemy.orm import Session

from app.repositories.media_repository import MediaRepository
from app.schemas.media import (
    MediaAssetCreateRequest,
    MediaAssetCreateResponse,
    MediaAssetItem,
    MediaAssetListResponse,
)


class MediaService:
    def __init__(self, db: Session) -> None:
        self.media_repo = MediaRepository(db)

    def list_assets(self, patient_user_id: int, page: int, page_size: int) -> MediaAssetListResponse:
        offset = (page - 1) * page_size
        rows = self.media_repo.list_by_patient(patient_user_id=patient_user_id, limit=page_size, offset=offset)
        total = self.media_repo.count_by_patient(patient_user_id=patient_user_id)
        items = [
            MediaAssetItem(
                id=row.id,
                title=row.title,
                asset_type=row.asset_type.value,
                file_path=row.file_path,
                created_at=row.created_at,
            )
            for row in rows
        ]
        return MediaAssetListResponse(total=total, items=items)

    def create_asset(self, uploader_user_id: int, payload: MediaAssetCreateRequest) -> MediaAssetCreateResponse:
        row = self.media_repo.create(
            patient_user_id=payload.patient_user_id,
            uploader_user_id=uploader_user_id,
            asset_type=payload.asset_type,
            title=payload.title,
            description=payload.description,
            file_path=payload.file_path,
            thumbnail_path=payload.thumbnail_path,
            captured_at=payload.captured_at,
            location_text=payload.location_text,
        )
        return MediaAssetCreateResponse(id=row.id)
