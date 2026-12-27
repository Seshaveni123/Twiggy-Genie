import os
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

from dotenv import load_dotenv

BACKEND_DIR = Path(__file__).resolve().parent.parent
PROJECT_ROOT = BACKEND_DIR.parent

load_dotenv(BACKEND_DIR / ".env")


@dataclass(frozen=True)
class Settings:
    """Application settings loaded from environment variables / .env file."""

    app_name: str = os.getenv("APP_NAME", "Twiggy Genie API")
    app_env: str = os.getenv("APP_ENV", "development")
    app_host: str = os.getenv("APP_HOST", "127.0.0.1")
    app_port: int = int(os.getenv("APP_PORT", "8000"))

    database_url: str = os.getenv(
        "DATABASE_URL",
        "postgresql+psycopg://postgres:postgres@localhost:5432/twiggy_genie",
    )
    test_database_url: str = os.getenv("TEST_DATABASE_URL", "sqlite:///:memory:")
    dataset_dir: str = os.getenv("DATASET_DIR", str(PROJECT_ROOT / "twiggy_genie_v1"))
    jwt_secret_key: str = os.getenv("JWT_SECRET_KEY", "dev-change-me-in-production-twiggy-genie-secret")
    jwt_algorithm: str = os.getenv("JWT_ALGORITHM", "HS256")
    jwt_expire_minutes: int = int(os.getenv("JWT_EXPIRE_MINUTES", "1440"))
    confirmation_expire_minutes: int = int(os.getenv("CONFIRMATION_EXPIRE_MINUTES", "10"))

    @property
    def resolved_dataset_dir(self) -> Path:
        path = Path(self.dataset_dir)
        if not path.is_absolute():
            path = (BACKEND_DIR / path).resolve()
        return path


@lru_cache
def get_settings() -> Settings:
    return Settings()
