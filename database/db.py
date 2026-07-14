"""SQLite connection and transaction management."""

from __future__ import annotations

import logging
import sqlite3
from contextlib import contextmanager
from pathlib import Path
from typing import Iterator

from database.models import (
    APP_SETTINGS_TABLE_SQL,
    CURRENT_SCHEMA_VERSION,
    DAILY_PLANS_TABLE_SQL,
    GOALS_TABLE_SQL,
    SCHEMA_METADATA_TABLE_SQL,
    STUDY_MATERIALS_TABLE_SQL,
    STUDY_SESSIONS_TABLE_SQL,
    TASKS_TABLE_SQL,
    USER_PROFILE_TABLE_SQL,
    VOCABULARY_WORDS_TABLE_SQL,
)


logger = logging.getLogger(__name__)


class DatabaseManager:
    """Own a SQLite connection and provide safe transaction boundaries."""

    def __init__(self, database_path: str | Path) -> None:
        self.database_path = Path(database_path)
        self._connection: sqlite3.Connection | None = None

    def connect(self) -> sqlite3.Connection:
        """Open and configure the connection, or return the existing one."""
        if self._connection is None:
            self.database_path.parent.mkdir(parents=True, exist_ok=True)
            self._connection = sqlite3.connect(self.database_path)
            self._connection.row_factory = sqlite3.Row
            self._connection.execute("PRAGMA foreign_keys = ON")
            logger.debug("Connected to SQLite database at %s", self.database_path)
        return self._connection

    def initialize(self) -> None:
        """Create infrastructure tables and record the current schema version."""
        with self.transaction() as connection:
            connection.execute(SCHEMA_METADATA_TABLE_SQL)
            connection.execute(USER_PROFILE_TABLE_SQL)
            self._add_column_if_missing(
                connection, "user_profile", "english_level",
                "TEXT NOT NULL DEFAULT 'Beginner'",
            )
            self._add_column_if_missing(
                connection, "user_profile", "spanish_level",
                "TEXT NOT NULL DEFAULT 'Beginner'",
            )
            self._add_column_if_missing(
                connection, "user_profile", "primary_focus",
                "TEXT NOT NULL DEFAULT 'AI Development'",
            )
            self._add_column_if_missing(
                connection, "user_profile", "learning_style",
                "TEXT NOT NULL DEFAULT 'Balanced'",
            )
            connection.execute(APP_SETTINGS_TABLE_SQL)
            connection.execute(GOALS_TABLE_SQL)
            connection.execute(VOCABULARY_WORDS_TABLE_SQL)
            connection.execute(STUDY_MATERIALS_TABLE_SQL)
            connection.execute(STUDY_SESSIONS_TABLE_SQL)
            connection.execute(TASKS_TABLE_SQL)
            self._add_column_if_missing(
                connection,
                "tasks",
                "completion_note",
                "TEXT NOT NULL DEFAULT ''",
            )
            self._add_column_if_missing(
                connection, "tasks", "completed_time", "TEXT"
            )
            connection.execute(DAILY_PLANS_TABLE_SQL)
            connection.execute(
                "INSERT OR IGNORE INTO schema_metadata (version) VALUES (?)",
                (CURRENT_SCHEMA_VERSION,),
            )
        logger.info("Database initialized at schema version %s", CURRENT_SCHEMA_VERSION)

    @staticmethod
    def _add_column_if_missing(
        connection: sqlite3.Connection,
        table: str,
        column: str,
        definition: str,
    ) -> None:
        columns = {
            row["name"]
            for row in connection.execute(f"PRAGMA table_info({table})").fetchall()
        }
        if column not in columns:
            connection.execute(
                f"ALTER TABLE {table} ADD COLUMN {column} {definition}"
            )

    @contextmanager
    def transaction(self) -> Iterator[sqlite3.Connection]:
        """Commit successful work and roll back the whole transaction on error."""
        connection = self.connect()
        try:
            yield connection
            connection.commit()
        except Exception:
            connection.rollback()
            logger.exception("Database transaction rolled back")
            raise

    def close(self) -> None:
        """Close the managed connection if it is open."""
        if self._connection is not None:
            self._connection.close()
            self._connection = None
            logger.debug("SQLite connection closed")

    def __enter__(self) -> "DatabaseManager":
        self.connect()
        return self

    def __exit__(self, exc_type: object, exc_value: object, traceback: object) -> None:
        self.close()
