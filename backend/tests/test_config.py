"""Tests for app.config — Settings must load with no env, cloud keys default
to None, and nothing crashes."""

import os
import sys


def test_settings_load_no_env(monkeypatch):
    """Settings instantiates cleanly with no .env file and no env vars."""
    # Remove any residual module cache so we get a fresh Settings.
    if "app.config" in sys.modules:
        # Clear the lru_cache so get_settings() re-evaluates.
        from app.config import get_settings
        get_settings.cache_clear()

    # Ensure none of the cloud keys are present in the environment.
    cloud_keys = [
        "HANA_HOST", "HANA_PORT", "HANA_USER", "HANA_PASSWORD",
        "PINECONE_API_KEY", "LANGSMITH_API_KEY", "LANGSMITH_PROJECT",
        "LANGSMITH_TRACING_V2", "LLM_API_KEY", "LITELLM_BASE_URL",
        "GITHUB_TOKEN",
    ]
    for key in cloud_keys:
        monkeypatch.delenv(key, raising=False)

    from app.config import Settings
    s = Settings()

    # Cloud keys default to None.
    assert s.hana_host is None
    assert s.pinecone_api_key is None
    assert s.langsmith_api_key is None
    assert s.llm_api_key is None
    assert s.github_token is None


def test_settings_safe_defaults(monkeypatch):
    """Key non-secret settings have the expected safe defaults."""
    for key in ("DATA_BACKEND", "AUTH_REQUIRE_TOKEN", "DEBUG", "SECRET_KEY"):
        monkeypatch.delenv(key, raising=False)

    from app.config import get_settings
    get_settings.cache_clear()
    from app.config import Settings
    s = Settings()

    assert s.data_backend == "local"
    assert s.auth_require_token is False
    assert s.debug is False
    assert s.duckduckgo_max_results == 10
    assert s.pinecone_index_name == "policy-clauses"


def test_settings_allowed_origins_list():
    """allowed_origins_list parses a comma-separated string into a list."""
    from app.config import Settings
    s = Settings(allowed_origins="http://localhost:5173,http://localhost:3000")
    assert s.allowed_origins_list == ["http://localhost:5173", "http://localhost:3000"]


def test_no_crash_with_no_env_file(tmp_path, monkeypatch):
    """Settings does not crash when no .env file exists (extra=ignore)."""
    monkeypatch.chdir(tmp_path)  # No .env here.
    from app.config import get_settings
    get_settings.cache_clear()
    from app.config import Settings
    s = Settings()
    assert s.data_backend == "local"
