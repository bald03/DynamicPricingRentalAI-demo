from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = Field(default="dynamic-pricing-rental-ai", alias="APP_NAME")
    app_env: str = Field(default="dev", alias="APP_ENV")
    app_host: str = Field(default="0.0.0.0", alias="APP_HOST")
    app_port: int = Field(default=8000, alias="APP_PORT")

    postgres_host: str = Field(default="localhost", alias="POSTGRES_HOST")
    postgres_port: int = Field(default=5432, alias="POSTGRES_PORT")
    postgres_db: str = Field(default="dynamic_pricing", alias="POSTGRES_DB")
    postgres_user: str = Field(default="postgres", alias="POSTGRES_USER")
    postgres_password: str = Field(default="postgres", alias="POSTGRES_PASSWORD")

    qdrant_host: str = Field(default="localhost", alias="QDRANT_HOST")
    qdrant_port: int = Field(default=6333, alias="QDRANT_PORT")
    qdrant_collection_event_chunks: str = Field(default="event_chunks", alias="QDRANT_COLLECTION_EVENT_CHUNKS")
    kudago_base_url: str = Field(default="https://kudago.com/public-api/v1.4", alias="KUDAGO_BASE_URL")
    openmeteo_base_url: str = Field(default="https://api.open-meteo.com/v1", alias="OPENMETEO_BASE_URL")

    redis_host: str = Field(default="localhost", alias="REDIS_HOST")
    redis_port: int = Field(default=6379, alias="REDIS_PORT")

    embedding_provider: str = Field(default="local_hash", alias="EMBEDDING_PROVIDER")
    hf_api_token: str | None = Field(default=None, alias="HF_API_TOKEN")
    hf_embedding_model_id: str = Field(
        default="ai-forever/ru-en-RoSBERTa",
        alias="HF_EMBEDDING_MODEL_ID",
    )

    llm_provider: str | None = Field(default=None, alias="LLM_PROVIDER")
    llmcod_api_key: str | None = Field(default=None, alias="LLMCOD_API_KEY")
    llmcod_base_url: str = Field(default="https://llmcod.ru/v1", alias="LLMCOD_BASE_URL")
    llmcod_model: str = Field(default="Qwen/Qwen3-30B-A3B-Instruct", alias="LLMCOD_MODEL")

    scheduler_enabled: bool = Field(default=False, alias="SCHEDULER_ENABLED")
    scheduler_timezone: str = Field(default="Europe/Moscow", alias="SCHEDULER_TIMEZONE")

    scheduler_events_enabled: bool = Field(default=False, alias="SCHEDULER_EVENTS_ENABLED")
    scheduler_events_interval_minutes: int = Field(default=360, alias="SCHEDULER_EVENTS_INTERVAL_MINUTES")
    scheduler_events_location: str = Field(default="msk", alias="SCHEDULER_EVENTS_LOCATION")
    scheduler_events_page_size: int = Field(default=100, alias="SCHEDULER_EVENTS_PAGE_SIZE")
    scheduler_events_max_pages: int = Field(default=2, alias="SCHEDULER_EVENTS_MAX_PAGES")
    scheduler_events_actual_since_days: int = Field(default=0, alias="SCHEDULER_EVENTS_ACTUAL_SINCE_DAYS")

    scheduler_weather_enabled: bool = Field(default=False, alias="SCHEDULER_WEATHER_ENABLED")
    scheduler_weather_interval_minutes: int = Field(default=180, alias="SCHEDULER_WEATHER_INTERVAL_MINUTES")
    scheduler_weather_city: str = Field(default="Москва", alias="SCHEDULER_WEATHER_CITY")
    scheduler_weather_latitude: float = Field(default=55.7558, alias="SCHEDULER_WEATHER_LATITUDE")
    scheduler_weather_longitude: float = Field(default=37.6176, alias="SCHEDULER_WEATHER_LONGITUDE")
    scheduler_weather_forecast_days: int = Field(default=4, alias="SCHEDULER_WEATHER_FORECAST_DAYS")

    scheduler_reindex_enabled: bool = Field(default=False, alias="SCHEDULER_REINDEX_ENABLED")
    scheduler_reindex_interval_minutes: int = Field(default=720, alias="SCHEDULER_REINDEX_INTERVAL_MINUTES")
    scheduler_reindex_city: str = Field(default="Москва", alias="SCHEDULER_REINDEX_CITY")
    scheduler_reindex_limit: int = Field(default=1000, alias="SCHEDULER_REINDEX_LIMIT")

    database_url: str = Field(
        default="postgresql+psycopg://postgres:postgres@localhost:5432/dynamic_pricing",
        alias="DATABASE_URL",
    )

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")


settings = Settings()
