def test_requires_token_for_dashboard(client) -> None:
    res = client.get("/api/v1/dashboard/overview")
    assert res.status_code == 401


def test_invalid_token_format_for_dashboard(client) -> None:
    res = client.get(
        "/api/v1/dashboard/overview",
        headers={"Authorization": "Token bad-format"},
    )
    assert res.status_code == 401


def test_patient_can_create_own_media(client_patient, monkeypatch) -> None:
    from app.services.media_service import MediaService

    class _Result:
        id = 88

    monkeypatch.setattr(MediaService, "create_asset", lambda *_args, **_kwargs: _Result())
    res = client_patient.post(
        "/api/v1/media",
        json={
            "patient_user_id": 1,
            "asset_type": "PHOTO",
            "title": "x",
            "description": "x",
            "file_path": "/x.jpg",
        },
    )
    assert res.status_code == 200
    assert res.json()["id"] == 88


def test_patient_cannot_create_other_patient_media(client_patient) -> None:
    res = client_patient.post(
        "/api/v1/media",
        json={
            "patient_user_id": 2,
            "asset_type": "PHOTO",
            "title": "x",
            "description": "x",
            "file_path": "/x.jpg",
        },
    )
    assert res.status_code == 403


def test_patient_can_list_own_media(client_patient, monkeypatch) -> None:
    from app.services.media_service import MediaService
    from app.schemas.media import MediaAssetItem, MediaAssetListResponse
    from datetime import datetime, timezone

    monkeypatch.setattr(
        MediaService,
        "list_assets",
        lambda *_args, **_kwargs: MediaAssetListResponse(
            total=1,
            items=[
                MediaAssetItem(
                    id=1,
                    title="demo",
                    asset_type="PHOTO",
                    file_path="/x.jpg",
                    created_at=datetime.now(timezone.utc),
                )
            ],
        ),
    )
    res = client_patient.get("/api/v1/media", params={"patient_user_id": 1})
    assert res.status_code == 200


def test_patient_cannot_list_other_patient_media(client_patient) -> None:
    res = client_patient.get("/api/v1/media", params={"patient_user_id": 2})
    assert res.status_code == 403


def test_patient_cannot_access_linked_patients(client_patient) -> None:
    res = client_patient.get("/api/v1/auth/linked-patients")
    assert res.status_code == 403


def test_patient_cannot_create_other_patient_session(client_patient) -> None:
    res = client_patient.post("/api/v1/mailbox/sessions", json={"patient_user_id": 2})
    assert res.status_code == 403


def test_patient_cannot_send_message_to_other_patient_session(client_patient, monkeypatch) -> None:
    from app.services.mailbox_service import MailboxService

    class _Detail:
        patient_user_id = 2

    monkeypatch.setattr(MailboxService, "get_session_detail", lambda *_args, **_kwargs: _Detail())
    res = client_patient.post(
        "/api/v1/mailbox/sessions/99/messages",
        json={"content": "test", "response_ms": 1000},
    )
    assert res.status_code == 403


def test_patient_cannot_complete_other_patient_session(client_patient, monkeypatch) -> None:
    from app.services.mailbox_service import MailboxService

    class _Detail:
        patient_user_id = 2

    monkeypatch.setattr(MailboxService, "get_session_detail", lambda *_args, **_kwargs: _Detail())
    res = client_patient.post("/api/v1/mailbox/sessions/99/complete")
    assert res.status_code == 403
