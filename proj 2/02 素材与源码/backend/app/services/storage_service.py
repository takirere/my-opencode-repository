import os
from datetime import datetime
from pathlib import Path
from uuid import uuid4

from fastapi import UploadFile

from app.core.config import settings


class StorageService:
    @staticmethod
    def save_upload(file: UploadFile, category: str = "misc") -> str:
        base_dir = Path(settings.media_local_dir)
        day_dir = datetime.utcnow().strftime("%Y%m%d")
        target_dir = base_dir / category / day_dir
        os.makedirs(target_dir, exist_ok=True)

        ext = Path(file.filename or "").suffix or ".bin"
        name = f"{uuid4().hex}{ext}"
        target_path = target_dir / name

        with target_path.open("wb") as out:
            out.write(file.file.read())

        rel = target_path.relative_to(base_dir)
        return f"/media-files/{rel.as_posix()}"
