"""Verified SQLite backup and restore operations."""

from __future__ import annotations

import os
import shutil
import sqlite3
from datetime import datetime
from pathlib import Path

from database.db import DatabaseManager


class BackupService:
    """Create consistent backups and restore only valid StudyOS databases."""

    REQUIRED_TABLES = {"schema_metadata", "user_profile", "goals", "tasks"}

    def __init__(self, database: DatabaseManager, backup_directory: str | Path) -> None:
        self.database = database
        self.backup_directory = Path(backup_directory)

    def create_backup(self, destination: str | Path | None = None) -> Path:
        target = Path(destination) if destination else self._timestamped_path("studyos-backup")
        target.parent.mkdir(parents=True, exist_ok=True)
        source = self.database.connect()
        target_connection = sqlite3.connect(target)
        try:
            source.backup(target_connection)
        finally:
            target_connection.close()
        self.validate_backup(target)
        return target

    def restore_backup(self, source: str | Path) -> Path | None:
        source_path = Path(source).resolve()
        self.validate_backup(source_path)
        database_path = self.database.database_path.resolve()
        if source_path == database_path:
            raise ValueError("Backup source must be different from the active database")

        safety_backup = None
        if database_path.exists():
            safety_backup = self.create_backup(
                self._timestamped_path("before-restore")
            )

        temporary = database_path.with_suffix(database_path.suffix + ".restore")
        database_path.parent.mkdir(parents=True, exist_ok=True)
        self.database.close()
        try:
            shutil.copy2(source_path, temporary)
            os.replace(temporary, database_path)
            self.database.initialize()
        except Exception:
            temporary.unlink(missing_ok=True)
            if safety_backup is not None:
                shutil.copy2(safety_backup, database_path)
                self.database.initialize()
            raise
        return safety_backup

    def validate_backup(self, path: str | Path) -> None:
        candidate = Path(path)
        if not candidate.is_file():
            raise ValueError("Backup file does not exist")
        try:
            connection = sqlite3.connect(f"file:{candidate.resolve().as_posix()}?mode=ro", uri=True)
            integrity = connection.execute("PRAGMA quick_check").fetchone()[0]
            tables = {
                row[0]
                for row in connection.execute(
                    "SELECT name FROM sqlite_master WHERE type = 'table'"
                )
            }
        except sqlite3.DatabaseError as error:
            raise ValueError("Selected file is not a valid SQLite backup") from error
        finally:
            if "connection" in locals():
                connection.close()
        if integrity != "ok" or not self.REQUIRED_TABLES.issubset(tables):
            raise ValueError("Selected file is not a valid StudyOS AI backup")

    def _timestamped_path(self, prefix: str) -> Path:
        timestamp = datetime.now().strftime("%Y%m%d-%H%M%S-%f")
        return self.backup_directory / f"{prefix}-{timestamp}.db"
