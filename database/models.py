"""Infrastructure-level database model definitions.

Business models will be added in later sprints within their owning modules.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime
from sqlite3 import Row


CURRENT_SCHEMA_VERSION = 7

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
    daily_hours REAL NOT NULL CHECK (daily_hours > 0 AND daily_hours <= 24),
    english_level TEXT NOT NULL DEFAULT 'Beginner',
    spanish_level TEXT NOT NULL DEFAULT 'Beginner',
    primary_focus TEXT NOT NULL DEFAULT 'AI Development',
    learning_style TEXT NOT NULL DEFAULT 'Balanced'
)
"""

APP_SETTINGS_TABLE_SQL = """
CREATE TABLE IF NOT EXISTS app_settings (
    key TEXT PRIMARY KEY,
    value TEXT NOT NULL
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

STUDY_MATERIALS_TABLE_SQL = """
CREATE TABLE IF NOT EXISTS study_materials (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT NOT NULL,
    source_path TEXT NOT NULL,
    file_type TEXT NOT NULL CHECK (file_type IN ('TXT', 'Markdown')),
    content TEXT NOT NULL,
    imported_at TEXT NOT NULL
)
"""

STUDY_SESSIONS_TABLE_SQL = """
CREATE TABLE IF NOT EXISTS study_sessions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    material_id INTEGER NOT NULL,
    start_time TEXT NOT NULL,
    end_time TEXT,
    duration_seconds INTEGER,
    FOREIGN KEY (material_id) REFERENCES study_materials (id) ON DELETE CASCADE,
    CHECK (duration_seconds IS NULL OR duration_seconds >= 0)
)
"""

TASKS_TABLE_SQL = """
CREATE TABLE IF NOT EXISTS tasks (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT NOT NULL,
    description TEXT NOT NULL DEFAULT '',
    subject TEXT NOT NULL CHECK (subject IN ('AI', 'English', 'Spanish', 'Other')),
    date TEXT NOT NULL,
    duration_minutes INTEGER NOT NULL CHECK (duration_minutes > 0),
    status TEXT NOT NULL DEFAULT 'pending'
        CHECK (status IN ('pending', 'completed')),
    priority INTEGER NOT NULL DEFAULT 2 CHECK (priority BETWEEN 1 AND 3),
    xp_reward INTEGER NOT NULL DEFAULT 10 CHECK (xp_reward >= 0),
    created_time TEXT NOT NULL,
    completion_note TEXT NOT NULL DEFAULT '',
    completed_time TEXT
)
"""

DAILY_PLANS_TABLE_SQL = """
CREATE TABLE IF NOT EXISTS daily_plans (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    date TEXT NOT NULL,
    content TEXT NOT NULL,
    source TEXT NOT NULL CHECK (source IN ('rule', 'ai')),
    created_time TEXT NOT NULL,
    accepted INTEGER NOT NULL DEFAULT 0 CHECK (accepted IN (0, 1))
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
    english_level: str
    spanish_level: str
    primary_focus: str
    learning_style: str

    @classmethod
    def from_row(cls, row: Row) -> "UserProfile":
        return cls(
            id=row["id"],
            name=row["name"],
            start_date=date.fromisoformat(row["start_date"]),
            daily_hours=row["daily_hours"],
            english_level=row["english_level"],
            spanish_level=row["spanish_level"],
            primary_focus=row["primary_focus"],
            learning_style=row["learning_style"],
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


@dataclass(frozen=True, slots=True)
class StudyMaterial:
    """An imported local text or Markdown learning resource."""

    id: int
    title: str
    source_path: str
    file_type: str
    content: str
    imported_at: datetime

    @classmethod
    def from_row(cls, row: Row) -> "StudyMaterial":
        return cls(
            id=row["id"],
            title=row["title"],
            source_path=row["source_path"],
            file_type=row["file_type"],
            content=row["content"],
            imported_at=datetime.fromisoformat(row["imported_at"]),
        )


@dataclass(frozen=True, slots=True)
class StudySession:
    """One timed reading session associated with a material."""

    id: int
    material_id: int
    start_time: datetime
    end_time: datetime | None
    duration_seconds: int | None

    @classmethod
    def from_row(cls, row: Row) -> "StudySession":
        end_time = row["end_time"]
        return cls(
            id=row["id"],
            material_id=row["material_id"],
            start_time=datetime.fromisoformat(row["start_time"]),
            end_time=datetime.fromisoformat(end_time) if end_time else None,
            duration_seconds=row["duration_seconds"],
        )


@dataclass(frozen=True, slots=True)
class Task:
    """A scheduled learning task that can earn XP when completed."""

    id: int
    title: str
    description: str
    subject: str
    date: date
    duration_minutes: int
    status: str
    priority: int
    xp_reward: int
    created_time: datetime
    completion_note: str
    completed_time: datetime | None

    @classmethod
    def from_row(cls, row: Row) -> "Task":
        completed_time = row["completed_time"]
        return cls(
            id=row["id"],
            title=row["title"],
            description=row["description"],
            subject=row["subject"],
            date=date.fromisoformat(row["date"]),
            duration_minutes=row["duration_minutes"],
            status=row["status"],
            priority=row["priority"],
            xp_reward=row["xp_reward"],
            created_time=datetime.fromisoformat(row["created_time"]),
            completion_note=row["completion_note"],
            completed_time=(
                datetime.fromisoformat(completed_time) if completed_time else None
            ),
        )


@dataclass(frozen=True, slots=True)
class DailyPlan:
    """A generated plan and its acceptance state."""

    id: int
    date: date
    content: str
    source: str
    created_time: datetime
    accepted: bool

    @classmethod
    def from_row(cls, row: Row) -> "DailyPlan":
        return cls(
            id=row["id"],
            date=date.fromisoformat(row["date"]),
            content=row["content"],
            source=row["source"],
            created_time=datetime.fromisoformat(row["created_time"]),
            accepted=bool(row["accepted"]),
        )
