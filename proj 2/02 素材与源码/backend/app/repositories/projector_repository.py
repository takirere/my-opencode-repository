from sqlalchemy.orm import Session

from app.models.projector_task import ProjectorTask, ProjectorTaskStatus


class ProjectorRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def create_task(
        self,
        *,
        patient_user_id: int,
        media_asset_id: int,
        created_by_user_id: int,
        prompt_text: str | None,
        voice_name: str | None,
    ) -> ProjectorTask:
        task = ProjectorTask(
            patient_user_id=patient_user_id,
            media_asset_id=media_asset_id,
            created_by_user_id=created_by_user_id,
            status=ProjectorTaskStatus.PENDING,
            prompt_text=prompt_text,
            voice_name=voice_name,
        )
        self.db.add(task)
        self.db.commit()
        self.db.refresh(task)
        return task

    def get_by_id(self, task_id: int) -> ProjectorTask | None:
        return self.db.query(ProjectorTask).filter(ProjectorTask.id == task_id).first()

    def mark_running(self, task: ProjectorTask) -> ProjectorTask:
        task.status = ProjectorTaskStatus.RUNNING
        self.db.commit()
        self.db.refresh(task)
        return task

    def mark_success(self, task: ProjectorTask, result_media_path: str) -> ProjectorTask:
        task.status = ProjectorTaskStatus.SUCCESS
        task.result_media_path = result_media_path
        task.error_message = None
        self.db.commit()
        self.db.refresh(task)
        return task

    def mark_failed(self, task: ProjectorTask, error_message: str) -> ProjectorTask:
        task.status = ProjectorTaskStatus.FAILED
        task.error_message = error_message
        self.db.commit()
        self.db.refresh(task)
        return task
