from pydantic import BaseModel, Field


class LLMConfigRequest(BaseModel):
    provider: str = Field(default="qwen", pattern="^(mock|qwen)$")
    api_base: str = Field(min_length=1, max_length=255)
    model: str = Field(min_length=1, max_length=128)
    api_key: str | None = Field(default=None, max_length=255)


class LLMConfigResponse(BaseModel):
    provider: str
    api_base: str
    model: str
    api_key_masked: str
    enabled: bool


class TTSConfigRequest(BaseModel):
    provider: str = Field(default="mock", pattern="^(mock|qwen)$")
    api_base: str = Field(min_length=1, max_length=255)
    model: str = Field(min_length=1, max_length=128)
    voice_name: str = Field(default="Chelsie", min_length=1, max_length=64)
    api_key: str | None = Field(default=None, max_length=255)


class TTSConfigResponse(BaseModel):
    provider: str
    api_base: str
    model: str
    voice_name: str
    api_key_masked: str
    enabled: bool


class LLMTestRequest(BaseModel):
    text: str = Field(min_length=1, max_length=2000)


class LLMTestResponse(BaseModel):
    reply: str


class TTSTestRequest(BaseModel):
    text: str = Field(min_length=1, max_length=500)
    voice_name: str | None = Field(default=None, max_length=64)


class TTSTestResponse(BaseModel):
    source: str
    audio_url: str
    note: str


class SystemHealthCheckResponse(BaseModel):
    mysql: bool
    neo4j: bool
    llm: bool
    llm_detail: str
    tts: bool
    tts_detail: str
