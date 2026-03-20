from pydantic import BaseModel, Field


class LoginRequest(BaseModel):
    username: str = Field(min_length=3, max_length=64)
    password: str = Field(min_length=6, max_length=128)


class LoginResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user_id: int
    role: str


class CurrentUserResponse(BaseModel):
    user_id: int
    username: str
    role: str


class LinkedPatientItem(BaseModel):
    user_id: int
    username: str
    real_name: str


class LinkedPatientListResponse(BaseModel):
    items: list[LinkedPatientItem]
