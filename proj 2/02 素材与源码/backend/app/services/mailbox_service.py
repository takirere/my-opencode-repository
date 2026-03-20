from sqlalchemy.orm import Session

from app.models.dialog import MessageRole
from app.repositories.mailbox_repository import MailboxRepository
from app.services.care_plan_service import CarePlanService
from app.services.llm_service import LLMService
from app.services.tts_service import TTSService
from app.schemas.mailbox import (
    MailboxCompleteResponse,
    MailboxMessageRequest,
    MailboxMessageResponse,
    MailboxSessionListItem,
    MailboxSessionListResponse,
    MailboxSessionCreateRequest,
    MailboxSessionCreateResponse,
    MailboxSessionDetailResponse,
)


class MailboxService:
    def __init__(self, db: Session) -> None:
        self.repo = MailboxRepository(db)

    @staticmethod
    def _rule_based_scores(answered_count: int, avg_response: float) -> tuple[float, float, float]:
        memory_score = min(100.0, 40.0 + answered_count * 8.0)
        orientation_score = min(100.0, 55.0 + max(0.0, (5000.0 - avg_response) / 200.0))
        language_score = min(100.0, 50.0 + answered_count * 6.0)
        return memory_score, orientation_score, language_score

    @staticmethod
    def _risk_level_from_total(total_score: float) -> str:
        if total_score >= 80:
            return "low"
        if total_score >= 60:
            return "medium"
        return "high"

    @staticmethod
    def _mood_tag_from_risk(risk_level: str) -> str:
        if risk_level == "low":
            return "stable"
        if risk_level == "medium":
            return "observe"
        return "needs_attention"

    def create_session(self, user_id: int, payload: MailboxSessionCreateRequest) -> MailboxSessionCreateResponse:
        session = self.repo.create_session(patient_user_id=payload.patient_user_id, created_by_user_id=user_id)
        return MailboxSessionCreateResponse(session_id=session.id, status=session.status.value)

    def add_user_message(self, session_id: int, payload: MailboxMessageRequest) -> MailboxMessageResponse:
        session = self.repo.get_session(session_id)
        if session is None:
            raise ValueError("Session not found")

        user_msg = self.repo.add_message(
            session_id=session_id,
            role=MessageRole.USER,
            content=payload.content,
            response_ms=payload.response_ms,
        )

        history = self.repo.list_messages(session_id)
        context_messages: list[dict[str, str]] = [
            {"role": "user" if m.role == MessageRole.USER else "assistant", "content": m.content}
            for m in history
        ]

        strategy_prompt = CarePlanService(self.repo.db).get_strategy_prompt_or_default(session.patient_user_id)
        assistant_reply, reply_source = LLMService.generate_reply_with_source(
            context_messages,
            system_prompt=strategy_prompt,
        )
        tts_result = TTSService.synthesize_to_file(
            text=assistant_reply,
            voice_name=payload.voice_name,
            output_key=f"mailbox_session_{session_id}_msg_{user_msg.id}",
        )
        self.repo.add_message(
            session_id=session_id,
            role=MessageRole.ASSISTANT,
            content=assistant_reply,
            response_ms=None,
        )

        return MailboxMessageResponse(
            message_id=user_msg.id,
            assistant_reply=assistant_reply,
            reply_source=reply_source,
            assistant_audio_url=tts_result.get("audio_url"),
            tts_source=tts_result.get("source"),
        )

    def complete_session(self, session_id: int) -> MailboxCompleteResponse:
        session = self.repo.get_session(session_id)
        if session is None:
            raise ValueError("Session not found")

        messages = self.repo.list_messages(session_id)
        user_messages = [m for m in messages if m.role == MessageRole.USER]
        answered_count = len(user_messages)
        avg_response = 0.0
        if answered_count > 0:
            values = [m.response_ms for m in user_messages if m.response_ms is not None]
            avg_response = sum(values) / len(values) if values else 0.0

        context_messages: list[dict[str, str]] = [
            {"role": "user" if m.role == MessageRole.USER else "assistant", "content": m.content}
            for m in messages
        ]
        clinical_eval, eval_source = LLMService.generate_clinical_score_with_source(context_messages)

        if eval_source == "qwen":
            memory_score = float(clinical_eval.get("memory_score", 60.0))
            orientation_score = float(clinical_eval.get("orientation_score", 60.0))
            language_score = float(clinical_eval.get("language_score", 60.0))
        else:
            memory_score, orientation_score, language_score = self._rule_based_scores(
                answered_count=answered_count,
                avg_response=avg_response,
            )

        total_score = round((memory_score + orientation_score + language_score) / 3.0, 2)

        risk_level = str(clinical_eval.get("risk_level") or "").lower()
        if risk_level not in {"low", "medium", "high"}:
            risk_level = self._risk_level_from_total(total_score)
        mood_tag = self._mood_tag_from_risk(risk_level)

        self.repo.complete_session(session)
        snapshot = self.repo.create_snapshot(
            patient_user_id=session.patient_user_id,
            session_id=session.id,
            memory_score=memory_score,
            orientation_score=orientation_score,
            language_score=language_score,
            total_score=total_score,
            mood_tag=mood_tag,
        )

        return MailboxCompleteResponse(session_id=session.id, status=session.status.value, snapshot_id=snapshot.id)

    def get_session_detail(self, session_id: int) -> MailboxSessionDetailResponse:
        session = self.repo.get_session(session_id)
        if session is None:
            raise ValueError("Session not found")
        messages = self.repo.list_messages(session_id)
        items = [
            {
                "id": m.id,
                "role": m.role.value,
                "content": m.content,
                "response_ms": m.response_ms,
                "created_at": m.created_at,
            }
            for m in messages
        ]
        return MailboxSessionDetailResponse(
            session_id=session.id,
            patient_user_id=session.patient_user_id,
            status=session.status.value,
            started_at=session.started_at,
            ended_at=session.ended_at,
            messages=items,
        )

    def list_sessions(self, patient_user_id: int, page: int, page_size: int) -> MailboxSessionListResponse:
        offset = (page - 1) * page_size
        total, rows = self.repo.list_sessions(patient_user_id=patient_user_id, limit=page_size, offset=offset)
        items = [
            MailboxSessionListItem(
                session_id=session.id,
                status=session.status.value,
                started_at=session.started_at,
                ended_at=session.ended_at,
                message_count=int(message_count or 0),
            )
            for session, message_count in rows
        ]
        return MailboxSessionListResponse(total=total, items=items)
