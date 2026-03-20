import time
import ipaddress
import base64
import mimetypes
from pathlib import Path
from urllib.parse import quote
from urllib.parse import urlparse
from urllib.parse import unquote

import httpx

from app.core.config import settings


class PhotoMotionService:
    @staticmethod
    def _is_local_or_private_host(hostname: str | None) -> bool:
        host = (hostname or "").strip().lower()
        if not host:
            return True
        if host in {"localhost", "0.0.0.0", "127.0.0.1", "::1"}:
            return True
        if host.endswith(".local"):
            return True

        try:
            ip = ipaddress.ip_address(host)
            return (
                ip.is_loopback
                or ip.is_private
                or ip.is_link_local
                or ip.is_reserved
                or ip.is_unspecified
            )
        except ValueError:
            return False

    @staticmethod
    def _assert_image_url_reachable_by_dashscope(image_url: str) -> None:
        parsed = urlparse(image_url)
        if parsed.scheme not in {"http", "https"}:
            raise ValueError("source image url must start with http:// or https://")

        if PhotoMotionService._is_local_or_private_host(parsed.hostname):
            raise RuntimeError(
                "DashScope cannot fetch local/private image URL. "
                "Please set PROJECTOR_PUBLIC_BASE_URL to a public domain (for example via ngrok)."
            )

    @staticmethod
    def _resolve_source_path_from_storage_url(path_text: str) -> Path:
        if path_text.startswith("/media-files/"):
            relative = unquote(path_text.replace("/media-files/", "", 1))
            return Path(settings.media_local_dir) / relative
        if path_text.startswith("/generated/"):
            relative = unquote(path_text.replace("/generated/", "", 1))
            return Path(settings.generated_local_dir) / relative
        raise ValueError("unsupported storage url path")

    @staticmethod
    def _guess_image_mime(source_path: Path) -> str:
        mime, _ = mimetypes.guess_type(source_path.name)
        if mime in {"image/jpeg", "image/png", "image/webp", "image/bmp"}:
            return mime

        suffix = source_path.suffix.lower()
        if suffix in {".jpg", ".jpeg"}:
            return "image/jpeg"
        if suffix == ".png":
            return "image/png"
        if suffix == ".webp":
            return "image/webp"
        if suffix == ".bmp":
            return "image/bmp"

        raise ValueError("unsupported image format; only jpg/jpeg/png/webp/bmp are allowed")

    @staticmethod
    def _encode_image_as_data_uri(source_path: Path) -> str:
        path = source_path.resolve()
        if not path.exists() or not path.is_file():
            raise FileNotFoundError(f"source image not found: {source_path}")

        size = path.stat().st_size
        if size > 10 * 1024 * 1024:
            raise ValueError("source image exceeds 10MB limit for DashScope image input")

        mime = PhotoMotionService._guess_image_mime(path)
        payload = base64.b64encode(path.read_bytes()).decode("ascii")
        return f"data:{mime};base64,{payload}"

    @staticmethod
    def _resolve_dashscope_image_input(source_file: str) -> str:
        text = (source_file or "").strip()
        if not text:
            raise ValueError("source image is empty")

        if text.startswith("data:image/"):
            return text

        if text.startswith("http://") or text.startswith("https://"):
            parsed = urlparse(text)
            if not PhotoMotionService._is_local_or_private_host(parsed.hostname):
                return text

            path = parsed.path or ""
            if not (path.startswith("/media-files/") or path.startswith("/generated/")):
                raise RuntimeError(
                    "DashScope cannot fetch local/private image URL, and this URL cannot be mapped to local storage"
                )

            source_path = PhotoMotionService._resolve_source_path_from_storage_url(path)
            return PhotoMotionService._encode_image_as_data_uri(source_path)

        if text.startswith("/media-files/") or text.startswith("/generated/"):
            source_path = PhotoMotionService._resolve_source_path_from_storage_url(text)
            return PhotoMotionService._encode_image_as_data_uri(source_path)

        source_path = PhotoMotionService._resolve_source_path(text)
        return PhotoMotionService._encode_image_as_data_uri(source_path)

    @staticmethod
    def _resolve_source_path(source_file: str) -> Path:
        src_path = Path(source_file)
        if src_path.exists():
            return src_path

        alt = Path.cwd() / source_file.lstrip("/")
        if alt.exists():
            return alt

        raise FileNotFoundError(f"source file not found: {source_file}")

    @staticmethod
    def _resolve_public_image_url(source_file: str) -> str:
        text = (source_file or "").strip()
        if text.startswith("http://") or text.startswith("https://"):
            return text

        public_base = settings.projector_public_base_url.rstrip("/")
        if not public_base.startswith("http://") and not public_base.startswith("https://"):
            raise ValueError("PROJECTOR_PUBLIC_BASE_URL must start with http:// or https://")

        if text.startswith("/media-files/") or text.startswith("/generated/"):
            return f"{public_base}{text}"

        src_path = PhotoMotionService._resolve_source_path(text)
        media_dir = Path(settings.media_local_dir).resolve()
        try:
            rel_path = src_path.resolve().relative_to(media_dir)
            rel_url = quote(str(rel_path).replace("\\", "/"), safe="/-_.")
            return f"{public_base}/media-files/{rel_url}"
        except Exception:
            pass

        generated_dir = Path(settings.generated_local_dir).resolve()
        try:
            rel_path = src_path.resolve().relative_to(generated_dir)
            rel_url = quote(str(rel_path).replace("\\", "/"), safe="/-_.")
            return f"{public_base}/generated/{rel_url}"
        except Exception:
            pass

        raise ValueError("source image path is not publicly accessible")

    @staticmethod
    def _extract_task_id(data: dict) -> str | None:
        output = data.get("output") if isinstance(data, dict) else None
        if isinstance(output, dict):
            value = output.get("task_id") or output.get("id")
            if value is not None:
                return str(value)

        value = data.get("task_id") if isinstance(data, dict) else None
        if value is not None:
            return str(value)
        return None

    @staticmethod
    def _extract_status(data: dict) -> str:
        output = data.get("output") if isinstance(data, dict) else None
        if isinstance(output, dict):
            status = output.get("task_status") or output.get("status")
            if isinstance(status, str):
                return status.upper()

        status = data.get("status") if isinstance(data, dict) else None
        if isinstance(status, str):
            return status.upper()

        return "UNKNOWN"

    @staticmethod
    def _extract_result_video_url(data: dict) -> str | None:
        output = data.get("output") if isinstance(data, dict) else None
        if isinstance(output, dict):
            direct = output.get("video_url") or output.get("url") or output.get("result_url")
            if isinstance(direct, str) and direct:
                return direct

            results = output.get("results")
            if isinstance(results, list):
                for item in results:
                    if isinstance(item, dict):
                        candidate = item.get("url") or item.get("video_url")
                        if isinstance(candidate, str) and candidate:
                            return candidate
                    if isinstance(item, str) and item:
                        return item

        result = data.get("result") if isinstance(data, dict) else None
        if isinstance(result, dict):
            candidate = result.get("video_url") or result.get("url")
            if isinstance(candidate, str) and candidate:
                return candidate

        return None

    @staticmethod
    def _extract_error_message(data: dict) -> str:
        output = data.get("output") if isinstance(data, dict) else None
        if isinstance(output, dict):
            for key in ("message", "error", "error_message"):
                value = output.get(key)
                if isinstance(value, str) and value.strip():
                    return value.strip()

        for key in ("message", "error", "error_message"):
            value = data.get(key) if isinstance(data, dict) else None
            if isinstance(value, str) and value.strip():
                return value.strip()

        return "video generation failed"

    @staticmethod
    def _build_status_url(task_id: str) -> str:
        status_path = settings.projector_status_path
        if "{task_id}" in status_path:
            resolved = status_path.format(task_id=task_id)
        elif status_path.endswith("/"):
            resolved = f"{status_path}{task_id}"
        else:
            resolved = f"{status_path}/{task_id}"
        return f"{settings.projector_api_base.rstrip('/')}{resolved}"

    @staticmethod
    def _download_file(source_url: str, target_file: Path) -> None:
        timeout = httpx.Timeout(timeout=float(settings.projector_request_timeout_sec), connect=5.0)
        target_file.parent.mkdir(parents=True, exist_ok=True)
        with httpx.Client(timeout=timeout) as client:
            with client.stream("GET", source_url) as resp:
                resp.raise_for_status()
                with target_file.open("wb") as f:
                    for chunk in resp.iter_bytes():
                        if chunk:
                            f.write(chunk)

    @staticmethod
    def _response_error_text(resp: httpx.Response) -> str:
        try:
            data = resp.json()
            if isinstance(data, dict):
                for key in ("message", "error_message", "error", "code"):
                    value = data.get(key)
                    if isinstance(value, str) and value.strip():
                        return value.strip()

                output = data.get("output")
                if isinstance(output, dict):
                    for key in ("message", "error_message", "error", "code"):
                        value = output.get(key)
                        if isinstance(value, str) and value.strip():
                            return value.strip()
        except Exception:
            pass

        text = (resp.text or "").strip()
        if text:
            return text[:300]
        return f"HTTP {resp.status_code}"

    @staticmethod
    def _raise_for_dashscope_error(resp: httpx.Response, stage: str) -> None:
        if resp.status_code < 400:
            return
        reason = PhotoMotionService._response_error_text(resp)
        raise RuntimeError(f"DashScope {stage} failed ({resp.status_code}): {reason}")

    @staticmethod
    def create_motion_video(source_file: str, target_file: str, prompt_text: str | None = None) -> str:
        if settings.projector_provider != "qwen" or not settings.projector_api_key:
            raise RuntimeError("projector qwen provider is not enabled")

        image_input = PhotoMotionService._resolve_dashscope_image_input(source_file)
        submit_url = f"{settings.projector_api_base.rstrip('/')}{settings.projector_submit_path}"
        headers = {
            "Authorization": f"Bearer {settings.projector_api_key}",
            "Content-Type": "application/json",
            "X-DashScope-Async": "enable",
        }
        payload = {
            "model": settings.projector_model,
            "input": {
                "img_url": image_input,
                "prompt": (prompt_text or "请让照片中的场景自然动态化，镜头稳定、温和。"),
            },
            "parameters": {
                "resolution": "720P",
            },
        }

        timeout = httpx.Timeout(timeout=float(settings.projector_request_timeout_sec), connect=5.0)
        with httpx.Client(timeout=timeout) as client:
            submit_resp = client.post(submit_url, headers=headers, json=payload)
            PhotoMotionService._raise_for_dashscope_error(submit_resp, "submit")
            submit_data = submit_resp.json()

            video_url = PhotoMotionService._extract_result_video_url(submit_data)
            if video_url:
                dst = Path(target_file)
                PhotoMotionService._download_file(video_url, dst)
                return str(dst.as_posix())

            task_id = PhotoMotionService._extract_task_id(submit_data)
            if not task_id:
                raise RuntimeError("qwen video submit succeeded but task id missing")

            status_url = PhotoMotionService._build_status_url(task_id)
            started = time.monotonic()
            timeout_sec = max(int(settings.projector_result_timeout_sec), 30)
            interval_sec = max(int(settings.projector_poll_interval_sec), 1)

            while True:
                status_resp = client.get(status_url, headers=headers)
                PhotoMotionService._raise_for_dashscope_error(status_resp, "poll")
                status_data = status_resp.json()
                status = PhotoMotionService._extract_status(status_data)

                if status in {"SUCCEEDED", "SUCCESS", "COMPLETED"}:
                    final_video_url = PhotoMotionService._extract_result_video_url(status_data)
                    if not final_video_url:
                        raise RuntimeError("qwen task completed but video url missing")
                    dst = Path(target_file)
                    PhotoMotionService._download_file(final_video_url, dst)
                    return str(dst.as_posix())

                if status in {"FAILED", "CANCELED", "CANCELLED"}:
                    raise RuntimeError(PhotoMotionService._extract_error_message(status_data))

                if time.monotonic() - started >= timeout_sec:
                    raise TimeoutError(f"qwen task polling timeout after {timeout_sec}s")
                time.sleep(interval_sec)
