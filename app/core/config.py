"""Centralized application settings loaded from environment / .env."""

from functools import lru_cache
from pathlib import Path
from zoneinfo import ZoneInfo
import os
import warnings

from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parents[2]
load_dotenv(PROJECT_ROOT / ".env")

DEFAULT_CATEGORIES: tuple[str, ...] = (
    "Food",
    "Transport",
    "Shopping",
    "Bills",
    "Health",
    "Education",
    "Entertainment",
    "Other",
)


class Settings:
    """Single source of truth for runtime configuration."""

    def __init__(self) -> None:
        self.app_title: str = os.getenv("APP_TITLE", "Personal Expense Tracker API")
        self.database_url: str = os.getenv("DATABASE_URL", "")
        if not self.database_url:
            raise ValueError("DATABASE_URL is not configured")

        env_secret = os.getenv("SECRET_KEY")
        if not env_secret:
            warnings.warn(
                "SECRET_KEY is not set in environment; using insecure dev fallback. "
                "Add SECRET_KEY to .env before deploying.",
                stacklevel=2,
            )
        self.secret_key: str = env_secret or "lkasdhfudepajdfenkdoeakpdfy"
        self.jwt_algorithm: str = os.getenv("ALGORITHM", "HS256")
        self.access_token_expire_minutes: int = int(
            os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "30")
        )

        raw_origins = os.getenv(
            "CORS_ORIGINS",
            "http://127.0.0.1:5500,http://localhost:5500,http://0.0.0.0:5500",
        )
        self.cors_origins: list[str] = [
            origin.strip() for origin in raw_origins.split(",") if origin.strip()
        ]

        self.timezone: ZoneInfo = ZoneInfo(os.getenv("APP_TIMEZONE", "Asia/Karachi"))
        self.groq_api_key: str = os.getenv("GROQ_API_KEY", "")
        self.groq_model: str = os.getenv("GROQ_MODEL", "openai/gpt-oss-20b")
        self.prediction_model_path: Path = (
            PROJECT_ROOT / "ml" / "models" / "current_month_model.pkl"
        )
        self.pending_delete_ttl_minutes: int = int(
            os.getenv("PENDING_DELETE_TTL_MINUTES", "5")
        )


@lru_cache
def get_settings() -> Settings:
    return Settings()
