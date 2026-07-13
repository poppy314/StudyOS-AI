"""Infrastructure-level database model definitions.

Business models will be added in later sprints within their owning modules.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime
from sqlite3 import Row


CURRENT_SCHEMA_VERSION = 3

SCHEMA_METADATA_TABLE_SQL = """
CREATE TABLE IF NOT EXISTS schema_metadata (
    version INTEGER PRIMARY KEY,
    applied_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
)
"""

USER_PROFILE_TABLE_SQL = """
CREATE TABLE IF NOT EXISTS user_profile (
    id INTEGER PRIMARY KEY CHECK (id = 1),
    name TEXT NOT NULL,
    start_date TEXT NOT NULL,
    daily_hours REAL NOT NULL CHECK (daily_hours > 0 AND daily_hours <= 24)
)
"""

GOALS_TABLE_SQL = """
CREATE TABLE IF NOT EXISTS goals (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT NOT NULL,
    description TEXT NOT NULL DEFAULT '',
    target_date TEXT,
    progress INTEGER NOT NULL DEFAULT 0 CHECK (progress BETWEEN 0 AND 100),
    priority INTEGER NOT NULL DEFAULT 2 CHECK (priority BETWEEN 1 AND 3)
)
"""

VOCABULARY_WORDS_TABLE_SQL = """
CREATE TABLE IF NOT EXISTS vocabulary_words (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    word TEXT NOT NULL,
    meaning TEXT NOT NULL,
    example TEXT NOT NULL DEFAULT '',
    language TEXT NOT NULL CHECK (language IN ('English', 'Spanish')),
    category TEXT NOT NULL DEFAULT '',
    review_count INTEGER NOT NULL DEFAULT 0 CHECK (review_count >= 0),
    ease_factor REAL NOT NULL DEFAULT 2.5 CHECK (ease_factor >= 1.3),
    interval REAL NOT NULL DEFAULT 0 CHECK (interval >= 0),
    next_review TEXT NOT NULL,
    last_review TEXT,
    UNIQUE (word, language)
)
"""


@dataclass(frozen=True, slots=True)
class SchemaMetadata:
    """Represents an applied database schema version."""

    version: int
    applied_at: str


@dataclass(frozen=True, slots=True)
class UserProfile:
    """The single local StudyOS AI user."""

    id: int
    name: str
    start_date: date
    daily_hours: float

    @classmethod
    def from_row(cls, row: Row) -> "UserProfile":
        return cls(
            id=row["id"],
            name=row["name"],
            start_date=date.fromisoformat(row["start_date"]),
            daily_hours=row["daily_hours"],
        )


@dataclass(frozen=True, slots=True)
class Goal:
    """A long-term learning goal."""

    id: int
    title: str
    description: str
    target_date: date | None
    progress: int
    priority: int

    @classmethod
    def from_row(cls, row: Row) -> "Goal":
        target_date = row["target_date"]
        return cls(
            id=row["id"],
            title=row["title"],
            description=row["description"],
            target_date=date.fromisoformat(target_date) if target_date else None,
            progress=row["progress"],
            priority=row["priority"],
        )


@dataclass(frozen=True, slots=True)
class VocabularyWord:
    """A vocabulary card and its spaced-repetition state."""

    id: int
    word: str
    meaning: str
    example: str
    language: str
    category: str
    review_count: int
    ease_factor: float
    interval: float
    next_review: datetime
    last_review: datetime | None

    @classmethod
    def from_row(cls, row: Row) -> "VocabularyWord":
        last_review = row["last_review"]
        return cls(
            id=row["id"],
            word=row["word"],
            meaning=row["meaning"],
            example=row["example"],
            language=row["language"],
            category=row["category"],
            review_count=row["review_count"],
            ease_factor=row["ease_factor"],
            interval=row["interval"],
            next_review=datetime.fromisoformat(row["next_review"]),
            last_review=datetime.fromisoformat(last_review) if last_review else None,
        )
