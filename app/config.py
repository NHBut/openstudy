import logging

from pydantic import model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

logger = logging.getLogger("openstudy")
DEFAULT_DEV_SECRET = "dev-only-secret-key-change-in-production"


class Settings(BaseSettings):
    """Application configuration loaded from environment variables or .env."""

    app_name: str = "OpenStudy"
    environment: str = "development"
    database_url: str = "sqlite:///./openstudy.db"
    secret_key: str = DEFAULT_DEV_SECRET
    algorithm: str = "HS256"
    access_token_expire_minutes: int = 1440
    rate_limit_enabled: bool = True

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    @model_validator(mode="after")
    def validate_production_secret(self) -> "Settings":
        if self.environment.lower() == "production" and self.secret_key == DEFAULT_DEV_SECRET:
            raise ValueError("SECRET_KEY phải được cấu hình riêng khi chạy ở môi trường production.")
        if self.secret_key == DEFAULT_DEV_SECRET:
            logger.warning("Đang dùng SECRET_KEY mặc định cho môi trường dev. Hãy đổi khi deploy production.")
        return self


settings = Settings()
