"""Online SQLite backup creation, SHA-256 checksums, and restoration testing."""

from __future__ import annotations

import hashlib
import shutil
import sqlite3
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Optional

from app.config import get_settings
from app.db.local_store import _default_db_path


def _sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def create_sqlite_backup(
    db_path: Optional[Path] = None,
    backup_dir: Optional[Path] = None,
) -> dict[str, Any]:
    """Create an online SQLite backup via ``Connection.backup`` with SHA-256 manifest."""
    settings = get_settings()
    src_path = Path(db_path) if db_path else _default_db_path()
    out_dir = Path(backup_dir) if backup_dir else Path(settings.backup_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    dst_path = out_dir / f"compliance_{stamp}.db"

    src_conn = sqlite3.connect(str(src_path))
    dst_conn = sqlite3.connect(str(dst_path))
    try:
        src_conn.backup(dst_conn)
    finally:
        dst_conn.close()
        src_conn.close()

    digest = _sha256_file(dst_path)
    checksum_path = dst_path.with_suffix(".sha256")
    checksum_path.write_text(f"{digest}  {dst_path.name}\n", encoding="utf-8")

    return {
        "backup_path": str(dst_path),
        "checksum_path": str(checksum_path),
        "sha256": digest,
        "size_bytes": dst_path.stat().st_size,
    }


def verify_and_restore_sqlite_backup(
    backup_path: Path,
    restore_target: Optional[Path] = None,
) -> dict[str, Any]:
    """Verify backup SHA-256 checksum, restore it cleanly, and run ``PRAGMA integrity_check``."""
    b_path = Path(backup_path)
    c_path = b_path.with_suffix(".sha256")
    if not b_path.exists() or not c_path.exists():
        raise FileNotFoundError("Backup or .sha256 checksum file is missing")

    expected = c_path.read_text(encoding="utf-8").strip().split()[0]
    actual = _sha256_file(b_path)
    if actual != expected:
        raise ValueError("Backup checksum mismatch; archive may be corrupted or tampered")

    with tempfile.TemporaryDirectory(prefix="cs-restore-") as tmpdir:
        target = Path(restore_target) if restore_target else Path(tmpdir) / "restored.db"
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(b_path, target)

        conn = sqlite3.connect(str(target))
        try:
            integrity = conn.execute("PRAGMA integrity_check").fetchone()[0]
            tables = [
                row[0]
                for row in conn.execute(
                    "SELECT name FROM sqlite_master WHERE type='table'"
                ).fetchall()
            ]
        finally:
            conn.close()

    return {
        "ok": integrity == "ok",
        "integrity": integrity,
        "sha256": actual,
        "tables": sorted(tables),
    }


__all__ = ["create_sqlite_backup", "verify_and_restore_sqlite_backup"]
