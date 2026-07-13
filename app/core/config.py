"""
Application settings loaded from environment variables.

Why pydantic-settings?
- Reads values from .env automatically
- Validates types (e.g. port must be an integer)
- Gives you one place to configure the whole app
"""

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", case_sensitive=False)

    # App
    project_name: str = "Regional Insurance Intelligence Platform"
    environment: str = "development"
    debug: bool = True
    api_v1_prefix: str = "/api/v1"
    cors_origins: str = (
        "http://localhost:5173,http://localhost:3000,"
        "http://127.0.0.1:5173,http://127.0.0.1:3000"
    )

    @property
    def cors_origin_list(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]

    @property
    def is_production(self) -> bool:
        return self.environment.strip().lower() == "production"

    # Database — SQLAlchemy reads this single connection string
    database_url: str = (
        "postgresql://insurance_user:insurance_password@localhost:5432/insurancedb"
    )

    # Sentiment backend:
    #   gemini  = PRIMARY (chosen for future ranking; human GT not established)
    #   roberta = BASELINE only (A-B / offline / comparison; do not delete)
    sentiment_backend: str = "gemini"

    # LLM (Gemini preferred when sentiment_backend=gemini)
    llm_provider: str | None = None  # gemini | openai; auto-detect if unset
    google_api_key: str | None = None
    gemini_model: str = "gemini-2.0-flash"
    gemini_no_failover: bool = False  # if true, stop on quota; never switch models
    openai_api_key: str | None = None
    openai_model: str = "gpt-4o-mini"


settings = Settings()
