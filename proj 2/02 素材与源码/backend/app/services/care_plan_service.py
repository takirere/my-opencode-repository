import json
from datetime import datetime, timedelta
from typing import Any

import httpx
from sqlalchemy.orm import Session

from app.repositories.care_plan_repository import CarePlanRepository
from app.schemas.care_plan import (
    CarePlanBootstrapRequest,
    CarePlanBootstrapResponse,
    CarePlanProfileItem,
    CarePlanProfileResponse,
    CarePlanProfileSaveRequest,
    CarePlanProfileSaveResponse,
    CarePlanCurrentResponse,
    CarePlanStrategyItem,
    CarePlanWeeklyMetrics,
    CarePlanWeeklyRefreshRequest,
    CarePlanWeeklyRefreshResponse,
)
from app.services.llm_service import llm_runtime


class CarePlanService:
    def __init__(self, db: Session) -> None:
        self.repo = CarePlanRepository(db)

    @staticmethod
    def _strategy_to_item(row) -> CarePlanStrategyItem:
        return CarePlanStrategyItem(
            strategy_id=row.id,
            patient_user_id=row.patient_user_id,
            week_index=row.week_index,
            strategy_prompt=row.strategy_prompt,
            summary_note=row.summary_note,
            llm_source=row.llm_source,
            status=row.status,
            created_at=row.created_at,
            updated_at=row.updated_at,
        )

    @staticmethod
    def _profile_to_item(row) -> CarePlanProfileItem:
        return CarePlanProfileItem(
            patient_user_id=row.patient_user_id,
            caregiver_user_id=row.caregiver_user_id,
            profile_text=row.profile_text,
            created_at=row.created_at,
            updated_at=row.updated_at,
        )

    @staticmethod
    def _extract_json_obj(text: str) -> dict[str, Any]:
        raw = (text or "").strip()
        if not raw:
            raise ValueError("empty llm response")
        try:
            parsed = json.loads(raw)
            if isinstance(parsed, dict):
                return parsed
        except Exception:
            pass

        s = raw.find("{")
        e = raw.rfind("}")
        if s == -1 or e == -1 or e <= s:
            raise ValueError("json payload missing")
        parsed = json.loads(raw[s : e + 1])
        if not isinstance(parsed, dict):
            raise ValueError("invalid json payload")
        return parsed

    @staticmethod
    def _call_qwen_json(system_prompt: str, user_prompt: str) -> tuple[dict[str, Any], str]:
        if llm_runtime.provider != "qwen" or not llm_runtime.api_key:
            raise RuntimeError("qwen unavailable")

        url = f"{llm_runtime.api_base.rstrip('/')}/chat/completions"
        headers = {
            "Authorization": f"Bearer {llm_runtime.api_key}",
            "Content-Type": "application/json",
        }
        payload = {
            "model": llm_runtime.model,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            "temperature": 0.2,
        }
        timeout = httpx.Timeout(timeout=45.0, connect=5.0)
        with httpx.Client(timeout=timeout) as client:
            resp = client.post(url, headers=headers, json=payload)
            resp.raise_for_status()
            data = resp.json()

        content = data["choices"][0]["message"]["content"]
        if isinstance(content, list):
            text_parts: list[str] = []
            for item in content:
                if isinstance(item, dict) and isinstance(item.get("text"), str):
                    text_parts.append(item["text"])
            text = "\n".join(text_parts)
        else:
            text = str(content)

        return CarePlanService._extract_json_obj(text), "qwen"

    @staticmethod
    def _build_initial_prompt(profile_text: str) -> tuple[str, str]:
        system_prompt = (
            "你是阿尔茨海默症记忆干预策略助手。"
            "请根据老人档案生成首周对话策略。"
            "必须严格输出JSON对象，不要输出Markdown。"
        )
        user_prompt = (
            "请根据以下老人档案，生成首周策略。\n"
            "输出字段: strategy_prompt(200-600字), summary_note(不超过120字)。\n"
            f"老人档案:\n{profile_text}"
        )
        return system_prompt, user_prompt

    @staticmethod
    def _build_weekly_prompt(
        profile_text: str,
        current_prompt: str,
        week_index: int,
        message_lines: list[str],
        avg_score: float,
        latest_score: float | None,
        session_count: int,
        user_message_count: int,
    ) -> tuple[str, str]:
        transcript = "\n".join(message_lines[-40:]) if message_lines else "(本周缺少有效对话)"
        latest_str = f"{latest_score:.2f}" if latest_score is not None else "无"

        system_prompt = (
            "你是阿尔茨海默症记忆干预策略助手。"
            "请根据档案和近一周表现，输出下一周的可执行对话策略。"
            "必须严格输出JSON对象，不要输出Markdown。"
        )
        user_prompt = (
            f"老人档案:\n{profile_text}\n\n"
            f"当前策略(第{week_index}周):\n{current_prompt}\n\n"
            "近一周指标:\n"
            f"- 会话数: {session_count}\n"
            f"- 用户发言条数: {user_message_count}\n"
            f"- 平均总分: {avg_score:.2f}\n"
            f"- 最近一次总分: {latest_str}\n\n"
            f"近一周对话摘要:\n{transcript}\n\n"
            "请输出字段:\n"
            "- summary_note: 不超过120字，先总结本周表现\n"
            "- strategy_prompt: 200-600字，给下一周系统提示词，可直接用于聊天系统\n"
            "仅输出JSON。"
        )
        return system_prompt, user_prompt

    @staticmethod
    def _fallback_initial_strategy(profile_text: str) -> tuple[str, str, str]:
        brief = profile_text[:120].replace("\n", " ")
        strategy = (
            "你是阿尔茨海默症记忆复健助手。请使用温和、简短、鼓励式中文对话。"
            "优先围绕患者熟悉的人物、地点和旧照片提问，每次只问一个问题。"
            "当患者表达困难时，提供两个简单选项帮助回忆，不做医疗诊断。"
            "每轮结束用一句肯定反馈，鼓励继续回忆。"
        )
        summary = f"基于档案生成首周策略: {brief}" if brief else "基于档案生成首周策略。"
        return strategy, summary[:120], "fallback"

    @staticmethod
    def _fallback_weekly_strategy(week_index: int, avg_score: float) -> tuple[str, str, str]:
        focus = "稳定维持" if avg_score >= 70 else "加强引导"
        strategy = (
            "你是阿尔茨海默症记忆复健助手。延续温和、慢节奏、单问题对话。"
            "优先从高情绪价值的旧回忆切入，问题由易到难。"
            "当患者无法回忆时先复述其已说内容，再给关键词提示。"
            "避免连续追问，保持陪伴感，每轮都给予积极反馈。"
        )
        summary = f"第{week_index + 1}周策略自动更新，重点: {focus}。"
        return strategy, summary, "fallback"

    def bootstrap_profile_and_strategy(
        self,
        caregiver_user_id: int,
        payload: CarePlanBootstrapRequest,
    ) -> CarePlanBootstrapResponse:
        profile = self.repo.upsert_patient_profile(
            patient_user_id=payload.patient_user_id,
            caregiver_user_id=caregiver_user_id,
            profile_text=payload.profile_text.strip(),
        )

        existing = self.repo.get_latest_strategy(payload.patient_user_id)
        if existing is not None:
            return CarePlanBootstrapResponse(
                profile_saved=True,
                strategy=self._strategy_to_item(existing),
            )

        try:
            sys_prompt, user_prompt = self._build_initial_prompt(profile.profile_text)
            obj, source = self._call_qwen_json(sys_prompt, user_prompt)
            strategy_prompt = str(obj.get("strategy_prompt") or "").strip()
            summary_note = str(obj.get("summary_note") or "").strip()
            if not strategy_prompt:
                raise ValueError("missing strategy_prompt")
            summary_note = summary_note[:120] if summary_note else None
        except Exception:
            strategy_prompt, summary_note, source = self._fallback_initial_strategy(profile.profile_text)

        strategy = self.repo.create_strategy(
            patient_user_id=payload.patient_user_id,
            generated_by_user_id=caregiver_user_id,
            week_index=1,
            strategy_prompt=strategy_prompt,
            summary_note=summary_note,
            llm_source=source,
        )

        return CarePlanBootstrapResponse(
            profile_saved=True,
            strategy=self._strategy_to_item(strategy),
        )

    def save_profile(self, caregiver_user_id: int, payload: CarePlanProfileSaveRequest) -> CarePlanProfileSaveResponse:
        profile = self.repo.upsert_patient_profile(
            patient_user_id=payload.patient_user_id,
            caregiver_user_id=caregiver_user_id,
            profile_text=payload.profile_text.strip(),
        )
        return CarePlanProfileSaveResponse(profile=self._profile_to_item(profile))

    def get_profile(self, patient_user_id: int) -> CarePlanProfileResponse:
        row = self.repo.get_patient_profile(patient_user_id)
        if row is None:
            return CarePlanProfileResponse(profile=None)
        return CarePlanProfileResponse(profile=self._profile_to_item(row))

    def refresh_weekly_strategy(
        self,
        trigger_user_id: int,
        payload: CarePlanWeeklyRefreshRequest,
    ) -> CarePlanWeeklyRefreshResponse:
        profile = self.repo.get_patient_profile(payload.patient_user_id)
        if profile is None:
            raise ValueError("Patient profile not found, please bootstrap first")

        current = self.repo.get_latest_strategy(payload.patient_user_id)
        current_prompt = current.strategy_prompt if current else ""
        current_week = current.week_index if current else 0

        since = datetime.utcnow() - timedelta(days=payload.days)
        messages = self.repo.list_recent_messages_for_patient(payload.patient_user_id, since=since)
        snapshots = self.repo.list_recent_snapshots_for_patient(payload.patient_user_id, since=since)
        user_message_count = self.repo.count_user_messages_since(payload.patient_user_id, since=since)

        session_ids = {m.session_id for m in messages}
        session_count = len(session_ids)

        avg_score = 0.0
        latest_score = None
        if snapshots:
            scores = [float(s.total_score) for s in snapshots]
            avg_score = round(sum(scores) / len(scores), 2)
            latest_score = float(scores[-1])

        msg_lines = [
            f"{'患者' if m.role.value == 'USER' else '助手'}: {m.content.strip()}"
            for m in messages
            if (m.content or "").strip()
        ]

        try:
            sys_prompt, user_prompt = self._build_weekly_prompt(
                profile_text=profile.profile_text,
                current_prompt=current_prompt,
                week_index=current_week or 1,
                message_lines=msg_lines,
                avg_score=avg_score,
                latest_score=latest_score,
                session_count=session_count,
                user_message_count=user_message_count,
            )
            obj, source = self._call_qwen_json(sys_prompt, user_prompt)
            strategy_prompt = str(obj.get("strategy_prompt") or "").strip()
            summary_note = str(obj.get("summary_note") or "").strip()
            if not strategy_prompt:
                raise ValueError("missing strategy_prompt")
            summary_note = summary_note[:120] if summary_note else None
        except Exception:
            strategy_prompt, summary_note, source = self._fallback_weekly_strategy(
                week_index=current_week or 1,
                avg_score=avg_score,
            )

        strategy = self.repo.create_strategy(
            patient_user_id=payload.patient_user_id,
            generated_by_user_id=trigger_user_id,
            week_index=(current_week or 0) + 1,
            strategy_prompt=strategy_prompt,
            summary_note=summary_note,
            llm_source=source,
        )

        return CarePlanWeeklyRefreshResponse(
            metrics=CarePlanWeeklyMetrics(
                user_message_count=user_message_count,
                session_count=session_count,
                avg_total_score=avg_score,
                latest_total_score=latest_score,
            ),
            strategy=self._strategy_to_item(strategy),
        )

    def get_current_strategy(self, patient_user_id: int) -> CarePlanCurrentResponse:
        row = self.repo.get_latest_strategy(patient_user_id)
        if row is None:
            return CarePlanCurrentResponse(strategy=None)
        return CarePlanCurrentResponse(strategy=self._strategy_to_item(row))

    def get_strategy_prompt_or_default(self, patient_user_id: int) -> str:
        row = self.repo.get_latest_strategy(patient_user_id)
        if row and row.strategy_prompt.strip():
            return row.strategy_prompt.strip()
        return "你是阿尔茨海默症记忆复健助手，请温和、简洁地引导用户回忆细节，避免给出医疗诊断。"
