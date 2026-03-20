import json
from urllib import request


def get(url: str, headers: dict | None = None) -> tuple[int, str]:
    req = request.Request(url, headers=headers or {})
    with request.urlopen(req, timeout=10) as resp:
        return resp.status, resp.read().decode("utf-8")


def post(url: str, payload: dict, headers: dict | None = None) -> tuple[int, str]:
    req_headers = {"Content-Type": "application/json"}
    if headers:
        req_headers.update(headers)
    data = json.dumps(payload).encode("utf-8")
    req = request.Request(url, data=data, headers=req_headers, method="POST")
    with request.urlopen(req, timeout=10) as resp:
        return resp.status, resp.read().decode("utf-8")


def main() -> None:
    base = "http://localhost:8000/api/v1"

    status, body = get(f"{base}/health")
    print("health:", status, body)

    status, body = post(
        f"{base}/auth/login",
        {"username": "caregiver_demo", "password": "12345678"},
    )
    print("login:", status, body)


if __name__ == "__main__":
    main()
