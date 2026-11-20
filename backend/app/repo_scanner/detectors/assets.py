"""Asset detector: inventory images/svgs/icons with path, content hash, and a
probable asset type via name heuristics.

The detector explicitly does NOT label any asset unlawful or infringing —
it produces an informational inventory for human review of licensing and
attribution.
"""

from __future__ import annotations

import re
from typing import Any

from app.repo_scanner.github_client import RepoFile

CHECK_ID = "AST-001"

ASSET_EXTENSIONS = {".png", ".jpg", ".jpeg", ".gif", ".svg", ".ico", ".webp", ".bmp"}

TYPE_HINTS = [
    ("logo", "logo"),
    ("icon", "icon"),
    ("favicon", "icon"),
    ("hero", "hero/banner image"),
    ("banner", "hero/banner image"),
    ("photo", "photograph"),
    ("avatar", "avatar/photograph"),
    ("illustration", "illustration"),
    ("background", "background image"),
    ("sprite", "sprite sheet"),
]


def probable_asset_type(path: str) -> str:
    """Best-effort asset type from the file path; default 'image'."""
    lowered = path.lower()
    for hint, label in TYPE_HINTS:
        if hint in lowered:
            return label
    return "image"


def run(inventory: list[RepoFile]) -> list[dict[str, Any]]:
    """Build the informational asset inventory (no unlawfulness claims)."""
    findings: list[dict[str, Any]] = []
    for repo_file in inventory:
        name = repo_file.path.rsplit("/", 1)[-1].lower()
        extension = "." + name.rsplit(".", 1)[-1] if "." in name else ""
        if extension not in ASSET_EXTENSIONS:
            continue
        asset_type = probable_asset_type(repo_file.path)
        findings.append(
            {
                "check_id": CHECK_ID,
                "rule_id": f"REPO-{CHECK_ID}",
                "severity": "low",
                "confidence": 0.8,
                "file_path": repo_file.path,
                "line_range": [0, 0],
                "summary": (
                    f"asset inventory: {repo_file.path} (probable type: "
                    f"{asset_type}, sha256={repo_file.sha256}). No "
                    f"determination of lawfulness is made."
                ),
                "evidence": [
                    {
                        "excerpt": f"asset file {repo_file.path} ({repo_file.size} bytes)",
                        "source_reference": repo_file.path,
                        "rule_version": "v1",
                        "explanation": (
                            "file-path and hash-based inventory only; "
                            "licensing/attribution must be reviewed by a human"
                        ),
                    }
                ],
                "recommended_action": (
                    "Verify the licence/attribution for this asset and record "
                    "it in the compliance register."
                ),
                "requires_human_review": True,
            }
        )
    return findings
