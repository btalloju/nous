from pydantic_settings import BaseSettings, SettingsConfigDict
from functools import lru_cache


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    nous_password: str = "changeme"
    jwt_secret: str = "change-this-secret"
    jwt_algorithm: str = "HS256"
    jwt_expire_days: int = 30

    default_model: str = "gemini/gemini-2.5-flash"
    plan_model: str = "gemini/gemini-2.5-flash"
    embedding_model: str = "gemini/text-embedding-004"
    memory_model: str = "gemini/gemini-2.5-flash"

    gemini_api_key: str = ""
    openai_api_key: str = ""
    anthropic_api_key: str = ""

    qdrant_url: str = "http://localhost:6333"
    qdrant_api_key: str = ""
    qdrant_kb_collection: str = "knowledge_base"
    qdrant_memory_collection: str = "personal_memory"
    embedding_dimension: int = 768  # gemini text-embedding-004

    database_url: str = "sqlite+aiosqlite:////data/nous.db"

    max_agent_iterations: int = 5
    rag_top_k: int = 5
    memory_top_k: int = 5
    chunk_size: int = 800
    chunk_overlap: int = 100

    cors_origins: list[str] = ["http://localhost:3000"]


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
