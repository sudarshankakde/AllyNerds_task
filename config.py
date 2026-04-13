"""app config from env file."""

from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """basic settings holder."""

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    # db stuff
    database_url: str = Field(default="sqlite:///interview_platform.db")

    # llm keys n model names
    openai_api_key: str = Field(default="")
    openai_model: str = Field(default="gpt-4o-mini")
    
    claude_api_key: str = Field(default="")
    claude_model: str = Field(default="claude-3-5-sonnet-20241022")
    
    gemini_api_key: str = Field(default="")
    gemini_model: str = Field(default="gemini-1.5-pro")
    
    # fallback order
    llm_provider_order: str = Field(default="openai,claude,gemini")

    default_question_count: int = Field(default=5, ge=1, le=20)
    max_question_count: int = Field(default=10, ge=1, le=50)

    @property
    def resolved_database_url(self) -> str:
        """pick db url to use."""
        return normalize_database_url(self.database_url)


def normalize_database_url(url: str) -> str:
    """small normalize helper."""

    value = url.strip().strip('"').strip("'")
    if not value:
        return ""

    # sqlite stays as is
    if value.startswith("sqlite://"):
        return value

    if value.startswith("postgres://"):
        value = value.replace("postgres://", "postgresql+psycopg2://", 1)
    elif value.startswith("postgresql://"):
        value = value.replace("postgresql://", "postgresql+psycopg2://", 1)

    return value


@lru_cache
def get_settings() -> Settings:
    """cached settings obj."""

    return Settings()
