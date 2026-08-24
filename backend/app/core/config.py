"""
ReviveAI — Application Configuration
Loads all settings from environment variables / .env file.
"""
from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import Field


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # ── Application ──────────────────────────────────────────────────────────
    app_name: str = "ReviveAI"
    environment: str = "development"
    debug: bool = True
    api_host: str = "0.0.0.0"
    api_port: int = 8000

    # ── Database ─────────────────────────────────────────────────────────────
    database_url: str = Field(
        default="postgresql+asyncpg://postgres:postgres@localhost:5432/reviveai"
    )

    # ── Redis ─────────────────────────────────────────────────────────────────
    redis_url: str = Field(default="redis://localhost:6379/0")

    # ── JWT ───────────────────────────────────────────────────────────────────
    jwt_secret_key: str = "CHANGE_THIS_TO_A_LONG_RANDOM_SECRET"
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 30
    refresh_token_expire_days: int = 7

    # ── Razorpay ──────────────────────────────────────────────────────────────
    razorpay_key_id: str = ""
    razorpay_key_secret: str = ""
    razorpay_webhook_secret: str = ""

    # ── AI / LLM ─────────────────────────────────────────────────────────────
    llm_api_key: str = ""
    llm_model: str = "gpt-4o-mini"

    # ── ML ───────────────────────────────────────────────────────────────────
    ml_model_path: str = "./models/recovery_model.pkl"
    ml_threshold: float = 0.70

    # ── WebSocket ─────────────────────────────────────────────────────────────
    websocket_url: str = "ws://localhost:8000/ws"

    # ── Email (SMTP) ──────────────────────────────────────────────────────────
    smtp_host: str = "smtp.example.com"
    smtp_port: int = 587
    smtp_username: str = ""
    smtp_password: str = ""
    smtp_from: str = ""

    # ── WhatsApp ──────────────────────────────────────────────────────────────
    whatsapp_api_url: str = ""
    whatsapp_access_token: str = ""
    whatsapp_phone_number_id: str = ""

    # ── CORS ─────────────────────────────────────────────────────────────────
    frontend_url: str = "http://localhost:5173"

    # ── Logging ───────────────────────────────────────────────────────────────
    log_level: str = "INFO"

    # ── Policy Engine Thresholds ──────────────────────────────────────────────
    max_retry_count: int = 3
    max_communication_attempts: int = 5
    high_value_threshold: int = 100_000   # paise → ₹1,000
    recovery_window_hours: int = 72

    @property
    def is_development(self) -> bool:
        return self.environment == "development"

    @property
    def is_production(self) -> bool:
        return self.environment == "production"


@lru_cache()
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
