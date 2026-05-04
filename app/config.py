from pydantic_settings import BaseSettings, SettingsConfigDict
from functools import lru_cache


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")

    DATABASE_URL: str = "sqlite:///./weather_app.db"
    YOUTUBE_API_KEY: str = ""
    APP_ENV: str = "development"
    LOG_LEVEL: str = "INFO"

    # Open-Meteo base URLs
    GEOCODING_URL: str = "https://geocoding-api.open-meteo.com/v1/search"
    FORECAST_URL: str = "https://api.open-meteo.com/v1/forecast"
    ARCHIVE_URL: str = "https://archive-api.open-meteo.com/v1/archive"
    AIR_QUALITY_URL: str = "https://air-quality-api.open-meteo.com/v1/air-quality"
    YOUTUBE_API_URL: str = "https://www.googleapis.com/youtube/v3/search"

    # Limits
    MAX_DATE_RANGE_DAYS: int = 365
    MAX_FORECAST_DAYS: int = 14
    MIN_HISTORICAL_YEAR: int = 1940
    HTTP_TIMEOUT: int = 10
    MAX_RETRIES: int = 3


@lru_cache
def get_settings() -> Settings:
    return Settings()
