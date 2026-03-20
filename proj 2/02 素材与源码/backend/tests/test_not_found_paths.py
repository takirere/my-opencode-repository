def test_projector_task_not_found(client_caregiver, monkeypatch) -> None:
    from app.services.projector_service import ProjectorService

    monkeypatch.setattr(ProjectorService, "get_task_status", lambda *_args, **_kwargs: None)
    res = client_caregiver.get("/api/v1/projector/tasks/9999")
    assert res.status_code == 404


def test_mailbox_session_not_found(client_caregiver, monkeypatch) -> None:
    from app.services.mailbox_service import MailboxService

    def _raise_error(*_args, **_kwargs):
        raise ValueError("Session not found")

    monkeypatch.setattr(MailboxService, "get_session_detail", _raise_error)
    res = client_caregiver.get("/api/v1/mailbox/sessions/9999")
    assert res.status_code == 404
