from functools import lru_cache
from pathlib import Path
from typing import List

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


BASE_DIR = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    """Application settings loaded from environment variables and .env."""

    model_config = SettingsConfigDict(
        env_file=str(BASE_DIR / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    APP_NAME: str = "KavalanSMS - Tamil Financial Scam Detector"
    APP_ENV: str = "development"
    API_PREFIX: str = "/api/v1"
    LOG_LEVEL: str = "INFO"

    DATABASE_URL: str = f"sqlite:///{(BASE_DIR / 'data' / 'scam_detector.db').as_posix()}"

    EMBEDDING_MODEL: str = "sentence-transformers/LaBSE"
    FAISS_INDEX_DIR: str = str(BASE_DIR / "data" / "faiss_index")
    DATASET_PATH: str = str(BASE_DIR / "data" / "sms_dataset.json")
    TOP_K_SIMILAR: int = 5
    ENABLE_TOKEN_ATTRIBUTION: bool = True
    MAX_ATTRIBUTION_TOKENS: int = 28

    OCR_LANGUAGES: str = "ta,en"
    OCR_GPU: bool = False

    CORS_ORIGINS: str = "http://localhost:5173,http://127.0.0.1:5173"
    MAX_IMAGE_SIZE_BYTES: int = 5 * 1024 * 1024
    MAX_IMAGE_DIMENSION: int = 4096
    RATE_LIMIT_REQUESTS: int = 60
    RATE_LIMIT_WINDOW_SECONDS: int = 60

    @property
    def cors_origin_list(self) -> List[str]:
        return [o.strip() for o in self.CORS_ORIGINS.split(",") if o.strip()]

    @property
    def ocr_language_list(self) -> List[str]:
        return [lang.strip() for lang in self.OCR_LANGUAGES.split(",") if lang.strip()]

    @field_validator("TOP_K_SIMILAR")
    @classmethod
    def validate_top_k(cls, value: int) -> int:
        if value < 1 or value > 20:
            raise ValueError("TOP_K_SIMILAR must be between 1 and 20")
        return value


@lru_cache
def get_settings() -> Settings:
    return Settings()
