"""Configuration loader with environment variable defaults."""

from __future__ import annotations

from functools import lru_cache
from typing import Optional

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # App
    app_name: str = "Compliance Shadow"
    app_env: str = "development"
    log_level: str = "INFO"

    # Database
    mongo_uri: Optional[str] = Field(default=None, alias="MONGO_URI")
    sqlite_path: str = Field(default="data/compliance.db", alias="SQLITE_PATH")

    # Vector store
    pinecone_api_key: Optional[str] = Field(default=None, alias="PINECONE_API_KEY")
    pinecone_index: str = Field(default="compliance-shadow", alias="PINECONE_INDEX")
    chroma_path: str = Field(default="data/chroma", alias="CHROMA_PATH")

    # Embeddings
    embed_model: str = Field(default="BAAI/bge-small-en-v1.5", alias="EMBED_MODEL")
    embed_device: str = Field(default="cpu", alias="EMBED_DEVICE")

    # LLM
    llm_base_url: str = Field(default="http://localhost:11434/v1", alias="LLM_BASE_URL")
    llm_model: str = Field(default="qwen2.5:7b-instruct", alias="LLM_MODEL")
    llm_timeout: float = Field(default=60.0, alias="LLM_TIMEOUT")

    # LangSmith
    langchain_api_key: Optional[str] = Field(default=None, alias="LANGCHAIN_API_KEY")
    langchain_project: str = Field(default="compliance-shadow", alias="LANGCHAIN_PROJECT")

    # HTTP
    http_timeout: float = Field(default=20.0, alias="HTTP_TIMEOUT")
    http_user_agent: str = Field(default="ComplianceShadow/0.1", alias="HTTP_USER_AGENT")

    # Limits
    max_document_mb: int = Field(default=10, alias="MAX_DOCUMENT_MB")
    max_repo_mb: int = Field(default=200, alias="MAX_REPO_MB")
    scan_timeout: int = Field(default=120, alias="SCAN_TIMEOUT")

    # Data backend
    data_backend: str = Field(default="local", alias="DATA_BACKEND")

    # Auth
    auth_require_token: bool = Field(default=False, alias="AUTH_REQUIRE_TOKEN")
    secret_key: str = Field(default="dev-secret-change-in-production", alias="SECRET_KEY")


@lru_cache
def get_settings() -> Settings:
    """Cached settings instance."""
    return Settings()


__all__ = ["Settings", "get_settings"]