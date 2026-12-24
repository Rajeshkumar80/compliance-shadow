"""Application settings.

Loads every variable from ``.env.example`` with safe defaults so the app runs
with no external services and no API keys. Heavy/optional packages are not
required here; their enabling keys default to ``None`` and are import-guarded in
the subsystems that use them.
"""

from functools import lru_cache
from typing import Optional

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Typed configuration loaded from environment / ``.env``.

    All cloud/external credentials default to ``None`` so the app starts with
    zero cloud keys. ``extra="ignore"`` means missing or extra keys never crash.
    """

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # --- App ----------------------------------------------------------------
    app_name: str = "Compliance Shadow"

    # --- Data backend -------------------------------------------------------
    data_backend: str = "local"
    mongo_uri: Optional[str] = None
    mongo_db: str = "compliance_shadow"
    sqlite_path: str = "backend/.data/compliance.db"

    # --- Auth & Security ----------------------------------------------------
    auth_require_token: bool = False
    secret_key: str = "dev-default-secret-change-me-in-production"
    auth_issuer: Optional[str] = None
    auth_audience: Optional[str] = None
    enforce_https: bool = False
    upload_retention_days: int = 30
    audit_retention_days: int = 365
    backup_dir: str = "backend/.data/backups"
    debug: bool = False
    allowed_origins: str = "http://localhost:5173"

    # --- DuckDuckGo ---------------------------------------------------------
    duckduckgo_max_results: int = 10
    duckduckgo_region: str = "in-en"

    # --- Pinecone / vector store --------------------------------------------
    pinecone_api_key: Optional[str] = None
    pinecone_index_name: str = "policy-clauses"
    pinecone_index: str = "policy-clauses"
    pinecone_environment: str = "us-east-1-aws"
    chroma_path: str = "backend/.data/chroma"
    embed_model: str = "BAAI/bge-small-en-v1.5"
    embed_device: str = "cpu"


    # --- LangSmith (LLM tracing) --------------------------------------------
    langchain_api_key: Optional[str] = None
    langsmith_api_key: Optional[str] = None
    langsmith_project: Optional[str] = None
    langsmith_tracing_v2: Optional[str] = None

    # --- LLM gateway --------------------------------------------------------
    llm_api_key: Optional[str] = None
    litellm_base_url: Optional[str] = None
    llm_base_url: str = "http://localhost:11434/v1"
    llm_model: str = "qwen2.5:7b-instruct"
    llm_timeout: float = 60.0

    # --- GitHub (read-only repo scanning) -----------------------------------
    github_token: Optional[str] = None

    # --- MLflow / DVC (non-LLM artifact versioning) -------------------------
    mlflow_tracking_uri: Optional[str] = None

    @property
    def allowed_origins_list(self) -> list[str]:
        """CORS origins parsed from the comma-separated ``ALLOWED_ORIGINS``."""
        return [origin.strip() for origin in self.allowed_origins.split(",") if origin.strip()]


@lru_cache
def get_settings() -> Settings:
    """Return a cached :class:`Settings` instance."""
    return Settings()
