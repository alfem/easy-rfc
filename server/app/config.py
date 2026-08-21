"""Configuración de la aplicación leída desde variables de entorno / .env."""

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_prefix="EASYRFC_",
        extra="ignore",
    )

    data_dir: str = "./data"
    database_url: str = "sqlite:///./data/easy-rfc.db"
    secret_key: str = "change-me-in-production"
    access_token_expire_minutes: int = 60 * 24  # 24h

    # Orígenes permitidos para CORS (JSON en variable de entorno, p.ej. ["http://localhost:4200"])
    cors_origins: list[str] = ["http://localhost:4200"]

    # Usuario administrador creado en el arranque si no existe
    admin_username: str = "admin"
    admin_email: str = "admin@example.com"
    admin_password: str = "admin"


settings = Settings()
