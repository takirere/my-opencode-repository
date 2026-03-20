import os
import wave
import base64
import json
from pathlib import Path

import httpx
import logging

from app.core.config import settings


logger = logging.getLogger("eot.api")


class TTSRuntime:
    def __init__(self) -> None:
        self.provider = settings.tts_provider
        self.api_base = settings.tts_api_base
        self.model = settings.tts_model
        self.api_key = settings.tts_api_key
        self.voice_name = settings.tts_voice_name

    def update(
        self,
        provider: str,
        api_base: str,
        model: str,
        voice_name: str,
        api_key: str | None,
    ) -> None:
        self.provider = provider
        self.api_base = api_base.rstrip("/")
        self.model = model
        self.voice_name = voice_name
        if api_key is not None:
            self.api_key = api_key
            
        try:
            import os
            from dotenv import set_key
            env_path = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), ".env")
            if os.path.exists(env_path):
                set_key(env_path, "TTS_PROVIDER", self.provider)
                set_key(env_path, "TTS_API_BASE", self.api_base)
                set_key(env_path, "TTS_MODEL", self.model)
                set_key(env_path, "TTS_VOICE_NAME", self.voice_name)
                if api_key is not None:
                    set_key(env_path, "TTS_API_KEY", self.api_key)
        except Exception as e:
            logger.error(f"Failed to persist TTS config: {e}")

    def masked_key(self) -> str:
        if not self.api_key:
            return ""
        if len(self.api_key) <= 8:
            return "*" * len(self.api_key)
        return f"{self.api_key[:4]}***{self.api_key[-4:]}"


tts_runtime = TTSRuntime()


class TTSService:
    @staticmethod
    def _extract_audio_bytes_from_json(data: dict) -> bytes | None:
        candidates = [
            data.get("audio", {}).get("data") if isinstance(data.get("audio"), dict) else None,
            data.get("output_audio", {}).get("data") if isinstance(data.get("output_audio"), dict) else None,
        ]

        choices = data.get("choices")
        if isinstance(choices, list) and choices:
            message = choices[0].get("message", {}) if isinstance(choices[0], dict) else {}
            if isinstance(message, dict):
                audio_obj = message.get("audio")
                if isinstance(audio_obj, dict):
                    candidates.append(audio_obj.get("data"))

                content = message.get("content")
                if isinstance(content, list):
                    for item in content:
                        if not isinstance(item, dict):
                            continue
                        if item.get("type") in {"output_audio", "audio"}:
                            audio_payload = item.get("audio")
                            if isinstance(audio_payload, dict):
                                candidates.append(audio_payload.get("data"))
                            elif isinstance(audio_payload, str):
                                candidates.append(audio_payload)
                            data_field = item.get("data")
                            if isinstance(data_field, str):
                                candidates.append(data_field)

        for encoded in candidates:
            if not encoded or not isinstance(encoded, str):
                continue
            try:
                return base64.b64decode(encoded)
            except Exception:
                continue

        return None

    @staticmethod
    def _write_pcm16_wav(target_file: Path, pcm_bytes: bytes, sample_rate: int = 24000) -> None:
        with wave.open(str(target_file), "wb") as wav:
            wav.setnchannels(1)
            wav.setsampwidth(2)
            wav.setframerate(sample_rate)
            wav.writeframes(pcm_bytes)

    @staticmethod
    def _request_qwen_tts(text: str, voice: str) -> bytes:
        url = f"{tts_runtime.api_base}/chat/completions"
        headers = {
            "Authorization": f"Bearer {tts_runtime.api_key}",
            "Content-Type": "application/json",
        }
        payload = {
            "model": tts_runtime.model,
            "messages": [
                {
                    "role": "user",
                    "content": [
                        {"type": "text", "text": text},
                    ],
                }
            ],
            "modalities": ["text", "audio"],
            "audio": {
                "voice": voice,
                "format": "wav",
            },
            "stream": True,
            "stream_options": {"include_usage": True},
        }
        timeout = httpx.Timeout(timeout=60.0, connect=5.0)
        chunk_bytes: list[bytes] = []
        with httpx.Client(timeout=timeout) as client:
            with client.stream("POST", url, headers=headers, json=payload) as resp:
                resp.raise_for_status()
                content_type = (resp.headers.get("content-type") or "").lower()
                if content_type.startswith("audio/"):
                    return resp.read()

                for line in resp.iter_lines():
                    if not line:
                        continue
                    if not line.startswith("data: "):
                        continue
                    data_str = line[6:]
                    if data_str == "[DONE]":
                        break
                    try:
                        obj = json.loads(data_str)
                    except Exception:
                        continue

                    choices = obj.get("choices")
                    if not isinstance(choices, list) or not choices:
                        continue
                    delta = choices[0].get("delta")
                    if not isinstance(delta, dict):
                        continue
                    audio_obj = delta.get("audio")
                    if isinstance(audio_obj, dict):
                        encoded = audio_obj.get("data")
                        if isinstance(encoded, str) and encoded:
                            try:
                                chunk_bytes.append(base64.b64decode(encoded))
                            except Exception:
                                continue

        if chunk_bytes:
            return b"".join(chunk_bytes)

        payload["stream"] = False
        payload.pop("stream_options", None)
        with httpx.Client(timeout=timeout) as client:
            resp = client.post(url, headers=headers, json=payload)
            resp.raise_for_status()
            data = resp.json()
        audio_bytes = TTSService._extract_audio_bytes_from_json(data)
        if audio_bytes:
            return audio_bytes
        raise ValueError("audio payload missing in qwen response")

    @staticmethod
    def _write_silence_wav(target_file: Path, duration_sec: float = 1.2, sample_rate: int = 16000) -> None:
        frame_count = int(duration_sec * sample_rate)
        with wave.open(str(target_file), "wb") as wav:
            wav.setnchannels(1)
            wav.setsampwidth(2)
            wav.setframerate(sample_rate)
            wav.writeframes(b"\x00\x00" * frame_count)

    @staticmethod
    def synthesize_to_file(text: str, voice_name: str | None = None, output_key: str | None = None) -> dict[str, str]:
        voice = (voice_name or tts_runtime.voice_name or "Chelsie").strip()
        base_dir = Path(settings.generated_local_dir)
        target_dir = base_dir / "tts"
        os.makedirs(target_dir, exist_ok=True)

        safe_key = (output_key or "preview").replace("/", "_").replace("\\", "_")
        target_file = target_dir / f"{safe_key}.wav"
        TTSService._write_silence_wav(target_file=target_file)
        audio_url = f"/generated/tts/{safe_key}.wav"

        if tts_runtime.provider == "qwen":
            if not tts_runtime.api_key:
                return {
                    "source": "fallback",
                    "audio_url": audio_url,
                    "note": "missing api key",
                }

            try:
                audio_bytes = TTSService._request_qwen_tts(text=text, voice=voice)
                if not audio_bytes:
                    raise ValueError("empty tts response")

                if audio_bytes.startswith(b"RIFF") and b"WAVE" in audio_bytes[:32]:
                    target_file.write_bytes(audio_bytes)
                else:
                    TTSService._write_pcm16_wav(target_file=target_file, pcm_bytes=audio_bytes)
                return {
                    "source": "qwen",
                    "audio_url": audio_url,
                    "note": "qwen tts ok",
                }
            except Exception as exc:
                logger.warning("tts_request_failed: %s", str(exc))
                try:
                    logger.warning("tts_response_fallback model=%s voice=%s", tts_runtime.model, voice)
                except Exception:
                    pass
                TTSService._write_silence_wav(target_file=target_file)
                return {
                    "source": "fallback",
                    "audio_url": audio_url,
                    "note": "qwen failed, fallback wav",
                }

        return {
            "source": "mock",
            "audio_url": audio_url,
            "note": f"mock tts for: {text[:24]}",
        }

    @staticmethod
    def synthesize_preview(text: str, voice_name: str | None = None) -> dict[str, str]:
        voice = (voice_name or tts_runtime.voice_name or "Chelsie").strip()
        return TTSService.synthesize_to_file(
            text=text,
            voice_name=voice,
            output_key=f"preview_{voice.lower()}",
        )
