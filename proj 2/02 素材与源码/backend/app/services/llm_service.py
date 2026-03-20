import logging
import json
from typing import Any

import httpx

from app.core.config import settings


logger = logging.getLogger("eot.api")


class LLMRuntime:
    def __init__(self) -> None:
        self.provider = settings.llm_provider
        self.api_base = settings.llm_api_base
        self.model = settings.llm_model
        self.api_key = settings.llm_api_key

    def update(self, provider: str, api_base: str, model: str, api_key: str | None) -> None:
        self.provider = provider
        self.api_base = api_base.rstrip("/")
        self.model = model
        if api_key is not None:
            self.api_key = api_key
            
        try:
            import os
            from dotenv import set_key
            # Locate .env in the backend root
            env_path = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), ".env")
            if os.path.exists(env_path):
                set_key(env_path, "LLM_PROVIDER", self.provider)
                set_key(env_path, "LLM_API_BASE", self.api_base)
                set_key(env_path, "LLM_MODEL", self.model)
                if api_key is not None:
                    set_key(env_path, "LLM_API_KEY", self.api_key)
        except Exception as e:
            logger.error(f"Failed to persist LLM config: {e}")

    def masked_key(self) -> str:
        if not self.api_key:
            return ""
        if len(self.api_key) <= 8:
            return "*" * len(self.api_key)
        return f"{self.api_key[:4]}***{self.api_key[-4:]}"


llm_runtime = LLMRuntime()


class LLMService:
    @staticmethod
    def _normalize_score(value: Any, default: float) -> float:
        try:
            score = float(value)
        except Exception:
            return default
        if score < 0:
            return 0.0
        if score > 100:
            return 100.0
        return round(score, 2)

    @staticmethod
    def _extract_json_object(text: str) -> dict[str, Any]:
        stripped = (text or "").strip()
        if not stripped:
            raise ValueError("empty response")

        try:
            parsed = json.loads(stripped)
            if isinstance(parsed, dict):
                return parsed
        except Exception:
            pass

        start = stripped.find("{")
        end = stripped.rfind("}")
        if start == -1 or end == -1 or end <= start:
            raise ValueError("json object not found")

        candidate = stripped[start : end + 1]
        parsed = json.loads(candidate)
        if not isinstance(parsed, dict):
            raise ValueError("invalid json payload")
        return parsed

    @staticmethod
    def _compute_llm_risk_level(total_score: float) -> str:
        if total_score >= 80:
            return "low"
        if total_score >= 60:
            return "medium"
        return "high"

    @staticmethod
    def _build_clinical_eval_prompt(messages: list[dict[str, str]]) -> str:
        lines: list[str] = []
        for idx, message in enumerate(messages[-24:], start=1):
            role = (message.get("role") or "").lower()
            role_name = "患者" if role == "user" else "助手"
            content = (message.get("content") or "").strip()
            if not content:
                continue
            lines.append(f"{idx}. {role_name}: {content}")

        transcript = "\n".join(lines) if lines else "(无有效对话内容)"
        return (
            "请基于以下记忆复健对话，做结构化认知评估。\n"
            "评分参考MMSE/MoCA的核心思想，但仅根据当前对话证据，不得臆测病史。\n"
            "请严格输出JSON对象，不要输出Markdown代码块。\n"
            "输出字段必须包含：\n"
            "- memory_score: 0-100 浮点数，短时记忆与回忆保持\n"
            "- orientation_score: 0-100 浮点数，时间/地点/人物定向能力\n"
            "- language_score: 0-100 浮点数，表达连贯性与语义完整性\n"
            "- clinical_summary: 不超过120字，说明关键证据与风险提示\n"
            "- confidence: 0-1 浮点数，评估可信度\n"
            "仅输出JSON。\n\n"
            f"对话记录:\n{transcript}"
        )

    @staticmethod
    def generate_reply(user_text: str) -> str:
        reply, _source = LLMService.generate_reply_with_source(
            [{"role": "user", "content": user_text}]
        )
        return reply

    @staticmethod
    def generate_reply_with_context(messages: list[dict[str, str]], system_prompt: str | None = None) -> str:
        reply, _source = LLMService.generate_reply_with_source(messages, system_prompt=system_prompt)
        return reply

    @staticmethod
    def generate_reply_with_source(
        messages: list[dict[str, str]],
        system_prompt: str | None = None,
    ) -> tuple[str, str]:
        if llm_runtime.provider == "qwen" and llm_runtime.api_key:
            try:
                url = f"{llm_runtime.api_base}/chat/completions"
                headers = {
                    "Authorization": f"Bearer {llm_runtime.api_key}",
                    "Content-Type": "application/json",
                }
                history = messages[-6:] if messages else []
                effective_system_prompt = (
                    system_prompt.strip()
                    if isinstance(system_prompt, str) and system_prompt.strip()
                    else "你是阿尔茨海默症记忆复健助手，请温和、简洁地引导用户回忆细节，避免给出医疗诊断。"
                )
                llm_messages = [
                    {
                        "role": "system",
                        "content": effective_system_prompt,
                    }
                ]
                llm_messages.extend(history)
                payload = {
                    "model": llm_runtime.model,
                    "messages": llm_messages,
                    "temperature": 0.6,
                }
                timeout = httpx.Timeout(timeout=30.0, connect=5.0)
                with httpx.Client(timeout=timeout) as client:
                    resp = client.post(url, headers=headers, json=payload)
                    resp.raise_for_status()
                    data = resp.json()
                return data["choices"][0]["message"]["content"].strip(), "qwen"
            except Exception as exc:
                logger.error("llm_request_failed: %s", str(exc), exc_info=True)
                return "我听到了你的描述，我们再说说当时的人物和地点。", "fallback"

        return "我记住了，我们再聊聊这张照片里的地点。", "mock"

    @staticmethod
    def generate_clinical_score_with_source(messages: list[dict[str, str]]) -> tuple[dict[str, Any], str]:
        fallback_payload = {
            "memory_score": 60.0,
            "orientation_score": 60.0,
            "language_score": 60.0,
            "clinical_summary": "对话证据不足，已采用保守评估。",
            "confidence": 0.35,
            "risk_level": "medium",
        }

        if llm_runtime.provider != "qwen" or not llm_runtime.api_key:
            return fallback_payload, "fallback"

        try:
            url = f"{llm_runtime.api_base}/chat/completions"
            headers = {
                "Authorization": f"Bearer {llm_runtime.api_key}",
                "Content-Type": "application/json",
            }
            prompt = LLMService._build_clinical_eval_prompt(messages)
            payload = {
                "model": llm_runtime.model,
                "messages": [
                    {
                        "role": "system",
                        "content": "你是神经内科认知评估助手，输出必须是严格JSON。",
                    },
                    {
                        "role": "user",
                        "content": prompt,
                    },
                ],
                "temperature": 0.1,
            }
            timeout = httpx.Timeout(timeout=float(settings.llm_eval_timeout_sec), connect=5.0)
            with httpx.Client(timeout=timeout) as client:
                resp = client.post(url, headers=headers, json=payload)
                resp.raise_for_status()
                data = resp.json()

            raw_content = data["choices"][0]["message"]["content"]
            if isinstance(raw_content, list):
                text_parts = []
                for item in raw_content:
                    if isinstance(item, dict) and isinstance(item.get("text"), str):
                        text_parts.append(item["text"])
                raw_text = "\n".join(text_parts)
            else:
                raw_text = str(raw_content)

            obj = LLMService._extract_json_object(raw_text)
            memory_score = LLMService._normalize_score(obj.get("memory_score"), 60.0)
            orientation_score = LLMService._normalize_score(obj.get("orientation_score"), 60.0)
            language_score = LLMService._normalize_score(obj.get("language_score"), 60.0)
            raw_confidence = obj.get("confidence")
            confidence = 0.5
            if raw_confidence is not None:
                try:
                    confidence = float(str(raw_confidence))
                except Exception:
                    confidence = 0.5
            if confidence > 1:
                confidence = confidence / 100.0
            if confidence < 0:
                confidence = 0.0
            if confidence > 1:
                confidence = 1.0

            total_score = round((memory_score + orientation_score + language_score) / 3.0, 2)
            risk_level = str(obj.get("risk_level") or "").strip().lower()
            if risk_level not in {"low", "medium", "high"}:
                risk_level = LLMService._compute_llm_risk_level(total_score)

            summary = str(obj.get("clinical_summary") or "").strip()
            if not summary:
                summary = "模型已基于对话完成认知评估。"
            if len(summary) > 120:
                summary = summary[:120]

            return {
                "memory_score": memory_score,
                "orientation_score": orientation_score,
                "language_score": language_score,
                "clinical_summary": summary,
                "confidence": round(confidence, 2),
                "risk_level": risk_level,
            }, "qwen"
        except Exception as exc:
            logger.error("llm_clinical_eval_failed: %s", str(exc), exc_info=True)
            return fallback_payload, "fallback"
