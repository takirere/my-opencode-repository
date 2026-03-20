from pydantic import BaseModel


class ApiResponse(BaseModel):
    code: int = 0
    message: str = "ok"


class ErrorResponse(BaseModel):
    code: int
    message: str
    request_id: str
    details: str | None = None
