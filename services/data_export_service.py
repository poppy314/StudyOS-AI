"""Portable JSON and CSV exports for all personal StudyOS data."""

from __future__ import annotations

import csv
import json
from datetime import datetime
from pathlib import Path

from database.db import DatabaseManager
from database.models import CURRENT_SCHEMA_VERSION


class DataExportService:
    TABLES = (
        "user_profile", "app_settings", "goals", "vocabulary_words",
        "study_materials", "study_sessions", "tasks", "daily_plans",
    )

    def __init__(self, database: DatabaseManager) -> None:
        self.database = database

    def export_json(self, destination: str | Path) -> Path:
        target = Path(destination)
        target.parent.mkdir(parents=True, exist_ok=True)
        payload = {
            "format": "StudyOS AI Data Export",
            "format_version": 1,
            "schema_version": CURRENT_SCHEMA_VERSION,
            "exported_at": datetime.now().isoformat(timespec="seconds"),
            "tables": {table: self._rows(table) for table in self.TABLES},
        }
        target.write_text(
            json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8"
        )
        return target

    def export_csv(self, destination_directory: str | Path) -> Path:
        directory = Path(destination_directory)
        directory.mkdir(parents=True, exist_ok=True)
        for table in self.TABLES:
            rows = self._rows(table)
            columns = self._columns(table)
            with (directory / f"{table}.csv").open(
                "w", newline="", encoding="utf-8-sig"
            ) as stream:
                writer = csv.DictWriter(stream, fieldnames=columns)
                writer.writeheader()
                writer.writerows(rows)
        return directory

    def _rows(self, table: str) -> list[dict[str, object]]:
        self._validate_table(table)
        rows = self.database.connect().execute(f'SELECT * FROM "{table}"').fetchall()
        return [dict(row) for row in rows]

    def _columns(self, table: str) -> list[str]:
        self._validate_table(table)
        return [
            str(row["name"])
            for row in self.database.connect().execute(
                f'PRAGMA table_info("{table}")'
            ).fetchall()
        ]

    def _validate_table(self, table: str) -> None:
        if table not in self.TABLES:
            raise ValueError("Unsupported export table")
