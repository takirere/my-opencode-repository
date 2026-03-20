import os

from pydantic_settings import BaseSettings, SettingsConfigDict

_APP_ENV = os.getenv("APP_ENV", "dev").lower()


class Settings(BaseSettings):
    app_env: str = "dev"
    app_name: str = "Echoes of Time API"
    app_version: str = "0.1.0"
    debug: bool = True
    api_prefix: str = "/api/v1"

    mysql_host: str = "127.0.0.1"
    mysql_port: int = 3306
    mysql_user: str = "root"
    mysql_password: str = "root"
    mysql_db: str = "echoes_of_time"

    neo4j_uri: str = "bolt://127.0.0.1:7687"
    neo4j_user: str = "neo4j"
    neo4j_password: str = "password"

    jwt_secret_key: str = "change-this-in-production"
    jwt_algorithm: str = "HS256"
    jwt_expire_minutes: int = 1440

    cors_allow_origins: str = "*"

    llm_provider: str = "mock"
    llm_api_base: str = "https://dashscope.aliyuncs.com/compatible-mode/v1"
    llm_model: str = "qwen-turbo"
    llm_api_key: str = ""
    llm_eval_timeout_sec: int = 45

    asr_provider: str = "mock"
    asr_api_base: str = "https://dashscope.aliyuncs.com/compatible-mode/v1"
    asr_model: str = "paraformer-v2"
    asr_api_key: str = ""

    tts_provider: str = "mock"
    tts_api_base: str = "https://dashscope.aliyuncs.com/compatible-mode/v1"
    tts_model: str = "qwen-omni-turbo"
    tts_api_key: str = ""
    tts_voice_name: str = "Chelsie"

    media_storage_mode: str = "local"
    media_local_dir: str = "./storage/media"
    generated_local_dir: str = "./storage/generated"

    projector_provider: str = "mock"
    projector_api_base: str = "https://dashscope.aliyuncs.com"
    projector_api_key: str = ""
    projector_model: str = "wanx2.1-i2v-turbo"
    projector_submit_path: str = "/api/v1/services/aigc/video-generation/video-synthesis"
    projector_status_path: str = "/api/v1/tasks/{task_id}"
    projector_poll_interval_sec: int = 5
    projector_result_timeout_sec: int = 600
    projector_request_timeout_sec: int = 60
    projector_public_base_url: str = "http://127.0.0.1:8000"

    projector_async_delay_sec: int = 2
    projector_mode: str = "mock"
    projector_callback_token: str = ""

    model_config = SettingsConfigDict(
        env_file=(".env", f".env.{_APP_ENV}"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    @property
    def mysql_dsn(self) -> str:
        return (
            f"mysql+pymysql://{self.mysql_user}:{self.mysql_password}"
            f"@{self.mysql_host}:{self.mysql_port}/{self.mysql_db}?charset=utf8mb4"
        )

    @property
    def cors_origins(self) -> list[str]:
        origins = [origin.strip() for origin in self.cors_allow_origins.split(",") if origin.strip()]
        return origins or ["*"]


settings = Settings()
