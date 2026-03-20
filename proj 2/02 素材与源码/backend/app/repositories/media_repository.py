from sqlalchemy.orm import Session

from app.models.media_asset import AssetType
from app.models.media_asset import MediaAsset


class MediaRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def list_by_patient(self, patient_user_id: int, limit: int = 20, offset: int = 0) -> list[MediaAsset]:
        return (
            self.db.query(MediaAsset)
            .filter(MediaAsset.patient_user_id == patient_user_id)
            .order_by(MediaAsset.id.desc())
            .offset(offset)
            .limit(limit)
            .all()
        )

    def count_by_patient(self, patient_user_id: int) -> int:
        return self.db.query(MediaAsset).filter(MediaAsset.patient_user_id == patient_user_id).count()

    def get_by_id(self, media_asset_id: int) -> MediaAsset | None:
        return self.db.query(MediaAsset).filter(MediaAsset.id == media_asset_id).first()

    def create(
        self,
        *,
        patient_user_id: int,
        uploader_user_id: int,
        asset_type: str,
        title: str,
        description: str | None,
        file_path: str,
        thumbnail_path: str | None,
        captured_at,
        location_text: str | None,
    ) -> MediaAsset:
        row = MediaAsset(
            patient_user_id=patient_user_id,
            uploader_user_id=uploader_user_id,
            asset_type=AssetType(asset_type),
            title=title,
            description=description,
            file_path=file_path,
            thumbnail_path=thumbnail_path,
            captured_at=captured_at,
            location_text=location_text,
            is_deleted=0,
        )
        self.db.add(row)
        self.db.commit()
        self.db.refresh(row)
        return row
