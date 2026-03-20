from datetime import datetime, timezone

import pytest

from app.schemas.dashboard import (
    DashboardCalendarResponse,
    DashboardDayDetailResponse,
    DashboardDistributionItem,
    DashboardDistributionResponse,
    DashboardOverviewResponse,
    DashboardScoreSeriesResponse,
    DashboardTrendResponse,
    CalendarDayItem,
    DayMessageItem,
    DayScoreItem,
    ScoreSeriesPoint,
    TrendPoint,
)
from app.schemas.mailbox import (
    MailboxCompleteResponse,
    MailboxMessageResponse,
    MailboxSessionCreateResponse,
    MailboxSessionDetailResponse,
)
from app.schemas.care_plan import (
    CarePlanBootstrapResponse,
    CarePlanProfileItem,
    CarePlanProfileResponse,
    CarePlanProfileSaveResponse,
    CarePlanStrategyItem,
    CarePlanWeeklyMetrics,
    CarePlanWeeklyRefreshResponse,
)
from app.schemas.media import MediaAssetCreateResponse, MediaAssetItem, MediaAssetListResponse
from app.schemas.projector import ProjectorTaskCreateResponse, ProjectorTaskStatusResponse


def test_auth_login_success(client, monkeypatch) -> None:
    from app.services.auth_service import AuthService

    monkeypatch.setattr(AuthService, "login", lambda *_: ("token-demo", 2, "CAREGIVER"))
    res = client.post(
        "/api/v1/auth/login",
        json={"username": "caregiver_demo", "password": "12345678"},
    )
    assert res.status_code == 200
    assert res.json()["access_token"] == "token-demo"


def test_auth_me_unauthorized(client) -> None:
    res = client.get("/api/v1/auth/me")
    assert res.status_code == 401


def test_auth_me_success(client_caregiver) -> None:
    res = client_caregiver.get("/api/v1/auth/me")
    assert res.status_code == 200
    assert res.json()["role"] == "CAREGIVER"


def test_auth_linked_patients_success(client_caregiver, monkeypatch) -> None:
    from app.repositories.user_repository import UserRepository

    class _Patient:
        def __init__(self, user_id: int, username: str, real_name: str):
            self.id = user_id
            self.username = username
            self.real_name = real_name

    monkeypatch.setattr(
        UserRepository,
        "list_linked_patients",
        lambda *_args, **_kwargs: [_Patient(1, "patient_demo", "测试患者")],
    )
    res = client_caregiver.get("/api/v1/auth/linked-patients")
    assert res.status_code == 200
    assert res.json()["items"][0]["user_id"] == 1


def test_media_list_success(client_caregiver, monkeypatch) -> None:
    from app.services.media_service import MediaService

    mock_resp = MediaAssetListResponse(
        total=1,
        items=[
            MediaAssetItem(
                id=1,
                title="old photo",
                asset_type="PHOTO",
                file_path="/assets/photo.jpg",
                created_at=datetime.now(timezone.utc),
            )
        ],
    )
    monkeypatch.setattr(MediaService, "list_assets", lambda *_args, **_kwargs: mock_resp)
    res = client_caregiver.get("/api/v1/media", params={"patient_user_id": 1})
    assert res.status_code == 200
    assert res.json()["total"] == 1


def test_media_list_success_for_patient_self(client_patient, monkeypatch) -> None:
    from app.services.media_service import MediaService

    mock_resp = MediaAssetListResponse(
        total=1,
        items=[
            MediaAssetItem(
                id=1,
                title="old photo",
                asset_type="PHOTO",
                file_path="/assets/photo.jpg",
                created_at=datetime.now(timezone.utc),
            )
        ],
    )
    monkeypatch.setattr(MediaService, "list_assets", lambda *_args, **_kwargs: mock_resp)
    res = client_patient.get("/api/v1/media", params={"patient_user_id": 1})
    assert res.status_code == 200
    assert res.json()["total"] == 1


def test_media_create_photo_success(client_caregiver, monkeypatch) -> None:
    from app.services.graph_service import GraphService
    from app.services.media_service import MediaService

    monkeypatch.setattr(MediaService, "create_asset", lambda *_args, **_kwargs: MediaAssetCreateResponse(id=9))
    calls = {"count": 0}

    def _mock_graph(_self, _payload):
        calls["count"] += 1

    monkeypatch.setattr(GraphService, "upsert_photo_relations", _mock_graph)
    res = client_caregiver.post(
        "/api/v1/media",
        json={
            "patient_user_id": 1,
            "asset_type": "PHOTO",
            "title": "old photo",
            "description": "demo",
            "file_path": "/assets/photo.jpg",
            "thumbnail_path": "/assets/thumb.jpg",
            "location_text": "河南",
        },
    )
    assert res.status_code == 200
    assert res.json()["id"] == 9
    assert calls["count"] == 1


def test_dashboard_overview_and_trend(client_caregiver, monkeypatch) -> None:
    from app.services.dashboard_service import DashboardService

    monkeypatch.setattr(
        DashboardService,
        "get_overview",
        lambda *_: DashboardOverviewResponse(
            patient_count=1,
            media_count=2,
            assessment_count=3,
            projector_success_count=4,
            projector_failed_count=1,
            llm_source_qwen_count=6,
            llm_source_fallback_count=2,
        ),
    )
    monkeypatch.setattr(
        DashboardService,
        "get_trend",
        lambda *_args, **_kwargs: DashboardTrendResponse(
            patient_user_id=1,
            granularity="day",
            points=[TrendPoint(date="2026-03-11", avg_total_score=80.5, session_count=2)],
        ),
    )

    res1 = client_caregiver.get("/api/v1/dashboard/overview")
    res2 = client_caregiver.get(
        "/api/v1/dashboard/trend", params={"patient_user_id": 1, "granularity": "day"}
    )
    assert res1.status_code == 200
    assert res2.status_code == 200
    assert res2.json()["points"][0]["session_count"] == 2


def test_dashboard_distribution(client_caregiver, monkeypatch) -> None:
    from app.services.dashboard_service import DashboardService

    monkeypatch.setattr(
        DashboardService,
        "get_distribution",
        lambda *_args, **_kwargs: DashboardDistributionResponse(
            patient_user_id=1,
            media_type_distribution=[
                DashboardDistributionItem(label="PHOTO", value=3),
                DashboardDistributionItem(label="AUDIO", value=1),
            ],
            projector_status_distribution=[
                DashboardDistributionItem(label="SUCCESS", value=4),
                DashboardDistributionItem(label="FAILED", value=1),
            ],
        ),
    )

    res = client_caregiver.get("/api/v1/dashboard/distribution", params={"patient_user_id": 1})
    assert res.status_code == 200
    assert res.json()["media_type_distribution"][0]["label"] == "PHOTO"


def test_dashboard_calendar_day_detail_and_score_series(client_caregiver, monkeypatch) -> None:
    from app.services.dashboard_service import DashboardService

    monkeypatch.setattr(
        DashboardService,
        "get_calendar",
        lambda *_args, **_kwargs: DashboardCalendarResponse(
            patient_user_id=1,
            year=2026,
            month=3,
            days=[
                CalendarDayItem(
                    date="2026-03-12",
                    session_count=1,
                    completed_session_count=1,
                    avg_total_score=78.5,
                    has_checkin=True,
                )
            ],
        ),
    )
    monkeypatch.setattr(
        DashboardService,
        "get_day_detail",
        lambda *_args, **_kwargs: DashboardDayDetailResponse(
            patient_user_id=1,
            date="2026-03-12",
            session_count=1,
            user_message_count=4,
            assistant_message_count=4,
            avg_total_score=78.5,
            summary_text="状态稳定",
            scores=[
                DayScoreItem(
                    snapshot_id=5,
                    total_score=78.5,
                    memory_score=76.0,
                    orientation_score=80.0,
                    language_score=79.5,
                    mood_tag="stable",
                    created_at="2026-03-12T10:00:00",
                )
            ],
            messages=[
                DayMessageItem(
                    id=11,
                    session_id=8,
                    role="USER",
                    content="我记得那条老街",
                    created_at="2026-03-12T09:58:00",
                )
            ],
        ),
    )
    monkeypatch.setattr(
        DashboardService,
        "get_score_series",
        lambda *_args, **_kwargs: DashboardScoreSeriesResponse(
            patient_user_id=1,
            days=90,
            points=[
                ScoreSeriesPoint(date="2026-03-10", avg_total_score=72.0, session_count=1),
                ScoreSeriesPoint(date="2026-03-12", avg_total_score=78.5, session_count=1),
            ],
        ),
    )

    res_calendar = client_caregiver.get(
        "/api/v1/dashboard/calendar",
        params={"patient_user_id": 1, "year": 2026, "month": 3},
    )
    res_day = client_caregiver.get(
        "/api/v1/dashboard/day-detail",
        params={"patient_user_id": 1, "target_date": "2026-03-12"},
    )
    res_series = client_caregiver.get(
        "/api/v1/dashboard/score-series",
        params={"patient_user_id": 1, "days": 90},
    )

    assert res_calendar.status_code == 200
    assert res_day.status_code == 200
    assert res_series.status_code == 200
    assert res_calendar.json()["days"][0]["has_checkin"] is True
    assert res_day.json()["user_message_count"] == 4
    assert len(res_series.json()["points"]) == 2


def test_projector_builds_video_for_photo(client_caregiver, monkeypatch, tmp_path) -> None:
    from app.services.projector_service import ProjectorService

    monkeypatch.setattr(
        ProjectorService,
        "execute_task",
        lambda *_args, **_kwargs: ProjectorTaskStatusResponse(
            task_id=9,
            status="SUCCESS",
            result_media_path="/generated/projector/task_9.mp4",
            error_message=None,
            updated_at=datetime.now(timezone.utc),
        ),
    )
    res = client_caregiver.post("/api/v1/projector/tasks/9/execute")
    assert res.status_code == 200
    assert res.json()["result_media_path"].endswith(".mp4")


def test_projector_endpoints(client_caregiver, monkeypatch) -> None:
    from app.services.projector_service import ProjectorService

    monkeypatch.setattr(
        ProjectorService,
        "create_task",
        lambda *_args, **_kwargs: ProjectorTaskCreateResponse(
            task_id=7,
            status="SUCCESS",
            mode="mock",
            callback_endpoint="/api/v1/projector/callback",
        ),
    )
    monkeypatch.setattr(
        ProjectorService,
        "get_task_status",
        lambda *_args, **_kwargs: ProjectorTaskStatusResponse(
            task_id=7,
            status="SUCCESS",
            result_media_path="/generated/7.mp4",
            error_message=None,
            updated_at=datetime.now(timezone.utc),
        ),
    )

    res1 = client_caregiver.post(
        "/api/v1/projector/tasks",
        json={"patient_user_id": 1, "media_asset_id": 1, "prompt_text": "demo", "voice_name": "zh"},
    )
    res2 = client_caregiver.get("/api/v1/projector/tasks/7")
    assert res1.status_code == 200
    assert res2.status_code == 200
    assert res2.json()["status"] == "SUCCESS"


def test_projector_callback_success(client_caregiver, monkeypatch) -> None:
    from app.services.projector_service import ProjectorService
    from fastapi import HTTPException, status

    monkeypatch.setattr(
        ProjectorService,
        "apply_callback",
        lambda *_args, **_kwargs: ProjectorTaskStatusResponse(
            task_id=7,
            status="SUCCESS",
            result_media_path="/generated/7.mp4",
            error_message=None,
            updated_at=datetime.now(timezone.utc),
        ),
    )

    res = client_caregiver.post(
        "/api/v1/projector/callback",
        json={"task_id": 7, "status": "SUCCESS", "result_media_path": "/generated/7.mp4"},
    )
    assert res.status_code == 200
    assert res.json()["status"] == "SUCCESS"

    def _raise_404(*_args, **_kwargs):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Task not found")

    monkeypatch.setattr(ProjectorService, "apply_callback", _raise_404)
    res_not_found = client_caregiver.post(
        "/api/v1/projector/callback",
        json={"task_id": 9999, "status": "FAILED", "error_message": "not found"},
    )
    assert res_not_found.status_code == 404


def test_projector_execute_endpoint(client_caregiver, monkeypatch) -> None:
    from app.services.projector_service import ProjectorService

    monkeypatch.setattr(
        ProjectorService,
        "execute_task",
        lambda *_args, **_kwargs: ProjectorTaskStatusResponse(
            task_id=8,
            status="SUCCESS",
            result_media_path="/generated/tts/task_8.wav",
            error_message=None,
            updated_at=datetime.now(timezone.utc),
        ),
    )

    res = client_caregiver.post("/api/v1/projector/tasks/8/execute")
    assert res.status_code == 200
    assert res.json()["status"] == "SUCCESS"


def test_patient_projector_flow(client_patient, monkeypatch) -> None:
    from app.services.projector_service import ProjectorService

    monkeypatch.setattr(ProjectorService, "get_task_patient_user_id", lambda *_args, **_kwargs: 1)
    monkeypatch.setattr(
        ProjectorService,
        "create_task",
        lambda *_args, **_kwargs: ProjectorTaskCreateResponse(
            task_id=17,
            status="RUNNING",
            mode="mock",
            callback_endpoint="/api/v1/projector/callback",
        ),
    )
    monkeypatch.setattr(
        ProjectorService,
        "get_task_status",
        lambda *_args, **_kwargs: ProjectorTaskStatusResponse(
            task_id=17,
            status="RUNNING",
            result_media_path=None,
            error_message=None,
            updated_at=datetime.now(timezone.utc),
        ),
    )

    res_create = client_patient.post(
        "/api/v1/projector/tasks",
        json={"patient_user_id": 1, "media_asset_id": 1, "prompt_text": "demo", "voice_name": "zh"},
    )
    res_get = client_patient.get("/api/v1/projector/tasks/17")
    assert res_create.status_code == 200
    assert res_get.status_code == 200
    assert res_get.json()["status"] == "RUNNING"


def test_patient_projector_forbidden_for_other_patient(client_patient, monkeypatch) -> None:
    from app.services.projector_service import ProjectorService

    monkeypatch.setattr(ProjectorService, "get_task_patient_user_id", lambda *_args, **_kwargs: 2)
    res = client_patient.get("/api/v1/projector/tasks/99")
    assert res.status_code == 403


def test_photo_motion_service_builds_public_url_and_extracts_result(tmp_path, monkeypatch) -> None:
    from app.core.config import settings
    from app.services.photo_motion_service import PhotoMotionService

    media_dir = tmp_path / "media"
    media_dir.mkdir(parents=True, exist_ok=True)
    src = media_dir / "album one" / "old photo.jpg"
    src.parent.mkdir(parents=True, exist_ok=True)
    src.write_bytes(b"demo")

    monkeypatch.setattr(settings, "media_local_dir", str(media_dir))
    monkeypatch.setattr(settings, "generated_local_dir", str(tmp_path / "generated"))
    monkeypatch.setattr(settings, "projector_public_base_url", "http://127.0.0.1:8000")

    url = PhotoMotionService._resolve_public_image_url(str(src))
    assert url.startswith("http://127.0.0.1:8000/media-files/")
    assert "old%20photo.jpg" in url

    result_url = PhotoMotionService._extract_result_video_url(
        {"output": {"results": [{"url": "https://example.com/task.mp4"}]}}
    )
    assert result_url == "https://example.com/task.mp4"


def test_photo_motion_service_rejects_local_image_url_for_dashscope() -> None:
    from app.services.photo_motion_service import PhotoMotionService

    with pytest.raises(RuntimeError, match="cannot fetch local/private image URL"):
        PhotoMotionService._assert_image_url_reachable_by_dashscope(
            "http://127.0.0.1:8000/media-files/demo.jpg"
        )


def test_photo_motion_service_accepts_public_image_url_for_dashscope() -> None:
    from app.services.photo_motion_service import PhotoMotionService

    PhotoMotionService._assert_image_url_reachable_by_dashscope(
        "https://public.example.com/media-files/demo.jpg"
    )


def test_photo_motion_service_resolve_dashscope_image_input_as_data_uri(tmp_path, monkeypatch) -> None:
    from app.core.config import settings
    from app.services.photo_motion_service import PhotoMotionService

    media_dir = tmp_path / "media"
    media_dir.mkdir(parents=True, exist_ok=True)
    src = media_dir / "photos" / "demo.png"
    src.parent.mkdir(parents=True, exist_ok=True)
    src.write_bytes(b"\x89PNG\r\n\x1a\n")

    monkeypatch.setattr(settings, "media_local_dir", str(media_dir))

    value = PhotoMotionService._resolve_dashscope_image_input("/media-files/photos/demo.png")
    assert value.startswith("data:image/png;base64,")


def test_photo_motion_service_resolve_local_http_url_to_data_uri(tmp_path, monkeypatch) -> None:
    from app.core.config import settings
    from app.services.photo_motion_service import PhotoMotionService

    media_dir = tmp_path / "media"
    media_dir.mkdir(parents=True, exist_ok=True)
    src = media_dir / "photos" / "demo.jpg"
    src.parent.mkdir(parents=True, exist_ok=True)
    src.write_bytes(b"\xff\xd8\xff\xdb")

    monkeypatch.setattr(settings, "media_local_dir", str(media_dir))

    value = PhotoMotionService._resolve_dashscope_image_input(
        "http://127.0.0.1:8000/media-files/photos/demo.jpg"
    )
    assert value.startswith("data:image/jpeg;base64,")


def test_system_tts_config_and_test(client_caregiver) -> None:
    get_res = client_caregiver.get("/api/v1/system/tts")
    assert get_res.status_code == 200
    assert "provider" in get_res.json()

    update_res = client_caregiver.post(
        "/api/v1/system/tts",
        json={
            "provider": "mock",
            "api_base": "https://dashscope.aliyuncs.com/compatible-mode/v1",
            "model": "qwen-omni-turbo",
            "voice_name": "Chelsie",
            "api_key": "",
        },
    )
    assert update_res.status_code == 200

    test_res = client_caregiver.post(
        "/api/v1/system/tts/test",
        json={"text": "请看向照片中的人物", "voice_name": "Chelsie"},
    )
    assert test_res.status_code == 200
    assert test_res.json()["source"] in {"mock", "qwen", "fallback"}


def test_mailbox_flow(client_caregiver, monkeypatch) -> None:
    from app.services.mailbox_service import MailboxService

    monkeypatch.setattr(
        MailboxService,
        "create_session",
        lambda *_args, **_kwargs: MailboxSessionCreateResponse(session_id=5, status="ACTIVE"),
    )
    monkeypatch.setattr(
        MailboxService,
        "add_user_message",
        lambda *_args, **_kwargs: MailboxMessageResponse(message_id=11, assistant_reply="继续回忆"),
    )
    monkeypatch.setattr(
        MailboxService,
        "complete_session",
        lambda *_args, **_kwargs: MailboxCompleteResponse(session_id=5, status="COMPLETED", snapshot_id=88),
    )
    monkeypatch.setattr(
        MailboxService,
        "get_session_detail",
        lambda *_args, **_kwargs: MailboxSessionDetailResponse(
            session_id=5,
            patient_user_id=1,
            status="COMPLETED",
            started_at=datetime.now(timezone.utc),
            ended_at=datetime.now(timezone.utc),
            messages=[{"id": 1, "role": "USER", "content": "test"}],
        ),
    )

    res1 = client_caregiver.post("/api/v1/mailbox/sessions", json={"patient_user_id": 1})
    res2 = client_caregiver.post(
        "/api/v1/mailbox/sessions/5/messages",
        json={"content": "我记得这张照片", "response_ms": 1200},
    )
    res3 = client_caregiver.post("/api/v1/mailbox/sessions/5/complete")
    res4 = client_caregiver.get("/api/v1/mailbox/sessions/5")

    assert res1.status_code == 200
    assert res2.status_code == 200
    assert res3.status_code == 200
    assert res4.status_code == 200
    assert res3.json()["snapshot_id"] == 88


def test_care_plan_bootstrap_and_weekly_refresh(client_caregiver, monkeypatch) -> None:
    from app.services.care_plan_service import CarePlanService

    strategy = CarePlanStrategyItem(
        strategy_id=101,
        patient_user_id=1,
        week_index=1,
        strategy_prompt="你是温和的记忆引导助手",
        summary_note="首周策略",
        llm_source="fallback",
        status="ACTIVE",
        created_at=datetime.now(timezone.utc),
        updated_at=datetime.now(timezone.utc),
    )
    monkeypatch.setattr(
        CarePlanService,
        "bootstrap_profile_and_strategy",
        lambda *_args, **_kwargs: CarePlanBootstrapResponse(profile_saved=True, strategy=strategy),
    )

    monkeypatch.setattr(
        CarePlanService,
        "refresh_weekly_strategy",
        lambda *_args, **_kwargs: CarePlanWeeklyRefreshResponse(
            metrics=CarePlanWeeklyMetrics(
                user_message_count=8,
                session_count=3,
                avg_total_score=72.5,
                latest_total_score=74.0,
            ),
            strategy=CarePlanStrategyItem(
                strategy_id=102,
                patient_user_id=1,
                week_index=2,
                strategy_prompt="第2周策略",
                summary_note="本周有进步",
                llm_source="qwen",
                status="ACTIVE",
                created_at=datetime.now(timezone.utc),
                updated_at=datetime.now(timezone.utc),
            ),
        ),
    )

    res_bootstrap = client_caregiver.post(
        "/api/v1/care-plan/bootstrap",
        json={"patient_user_id": 1, "profile_text": "老人爱聊年轻时当老师的经历，喜欢看老照片。"},
    )
    res_refresh = client_caregiver.post(
        "/api/v1/care-plan/weekly-refresh",
        json={"patient_user_id": 1, "days": 7},
    )

    assert res_bootstrap.status_code == 200
    assert res_refresh.status_code == 200
    assert res_bootstrap.json()["strategy"]["week_index"] == 1
    assert res_refresh.json()["strategy"]["week_index"] == 2


def test_care_plan_profile_save_and_get(client_caregiver, monkeypatch) -> None:
    from app.services.care_plan_service import CarePlanService

    profile = CarePlanProfileItem(
        patient_user_id=1,
        caregiver_user_id=2,
        profile_text="老人喜欢讲年轻时工作经历，不喜欢被连续追问。",
        created_at=datetime.now(timezone.utc),
        updated_at=datetime.now(timezone.utc),
    )

    monkeypatch.setattr(
        CarePlanService,
        "save_profile",
        lambda *_args, **_kwargs: CarePlanProfileSaveResponse(profile=profile),
    )
    monkeypatch.setattr(
        CarePlanService,
        "get_profile",
        lambda *_args, **_kwargs: CarePlanProfileResponse(profile=profile),
    )

    res_save = client_caregiver.post(
        "/api/v1/care-plan/profile",
        json={"patient_user_id": 1, "profile_text": "老人喜欢讲年轻时工作经历，不喜欢被连续追问。"},
    )
    res_get = client_caregiver.get("/api/v1/care-plan/profile", params={"patient_user_id": 1})

    assert res_save.status_code == 200
    assert res_get.status_code == 200
    assert res_save.json()["profile"]["patient_user_id"] == 1
    assert "喜欢讲" in res_get.json()["profile"]["profile_text"]
