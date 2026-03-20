from datetime import datetime

from sqlalchemy.orm import Session
from sqlalchemy import func

from app.models.dialog import DialogMessage, DialogSession, MessageRole, SessionStatus
from app.models.eval_snapshot import EvalSnapshot


class MailboxRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def create_session(self, patient_user_id: int, created_by_user_id: int) -> DialogSession:
        session = DialogSession(patient_user_id=patient_user_id, created_by_user_id=created_by_user_id)
        self.db.add(session)
        self.db.commit()
        self.db.refresh(session)
        return session

    def get_session(self, session_id: int) -> DialogSession | None:
        return self.db.query(DialogSession).filter(DialogSession.id == session_id).first()

    def add_message(self, session_id: int, role: MessageRole, content: str, response_ms: int | None) -> DialogMessage:
        message = DialogMessage(session_id=session_id, role=role, content=content, response_ms=response_ms)
        self.db.add(message)
        self.db.commit()
        self.db.refresh(message)
        return message

    def list_messages(self, session_id: int) -> list[DialogMessage]:
        return (
            self.db.query(DialogMessage)
            .filter(DialogMessage.session_id == session_id)
            .order_by(DialogMessage.id.asc())
            .all()
        )

    def complete_session(self, session: DialogSession) -> DialogSession:
        session.status = SessionStatus.COMPLETED
        session.ended_at = datetime.utcnow()
        self.db.commit()
        self.db.refresh(session)
        return session

    def create_snapshot(
        self,
        *,
        patient_user_id: int,
        session_id: int,
        memory_score: float,
        orientation_score: float,
        language_score: float,
        total_score: float,
        mood_tag: str,
    ) -> EvalSnapshot:
        snapshot = EvalSnapshot(
            patient_user_id=patient_user_id,
            session_id=session_id,
            source="MAILBOX",
            memory_score=memory_score,
            orientation_score=orientation_score,
            language_score=language_score,
            total_score=total_score,
            mood_tag=mood_tag,
        )
        self.db.add(snapshot)
        self.db.commit()
        self.db.refresh(snapshot)
        return snapshot

    def list_sessions(
        self,
        *,
        patient_user_id: int,
        limit: int = 20,
        offset: int = 0,
    ) -> tuple[int, list[tuple[DialogSession, int]]]:
        total = (
            self.db.query(DialogSession)
            .filter(DialogSession.patient_user_id == patient_user_id)
            .count()
        )
        rows = (
            self.db.query(DialogSession, func.count(DialogMessage.id))
            .outerjoin(DialogMessage, DialogMessage.session_id == DialogSession.id)
            .filter(DialogSession.patient_user_id == patient_user_id)
            .group_by(DialogSession.id)
            .order_by(DialogSession.id.desc())
            .offset(offset)
            .limit(limit)
            .all()
        )
        return total, rows
