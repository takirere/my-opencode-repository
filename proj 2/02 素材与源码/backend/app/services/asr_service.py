import logging

import httpx
from fastapi import UploadFile

from app.core.config import settings


logger = logging.getLogger("eot.api")


class ASRRuntime:
    def __init__(self) -> None:
        self.provider = settings.asr_provider
        self.api_base = settings.asr_api_base
        self.model = settings.asr_model
        self.api_key = settings.asr_api_key


asr_runtime = ASRRuntime()


class ASRService:
    @staticmethod
    def _extract_text(payload: dict) -> str:
        if isinstance(payload.get("text"), str):
            return payload["text"].strip()

        output = payload.get("output")
        if isinstance(output, dict) and isinstance(output.get("text"), str):
            return output["text"].strip()

        choices = payload.get("choices")
        if isinstance(choices, list) and choices:
            first = choices[0]
            if isinstance(first, dict):
                if isinstance(first.get("text"), str):
                    return first["text"].strip()
                message = first.get("message")
                if isinstance(message, dict) and isinstance(message.get("content"), str):
                    return message["content"].strip()

        return ""

    @staticmethod
    def transcribe_upload(file: UploadFile) -> dict[str, str]:
        if asr_runtime.provider != "qwen":
            return {
                "text": "",
                "source": "mock",
                "note": "mock asr disabled",
            }

        if not asr_runtime.api_key:
            return {
                "text": "",
                "source": "fallback",
                "note": "missing asr api key",
            }

        audio_bytes = file.file.read()
        if not audio_bytes:
            return {
                "text": "",
                "source": "fallback",
                "note": "empty audio payload",
            }

        filename = (file.filename or "speech.webm").replace("\n", "_").replace("\r", "_")
        content_type = file.content_type or "audio/webm"
        endpoint = f"{asr_runtime.api_base.rstrip('/')}/audio/transcriptions"

        try:
            timeout = httpx.Timeout(timeout=70.0, connect=5.0)
            headers = {
                "Authorization": f"Bearer {asr_runtime.api_key}",
            }
            form_data = {
                "model": asr_runtime.model,
            }
            files = {
                "file": (filename, audio_bytes, content_type),
            }

            with httpx.Client(timeout=timeout) as client:
                resp = client.post(endpoint, headers=headers, data=form_data, files=files)
                resp.raise_for_status()
                payload = resp.json()

            text = ASRService._extract_text(payload)
            if not text:
                raise ValueError("empty text in asr response")

            return {
                "text": text,
                "source": "qwen",
                "note": "qwen asr ok",
            }
        except Exception as exc:
            logger.warning("asr_request_failed: %s", str(exc))
            return {
                "text": "",
                "source": "fallback",
                "note": "qwen asr failed",
            }
