from datetime import datetime, timedelta

import pytest

from database.db import DatabaseManager
from services.statistics_service import StatisticsService


NOW = datetime(2026, 7, 15, 12, 0)


@pytest.fixture
def statistics(tmp_path):
    database = DatabaseManager(tmp_path / "statistics.db")
    database.initialize()
    service = StatisticsService(database, now_provider=lambda: NOW)
    yield service, database
    database.close()


def test_empty_database_behavior(statistics) -> None:
    service, _ = statistics

    assert service.get_today_study_seconds() == 0
    assert service.get_week_study_seconds() == 0
    assert service.get_month_study_seconds() == 0
    assert service.get_total_words() == 0
    assert service.get_new_words_count() == 0
    assert service.get_review_count() == 0
    assert service.get_mastered_words_count() == 0
    assert service.get_goal_completion_rate() == 0
    assert service.get_completed_tasks_count() == 0
    assert service.get_total_tasks_count() == 0
    assert len(service.get_daily_study_trend()) == 7
    assert all(point.study_seconds == 0 for point in service.get_daily_study_trend())


def test_sample_study_sessions(statistics) -> None:
    service, database = statistics
    connection = database.connect()
    material_id = connection.execute(
        """
        INSERT INTO study_materials
            (title, source_path, file_type, content, imported_at)
        VALUES ('Statistics', 'sample.txt', 'TXT', 'content', ?)
        """,
        (NOW.isoformat(timespec="seconds"),),
    ).lastrowid
    sessions = (
        (NOW.replace(hour=9), 1200),
        (NOW - timedelta(days=1, hours=2), 600),
        (NOW - timedelta(days=8, hours=2), 300),
    )
    for started_at, duration in sessions:
        connection.execute(
            """
            INSERT INTO study_sessions
                (material_id, start_time, end_time, duration_seconds)
            VALUES (?, ?, ?, ?)
            """,
            (
                material_id,
                started_at.isoformat(timespec="seconds"),
                (started_at + timedelta(seconds=duration)).isoformat(
                    timespec="seconds"
                ),
                duration,
            ),
        )
    connection.commit()

    assert service.get_today_study_seconds() == 1200
    assert service.get_week_study_seconds() == 1800
    assert service.get_month_study_seconds() == 2100
    daily_trend = service.get_daily_study_trend()
    assert [point.study_seconds for point in daily_trend[-2:]] == [600, 1200]
    assert sum(
        point.study_seconds for point in service.get_monthly_study_trend()
    ) == 2100


def test_vocabulary_statistics(statistics) -> None:
    service, database = statistics
    connection = database.connect()
    words = (
        ("new", 0, 0, None),
        ("reviewed", 2, 3, NOW - timedelta(days=1)),
        ("mastered", 4, 21, NOW - timedelta(days=2)),
    )
    for word, review_count, interval, last_review in words:
        connection.execute(
            """
            INSERT INTO vocabulary_words
                (word, meaning, language, review_count, interval,
                 next_review, last_review)
            VALUES (?, 'meaning', 'English', ?, ?, ?, ?)
            """,
            (
                word,
                review_count,
                interval,
                NOW.isoformat(timespec="seconds"),
                last_review.isoformat(timespec="seconds") if last_review else None,
            ),
        )
    connection.commit()

    assert service.get_total_words() == 3
    assert service.get_new_words_count() == 1
    assert service.get_review_count() == 6
    assert service.get_mastered_words_count() == 1


def test_goal_completion_calculation(statistics) -> None:
    service, database = statistics
    database.connect().executemany(
        """
        INSERT INTO goals (title, description, progress, priority)
        VALUES (?, '', ?, 2)
        """,
        (("Completed", 100), ("In progress", 50), ("Not started", 0)),
    )
    database.connect().commit()

    assert service.get_goal_completion_rate() == 50.0
    assert service.get_completed_tasks_count() == 1
    assert service.get_total_tasks_count() == 3
