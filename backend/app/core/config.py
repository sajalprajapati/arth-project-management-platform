from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

BASE_DIR = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env", env_file_encoding="utf-8", case_sensitive=False, extra="ignore"
    )

    environment: str = "development"
    app_name: str = "ARTH Project Management Platform"
    app_version: str = "1.0.0"
    log_level: str = "INFO"

    database_url: str = "postgresql+psycopg2://arth_user:arth_password@localhost:5432/arth_pm"

    secret_key: str = "insecure-development-secret-change-me"
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 30
    refresh_token_expire_days: int = 7

    cors_allowed_origins: str = "http://localhost:3000,http://localhost:5173"

    policy_file: str = "app/authorization/policies.yaml"

    @property
    def cors_origins(self) -> list[str]:
        return [origin.strip() for origin in self.cors_allowed_origins.split(",") if origin.strip()]

    @property
    def policy_file_path(self) -> Path:
        candidate = Path(self.policy_file)
        if candidate.is_absolute():
            return candidate
        return BASE_DIR / candidate

    @property
    def is_production(self) -> bool:
        return self.environment.lower() in {"production", "prod"}


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
