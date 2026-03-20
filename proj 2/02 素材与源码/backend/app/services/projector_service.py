import threading
import time
from pathlib import Path

from app.core.config import settings
from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.db.mysql import SessionLocal
from app.repositories.media_repository import MediaRepository
from app.repositories.projector_repository import ProjectorRepository
from app.schemas.projector import (
    ProjectorTaskCreateRequest,
    ProjectorTaskCreateResponse,
    ProjectorTaskStatusResponse,
    ProjectorTaskUpdateRequest,
)
from app.services.photo_motion_service import PhotoMotionService
from app.services.tts_service import TTSService


class ProjectorService:
    def __init__(self, db: Session) -> None:
        self.repo = ProjectorRepository(db)

    def create_task(self, user_id: int, payload: ProjectorTaskCreateRequest) -> ProjectorTaskCreateResponse:
        task = self.repo.create_task(
            patient_user_id=payload.patient_user_id,
            media_asset_id=payload.media_asset_id,
            created_by_user_id=user_id,
            prompt_text=payload.prompt_text,
            voice_name=payload.voice_name,
        )

        task = self.repo.mark_running(task)
        self._dispatch_async_generate(task.id)

        return ProjectorTaskCreateResponse(
            task_id=task.id,
            status=task.status.value,
            mode=settings.projector_mode,
            callback_endpoint=f"{settings.api_prefix}/projector/callback",
        )

    def get_task_status(self, task_id: int) -> ProjectorTaskStatusResponse | None:
        task = self.repo.get_by_id(task_id)
        if task is None:
            return None
        return ProjectorTaskStatusResponse(
            task_id=task.id,
            status=task.status.value,
            result_media_path=task.result_media_path,
            error_message=task.error_message,
            updated_at=task.updated_at,
        )

    def get_task_patient_user_id(self, task_id: int) -> int | None:
        task = self.repo.get_by_id(task_id)
        if task is None:
            return None
        return task.patient_user_id

    @staticmethod
    def _build_result_media_for_task(task, media_path: str | None) -> str:
        if media_path:
            source_file = media_path
            if source_file.startswith("/media-files/"):
                source_file = str(Path(settings.media_local_dir) / source_file.replace("/media-files/", "", 1))

            generated_dir = Path(settings.generated_local_dir) / "projector"
            generated_dir.mkdir(parents=True, exist_ok=True)
            target_file = generated_dir / f"task_{task.id}.mp4"
            PhotoMotionService.create_motion_video(
                source_file=source_file,
                target_file=str(target_file),
                prompt_text=task.prompt_text,
            )
            return f"/generated/projector/task_{task.id}.mp4"

        tts_result = TTSService.synthesize_to_file(
            text=task.prompt_text or "请回忆这张照片中的场景",
            voice_name=task.voice_name,
            output_key=f"task_{task.id}",
        )
        return tts_result.get("audio_url") or f"/generated/tts/task_{task.id}.wav"

    def update_task(self, task_id: int, payload: ProjectorTaskUpdateRequest) -> ProjectorTaskStatusResponse | None:
        task = self.repo.get_by_id(task_id)
        if task is None:
            return None

        if payload.status == "SUCCESS":
            result_path = payload.result_media_path
            if not result_path:
                TTSService.synthesize_to_file(
                    text=task.prompt_text or "请回忆这张照片中的场景",
                    voice_name=task.voice_name,
                    output_key=f"task_{task.id}",
                )
                result_path = f"/generated/tts/task_{task.id}.wav"
            task = self.repo.mark_success(task, result_media_path=result_path)
        else:
            task = self.repo.mark_failed(task, payload.error_message or "Generation failed")

        return ProjectorTaskStatusResponse(
            task_id=task.id,
            status=task.status.value,
            result_media_path=task.result_media_path,
            error_message=task.error_message,
            updated_at=task.updated_at,
        )

    def execute_task(self, task_id: int) -> ProjectorTaskStatusResponse | None:
        task = self.repo.get_by_id(task_id)
        if task is None:
            return None

        if task.status.value in {"SUCCESS"}:
            return ProjectorTaskStatusResponse(
                task_id=task.id,
                status=task.status.value,
                result_media_path=task.result_media_path,
                error_message=task.error_message,
                updated_at=task.updated_at,
            )

        task = self.repo.mark_running(task)
        self._dispatch_async_generate(task.id)

        return ProjectorTaskStatusResponse(
            task_id=task.id,
            status=task.status.value,
            result_media_path=task.result_media_path,
            error_message=task.error_message,
            updated_at=task.updated_at,
        )

    @staticmethod
    def _dispatch_async_generate(task_id: int) -> None:
        if settings.projector_mode == "callback":
            return

        def _worker() -> None:
            db = SessionLocal()
            repo = ProjectorRepository(db)
            try:
                task = repo.get_by_id(task_id)
                if task is None:
                    return
                if settings.projector_async_delay_sec > 0:
                    time.sleep(settings.projector_async_delay_sec)
                media = MediaRepository(db).get_by_id(task.media_asset_id)
                media_path = media.file_path if media and media.asset_type.value == "PHOTO" else None
                result_media_path = ProjectorService._build_result_media_for_task(task, media_path)
                repo.mark_success(task, result_media_path=result_media_path)
            except Exception as exc:
                task = repo.get_by_id(task_id)
                if task is not None:
                    repo.mark_failed(task, str(exc)[:500] or "Async generation worker failed")
            finally:
                db.close()

        thread = threading.Thread(target=_worker, daemon=True)
        thread.start()

    def apply_callback(
        self,
        task_id: int,
        callback_status: str,
        result_media_path: str | None,
        error_message: str | None,
    ) -> ProjectorTaskStatusResponse:
        task = self.repo.get_by_id(task_id)
        if task is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Task not found")

        if task.status.value in {"SUCCESS", "FAILED"}:
            return ProjectorTaskStatusResponse(
                task_id=task.id,
                status=task.status.value,
                result_media_path=task.result_media_path,
                error_message=task.error_message,
                updated_at=task.updated_at,
            )

        if callback_status == "SUCCESS":
            final_path = result_media_path
            if not final_path:
                media = MediaRepository(self.repo.db).get_by_id(task.media_asset_id)
                media_path = media.file_path if media and media.asset_type.value == "PHOTO" else None
                final_path = self._build_result_media_for_task(task, media_path)
            task = self.repo.mark_success(task, final_path)
        else:
            task = self.repo.mark_failed(task, error_message or "Generation failed")

        return ProjectorTaskStatusResponse(
            task_id=task.id,
            status=task.status.value,
            result_media_path=task.result_media_path,
            error_message=task.error_message,
            updated_at=task.updated_at,
        )
