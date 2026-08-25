"""Application settings read from environment variables / .env."""

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_prefix="EASYRFC_",
        extra="ignore",
    )

    data_dir: str = "./data"
    database_url: str = "sqlite:///./data/easy-rfc.db"
    # Path to the built frontend (served when set; used for single-container deploys)
    static_dir: str = ""
    secret_key: str = "change-me-in-production"
    access_token_expire_minutes: int = 60 * 24  # 24h

    # Allowed CORS origins (JSON in env var, e.g. ["http://localhost:4200"])
    cors_origins: list[str] = ["http://localhost:4200"]

    # Administrator user created on startup if it does not exist
    admin_username: str = "admin"
    admin_email: str = "admin@example.com"
    admin_password: str = "admin"


settings = Settings()
