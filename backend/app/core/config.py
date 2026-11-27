from functools import lru_cache
from pathlib import Path

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

ROOT = Path(__file__).resolve().parents[3]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=str(ROOT / ".env"),
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    app_name: str = "AI Career Assistant"
    environment: str = "development"
    debug: bool = True
    api_v1_prefix: str = "/api"
    secret_key: str = "dev-only-secret-key-change-me-please-1234567890"
    frontend_origin: str = "http://localhost:5173"

    database_url: str = (
        "mysql+pymysql://career_app:career_app_dev@localhost:3306/"
        "ai_career_assistant?charset=utf8mb4"
    )
    auto_create_tables: bool = True
    # Explicit opt-in for a public demo deployment; local DEBUG mode still seeds.
    seed_demo_data: bool = False

    access_token_expire_minutes: int = 30
    refresh_token_expire_days: int = 7

    upload_dir: str = "./uploads"
    max_upload_mb: int = 10

    llm_provider: str = "local"
    llm_api_key: str = ""
    llm_base_url: str = "https://api.openai.com/v1"
    llm_model: str = "gpt-4o-mini"
    llm_timeout_seconds: int = 25

    # Outbound email for password resets. Gmail works with an App Password.
    smtp_host: str = "smtp.gmail.com"
    smtp_port: int = 587
    smtp_user: str = ""
    smtp_password: str = ""
    smtp_from_email: str = ""
    smtp_from_name: str = "AI Career Assistant"
    smtp_use_tls: bool = True
    smtp_use_ssl: bool = False

    # HTTPS email API for hosts (e.g. Render free) that block SMTP ports.
    # "brevo" sends over https://api.brevo.com/v3/smtp/email (port 443).
    email_provider: str = "smtp"
    brevo_api_key: str = ""
    email_from_email: str = ""
    email_from_name: str = "AI Career Assistant"

    @property
    def email_configured(self) -> bool:
        if self.email_provider.lower() == "brevo":
            sender = self.email_from_email or self.smtp_from_email or self.smtp_user
            return bool(self.brevo_api_key and sender)
        return bool(self.smtp_user and self.smtp_password)

    @field_validator("database_url")
    @classmethod
    def normalize_database_url(cls, value: str) -> str:
        """Use psycopg 3 for standard Postgres URLs (e.g. Neon)."""
        if value.startswith("postgres://"):
            return "postgresql+psycopg://" + value[len("postgres://"):]
        if value.startswith("postgresql://"):
            return "postgresql+psycopg://" + value[len("postgresql://"):]
        return value

    @property
    def upload_path(self) -> Path:
        p = Path(self.upload_dir)
        return p if p.is_absolute() else ROOT / p

    @property
    def is_mysql(self) -> bool:
        return self.database_url.startswith("mysql")

    @property
    def is_postgres(self) -> bool:
        return self.database_url.startswith("postgresql")


@lru_cache()
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
