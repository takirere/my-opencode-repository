from datetime import datetime

from pydantic import BaseModel, Field


class MediaAssetItem(BaseModel):
    id: int
    title: str
    asset_type: str
    file_path: str
    created_at: datetime


class MediaAssetListResponse(BaseModel):
    total: int
    items: list[MediaAssetItem]


class MediaAssetCreateRequest(BaseModel):
    patient_user_id: int = Field(ge=1)
    asset_type: str = Field(pattern="^(PHOTO|AUDIO)$")
    title: str = Field(min_length=1, max_length=128)
    description: str | None = Field(default=None, max_length=500)
    file_path: str = Field(min_length=1, max_length=500)
    thumbnail_path: str | None = Field(default=None, max_length=500)
    captured_at: datetime | None = None
    location_text: str | None = Field(default=None, max_length=255)


class MediaAssetCreateResponse(BaseModel):
    id: int


class MediaUploadResponse(BaseModel):
    file_path: str
