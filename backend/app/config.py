from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    # Supabase
    supabase_url: str = Field(
        "https://example.supabase.co",
        env="SUPABASE_URL",
    )
    supabase_anon_key: str = Field(
        "public-anon-key",
        env="SUPABASE_ANON_KEY",
    )
    supabase_service_role_key: str | None = Field(
        None,
        env="SUPABASE_SERVICE_ROLE_KEY",
    )

    # Embeddings / LLMs
    openai_api_key: str | None = Field(None, env="OPENAI_API_KEY")
    embedding_dimension: int = Field(32, env="EMBEDDING_DIM")

    # App
    environment: str = Field("local", env="ENVIRONMENT")

    class Config:
        env_file = ".env"
        case_sensitive = False


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
