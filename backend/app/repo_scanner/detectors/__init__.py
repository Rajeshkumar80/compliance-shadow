"""Repo-scanner detectors: dependencies, secrets, personal data, assets, behavior."""

from app.repo_scanner.detectors import (
    assets,
    behavior,
    dependencies,
    personal_data,
    secrets,
)

ALL_DETECTORS = [
    dependencies,
    secrets,
    personal_data,
    assets,
    behavior,
]

__all__ = [
    "assets",
    "behavior",
    "dependencies",
    "personal_data",
    "secrets",
    "ALL_DETECTORS",
]
