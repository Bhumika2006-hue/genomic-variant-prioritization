from functools import lru_cache
from pydantic import AnyHttpUrl, Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=None, case_sensitive=True)

    firebase_project_id: str = Field(min_length=1, alias="FIREBASE_PROJECT_ID")
    firebase_admin_credentials_json: str | None = Field(default=None, alias="FIREBASE_ADMIN_CREDENTIALS_JSON")
    inference_base_url: AnyHttpUrl = Field(alias="INFERENCE_BASE_URL")
    orchestrator_to_inference_secret: str = Field(min_length=32, alias="ORCHESTRATOR_TO_INFERENCE_SECRET")
    allowed_origins: str = Field(default="", alias="ALLOWED_ORIGINS")
    worker_poll_seconds: float = Field(default=2.0, ge=0.2, le=60.0, alias="WORKER_POLL_SECONDS")

    @property
    def cors_origins(self) -> list[str]:
        return [origin.strip() for origin in self.allowed_origins.split(",") if origin.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()

