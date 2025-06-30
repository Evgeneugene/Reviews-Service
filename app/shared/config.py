from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import AnyUrl, computed_field, Field


class Settings(BaseSettings):
    # --- конфигурация pydantic --------------------------------------------
    model_config = SettingsConfigDict(
        env_file=".env",
        extra="ignore",  # игнорируем лишние переменные
    )

    # --- общие настройки приложения ----------------------------------------
    app_name: str = Field("my_app", alias="APP_NAME")
    app_version: str = Field("0.1.0", alias="APP_VERSION")
    debug: bool = Field(False, alias="DEBUG")  # DEBUG=true в .env включит режим отладки

    # --- Postgres -----------------------------------------------------------
    pg_host: str = Field("localhost", alias="POSTGRES_HOST")
    pg_port: int = Field(5432, alias="POSTGRES_PORT")
    pg_db: str = Field("stub", alias="POSTGRES_DB")
    pg_user: str = Field("stub", alias="POSTGRES_USER")
    pg_password: str = Field("stub", alias="POSTGRES_PASSWORD")

    # --- Redis --------------------------------------------------------------
    redis_host: str = Field("localhost", alias="REDIS_HOST")
    redis_port: int = Field(6379, alias="REDIS_PORT")

    # --- ML-модель ----------------------------------------------------------
    ml_path: str = Field("dummy-model", alias="MODEL_PATH")
    ml_id: str = Field("dummy-model-id", alias="MODEL_ID")
    
    # --- Логи ---------------------------------------------------------------
    log_dir: str = Field("/tmp", alias="LOG_DIR")

    # --- вычисляемые поля ---------------------------------------------------
    @computed_field  # type: ignore[override]
    def database_url(self) -> AnyUrl:   # noqa: D401
        return (
            f"postgresql://{self.pg_user}:{self.pg_password}"
            f"@{self.pg_host}:{self.pg_port}/{self.pg_db}"
        )

    @computed_field  # type: ignore[override]
    def celery_broker_url(self) -> AnyUrl:
        return f"redis://{self.redis_host}:{self.redis_port}/0"

    @computed_field  # type: ignore[override]
    def celery_result_backend(self) -> AnyUrl:
        return f"redis://{self.redis_host}:{self.redis_port}/1"


@lru_cache()
def get_settings() -> Settings:
    """Получаем (и кэшируем) настроечный singleton."""
    return Settings()

settings = get_settings()