from datetime import datetime, timedelta

import pytest

from database.db import DatabaseManager
from services.growth_service import GrowthService
from services.statistics_service import StatisticsService


NOW = datetime(2026, 7, 13, 12, 0)


@pytest.fixture
def growth_context(tmp_path):
    database = DatabaseManager(tmp_path / "growth.db")
    database.initialize()
    statistics = StatisticsService(database, now_provider=lambda: NOW)
    growth = GrowthService(statistics)
    yield growth, statistics, database
    database.close()


def _insert_material(database: DatabaseManager) -> int:
    cursor = database.connect().execute(
        """
        INSERT INTO study_materials
            (title, source_path, file_type, content, imported_at)
        VALUES ('Growth Notes', 'growth.txt', 'TXT', 'content', ?)
        """,
        (NOW.isoformat(timespec="seconds"),),
    )
    database.connect().commit()
    return cursor.lastrowid


def _insert_session(
    database: DatabaseManager,
    material_id: int,
    started_at: datetime,
    duration_seconds: int,
) -> None:
    database.connect().execute(
        """
        INSERT INTO study_sessions
            (material_id, start_time, end_time, duration_seconds)
        VALUES (?, ?, ?, ?)
        """,
        (
            material_id,
            started_at.isoformat(timespec="seconds"),
            (started_at + timedelta(seconds=duration_seconds)).isoformat(
                timespec="seconds"
            ),
            duration_seconds,
        ),
    )
    database.connect().commit()


def test_xp_calculation(growth_context) -> None:
    growth, _, database = growth_context
    material_id = _insert_material(database)
    _insert_session(database, material_id, NOW.replace(hour=9), 125)
    _insert_session(database, material_id, NOW.replace(hour=10), 59)
    database.connect().execute(
        """
        INSERT INTO vocabulary_words
            (word, meaning, language, review_count, interval,
             next_review, last_review)
        VALUES ('learn', 'study', 'English', 3, 3, ?, ?)
        """,
        (NOW.isoformat(timespec="seconds"), NOW.isoformat(timespec="seconds")),
    )
    database.connect().execute(
        """
        INSERT INTO tasks
            (title, description, subject, date, duration_minutes,
             status, priority, xp_reward, created_time)
        VALUES ('Complete Sprint', '', 'AI', ?, 30,
                'completed', 3, 50, ?)
        """,
        (NOW.date().isoformat(), NOW.isoformat(timespec="seconds")),
    )
    database.connect().commit()

    assert growth.calculate_total_xp() == 67
    assert growth.get_growth_level().name == "Beginner"
    assert growth.get_growth_level(100).name == "Learner"
    assert growth.get_growth_level(1000).name == "Professional"


def test_consecutive_study_days(growth_context) -> None:
    _, statistics, database = growth_context
    material_id = _insert_material(database)
    for days_ago in (3, 2, 1):
        _insert_session(
            database,
            material_id,
            NOW - timedelta(days=days_ago, hours=2),
            600,
        )

    assert statistics.get_study_streak() == 3


def test_recent_activity(growth_context) -> None:
    _, statistics, database = growth_context
    material_id = _insert_material(database)
    _insert_session(database, material_id, NOW - timedelta(days=1), 2700)
    for index in range(2):
        database.connect().execute(
            """
            INSERT INTO vocabulary_words
                (word, meaning, language, review_count, interval,
                 next_review, last_review)
            VALUES (?, 'meaning', 'English', 1, 1, ?, ?)
            """,
            (
                f"word-{index}",
                NOW.isoformat(timespec="seconds"),
                NOW.isoformat(timespec="seconds"),
            ),
        )
    database.connect().commit()

    activities = statistics.get_recent_activities()

    assert activities[0].activity_type == "Vocabulary"
    assert activities[0].detail == "Reviewed 2 words"
    assert activities[1].activity_type == "Study Room"
    assert activities[1].title == "Growth Notes"
    assert activities[1].detail == "45 min"
