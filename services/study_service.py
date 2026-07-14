"""Business operations for profiles and learning goals."""

from __future__ import annotations

import sqlite3
from datetime import date
from typing import Iterable

from database.db import DatabaseManager
from database.models import Goal, UserProfile


DEFAULT_GOAL_TITLES = (
    "AI Project",
    "English Speaking",
    "Spanish Learning",
    "Career Preparation",
)


class StudyService:
    """Coordinate user-profile and goal persistence for the desktop UI."""

    LANGUAGE_LEVELS = ("Beginner", "Intermediate", "Advanced")
    PRIMARY_FOCUSES = (
        "AI Development",
        "Language Learning",
        "Career Preparation",
    )
    LEARNING_STYLES = ("Balanced", "Reading", "Practice")

    def __init__(self, database: DatabaseManager) -> None:
        self.database = database

    def get_user(self) -> UserProfile | None:
        row = self.database.connect().execute(
            "SELECT * FROM user_profile WHERE id = 1"
        ).fetchone()
        return UserProfile.from_row(row) if row else None

    def create_user(
        self,
        name: str,
        daily_hours: float,
        start_date: date | None = None,
        english_level: str = "Beginner",
        spanish_level: str = "Beginner",
        primary_focus: str = "AI Development",
        learning_style: str = "Balanced",
    ) -> UserProfile:
        clean_name = self._validate_user(name, daily_hours)
        self._validate_profile_options(
            english_level, spanish_level, primary_focus, learning_style
        )
        actual_start_date = start_date or date.today()

        try:
            with self.database.transaction() as connection:
                connection.execute(
                    """
                    INSERT INTO user_profile
                        (id, name, start_date, daily_hours, english_level,
                         spanish_level, primary_focus, learning_style)
                    VALUES (1, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        clean_name, actual_start_date.isoformat(), daily_hours,
                        english_level, spanish_level, primary_focus, learning_style,
                    ),
                )
        except sqlite3.IntegrityError as error:
            raise ValueError("A user profile already exists") from error

        return self.get_user()  # type: ignore[return-value]

    def initialize_user(
        self,
        name: str,
        daily_hours: float,
        goal_titles: Iterable[str] = DEFAULT_GOAL_TITLES,
        english_level: str = "Beginner",
        spanish_level: str = "Beginner",
        primary_focus: str = "AI Development",
        learning_style: str = "Balanced",
    ) -> UserProfile:
        """Atomically create the first user and their initial goal list."""
        if self.get_user() is not None:
            raise ValueError("A user profile already exists")

        clean_name = self._validate_user(name, daily_hours)
        self._validate_profile_options(
            english_level, spanish_level, primary_focus, learning_style
        )
        clean_titles = [title.strip() for title in goal_titles if title.strip()]
        if not clean_titles:
            raise ValueError("At least one goal is required")

        start_date = date.today()
        with self.database.transaction() as connection:
            connection.execute(
                """
                INSERT INTO user_profile
                    (id, name, start_date, daily_hours, english_level,
                     spanish_level, primary_focus, learning_style)
                VALUES (1, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    clean_name, start_date.isoformat(), daily_hours,
                    english_level, spanish_level, primary_focus, learning_style,
                ),
            )
            connection.executemany(
                """
                INSERT INTO goals
                    (title, description, target_date, progress, priority)
                VALUES (?, '', NULL, 0, 2)
                """,
                ((title,) for title in clean_titles),
            )

        return self.get_user()  # type: ignore[return-value]

    def update_user_profile(
        self,
        *,
        name: str,
        daily_hours: float,
        english_level: str,
        spanish_level: str,
        primary_focus: str,
        learning_style: str,
    ) -> UserProfile:
        clean_name = self._validate_user(name, daily_hours)
        self._validate_profile_options(
            english_level, spanish_level, primary_focus, learning_style
        )
        with self.database.transaction() as connection:
            cursor = connection.execute(
                """
                UPDATE user_profile
                SET name = ?, daily_hours = ?, english_level = ?,
                    spanish_level = ?, primary_focus = ?, learning_style = ?
                WHERE id = 1
                """,
                (
                    clean_name, daily_hours, english_level, spanish_level,
                    primary_focus, learning_style,
                ),
            )
            if cursor.rowcount == 0:
                raise LookupError("User profile does not exist")
        return self.get_user()  # type: ignore[return-value]

    def create_goal(
        self,
        title: str,
        description: str = "",
        target_date: date | None = None,
        progress: int = 0,
        priority: int = 2,
    ) -> Goal:
        clean_title = title.strip()
        if not clean_title:
            raise ValueError("Goal title is required")
        self._validate_progress(progress)
        self._validate_priority(priority)

        with self.database.transaction() as connection:
            cursor = connection.execute(
                """
                INSERT INTO goals
                    (title, description, target_date, progress, priority)
                VALUES (?, ?, ?, ?, ?)
                """,
                (
                    clean_title,
                    description.strip(),
                    target_date.isoformat() if target_date else None,
                    progress,
                    priority,
                ),
            )
            goal_id = cursor.lastrowid

        return self.get_goal(goal_id)  # type: ignore[arg-type]

    def get_goal(self, goal_id: int) -> Goal:
        row = self.database.connect().execute(
            """
            SELECT id, title, description, target_date, progress, priority
            FROM goals WHERE id = ?
            """,
            (goal_id,),
        ).fetchone()
        if row is None:
            raise LookupError(f"Goal {goal_id} does not exist")
        return Goal.from_row(row)

    def list_goals(self) -> list[Goal]:
        rows = self.database.connect().execute(
            """
            SELECT id, title, description, target_date, progress, priority
            FROM goals
            ORDER BY priority DESC, target_date IS NULL, target_date, id
            """
        ).fetchall()
        return [Goal.from_row(row) for row in rows]

    def update_goal_progress(self, goal_id: int, progress: int) -> Goal:
        self._validate_progress(progress)
        with self.database.transaction() as connection:
            cursor = connection.execute(
                "UPDATE goals SET progress = ? WHERE id = ?",
                (progress, goal_id),
            )
            if cursor.rowcount == 0:
                raise LookupError(f"Goal {goal_id} does not exist")
        return self.get_goal(goal_id)

    @staticmethod
    def _validate_user(name: str, daily_hours: float) -> str:
        clean_name = name.strip()
        if not clean_name:
            raise ValueError("User name is required")
        if not 0 < daily_hours <= 24:
            raise ValueError("Daily learning time must be between 0 and 24 hours")
        return clean_name

    @classmethod
    def _validate_profile_options(
        cls,
        english_level: str,
        spanish_level: str,
        primary_focus: str,
        learning_style: str,
    ) -> None:
        if english_level not in cls.LANGUAGE_LEVELS:
            raise ValueError("Invalid English level")
        if spanish_level not in cls.LANGUAGE_LEVELS:
            raise ValueError("Invalid Spanish level")
        if primary_focus not in cls.PRIMARY_FOCUSES:
            raise ValueError("Invalid primary learning focus")
        if learning_style not in cls.LEARNING_STYLES:
            raise ValueError("Invalid learning style")

    @staticmethod
    def _validate_progress(progress: int) -> None:
        if not 0 <= progress <= 100:
            raise ValueError("Goal progress must be between 0 and 100")

    @staticmethod
    def _validate_priority(priority: int) -> None:
        if priority not in (1, 2, 3):
            raise ValueError("Goal priority must be 1, 2, or 3")
