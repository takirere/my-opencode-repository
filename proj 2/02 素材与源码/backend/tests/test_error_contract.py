def test_http_error_contract_contains_request_id(client) -> None:
    res = client.get("/api/v1/dashboard/overview")
    assert res.status_code == 401
    body = res.json()
    assert "code" in body
    assert body["code"] == 1401
    assert "request_id" in body
    assert body["request_id"]


def test_validation_error_contract(client_caregiver) -> None:
    res = client_caregiver.get("/api/v1/media", params={"patient_user_id": 0})
    assert res.status_code == 422
    body = res.json()
    assert body["code"] == 1422
    assert body["message"] == "Validation failed"
