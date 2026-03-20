from sqlalchemy import text
from sqlalchemy.orm import Session

from fastapi import APIRouter, Depends

from app.api.deps import CurrentUser, require_roles
from app.api.response_docs import ERROR_401, ERROR_403, ERROR_422, ERROR_500
from app.db.mysql import get_db
from app.db.neo4j import verify_neo4j
from app.models.user import UserRole
from app.schemas.system import (
    LLMConfigRequest,
    LLMConfigResponse,
    LLMTestRequest,
    LLMTestResponse,
    SystemHealthCheckResponse,
    TTSConfigRequest,
    TTSConfigResponse,
    TTSTestRequest,
    TTSTestResponse,
)
from app.services.llm_service import LLMService, llm_runtime
from app.services.tts_service import TTSService, tts_runtime

router = APIRouter(prefix="/system", tags=["system"])


@router.get(
    "/llm",
    summary="Get current runtime LLM configuration",
    operation_id="systemGetLlmConfig",
    response_model=LLMConfigResponse,
    responses={**ERROR_401, **ERROR_403, **ERROR_500},
)
def get_llm_config(_: CurrentUser = Depends(require_roles(UserRole.CAREGIVER))) -> LLMConfigResponse:
    return LLMConfigResponse(
        provider=llm_runtime.provider,
        api_base=llm_runtime.api_base,
        model=llm_runtime.model,
        api_key_masked=llm_runtime.masked_key(),
        enabled=bool(llm_runtime.api_key) if llm_runtime.provider == "qwen" else True,
    )


@router.post(
    "/llm",
    summary="Update runtime LLM configuration",
    operation_id="systemUpdateLlmConfig",
    response_model=LLMConfigResponse,
    responses={**ERROR_401, **ERROR_403, **ERROR_422, **ERROR_500},
)
def update_llm_config(
    payload: LLMConfigRequest,
    _: CurrentUser = Depends(require_roles(UserRole.CAREGIVER)),
) -> LLMConfigResponse:
    llm_runtime.update(
        provider=payload.provider,
        api_base=payload.api_base,
        model=payload.model,
        api_key=payload.api_key,
    )
    return get_llm_config()


@router.post(
    "/llm/test",
    summary="Test LLM response by input text",
    operation_id="systemTestLlm",
    response_model=LLMTestResponse,
    responses={**ERROR_401, **ERROR_403, **ERROR_422, **ERROR_500},
)
def test_llm(
    payload: LLMTestRequest,
    _: CurrentUser = Depends(require_roles(UserRole.CAREGIVER)),
) -> LLMTestResponse:
    return LLMTestResponse(reply=LLMService.generate_reply(payload.text))


@router.get(
    "/tts",
    summary="Get current runtime TTS configuration",
    operation_id="systemGetTtsConfig",
    response_model=TTSConfigResponse,
    responses={**ERROR_401, **ERROR_403, **ERROR_500},
)
def get_tts_config(_: CurrentUser = Depends(require_roles(UserRole.CAREGIVER))) -> TTSConfigResponse:
    return TTSConfigResponse(
        provider=tts_runtime.provider,
        api_base=tts_runtime.api_base,
        model=tts_runtime.model,
        voice_name=tts_runtime.voice_name,
        api_key_masked=tts_runtime.masked_key(),
        enabled=bool(tts_runtime.api_key) if tts_runtime.provider == "qwen" else True,
    )


@router.post(
    "/tts",
    summary="Update runtime TTS configuration",
    operation_id="systemUpdateTtsConfig",
    response_model=TTSConfigResponse,
    responses={**ERROR_401, **ERROR_403, **ERROR_422, **ERROR_500},
)
def update_tts_config(
    payload: TTSConfigRequest,
    _: CurrentUser = Depends(require_roles(UserRole.CAREGIVER)),
) -> TTSConfigResponse:
    tts_runtime.update(
        provider=payload.provider,
        api_base=payload.api_base,
        model=payload.model,
        voice_name=payload.voice_name,
        api_key=payload.api_key,
    )
    return get_tts_config()


@router.post(
    "/tts/test",
    summary="Test TTS synthesis preview",
    operation_id="systemTestTts",
    response_model=TTSTestResponse,
    responses={**ERROR_401, **ERROR_403, **ERROR_422, **ERROR_500},
)
def test_tts(
    payload: TTSTestRequest,
    _: CurrentUser = Depends(require_roles(UserRole.CAREGIVER)),
) -> TTSTestResponse:
    result = TTSService.synthesize_preview(text=payload.text, voice_name=payload.voice_name)
    return TTSTestResponse(source=result["source"], audio_url=result["audio_url"], note=result["note"])


@router.get(
    "/health-check",
    summary="Check runtime dependency status",
    operation_id="systemHealthCheck",
    response_model=SystemHealthCheckResponse,
    responses={**ERROR_401, **ERROR_403, **ERROR_500},
)
def health_check(
    db: Session = Depends(get_db),
    _: CurrentUser = Depends(require_roles(UserRole.CAREGIVER)),
) -> SystemHealthCheckResponse:
    mysql_ok = True
    try:
        db.execute(text("SELECT 1"))
    except Exception:
        mysql_ok = False

    neo4j_ok = verify_neo4j()

    if llm_runtime.provider == "mock":
        llm_ok = True
        llm_detail = "mock provider"
    elif not llm_runtime.api_key:
        llm_ok = False
        llm_detail = "missing api key"
    else:
        _reply, source = LLMService.generate_reply_with_source(
            [{"role": "user", "content": "hello"}]
        )
        llm_ok = source == "qwen"
        llm_detail = "qwen ok" if llm_ok else "fallback"

    if tts_runtime.provider == "mock":
        tts_ok = True
        tts_detail = "mock provider"
    elif not tts_runtime.api_key:
        tts_ok = False
        tts_detail = "missing api key"
    else:
        preview = TTSService.synthesize_preview("hello", voice_name=tts_runtime.voice_name)
        tts_ok = preview["source"] == "qwen"
        tts_detail = "qwen ok" if tts_ok else preview["note"]

    return SystemHealthCheckResponse(
        mysql=mysql_ok,
        neo4j=neo4j_ok,
        llm=llm_ok,
        llm_detail=llm_detail,
        tts=tts_ok,
        tts_detail=tts_detail,
    )
