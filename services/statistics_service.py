"""Read-only aggregate statistics for StudyOS AI."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from datetime import date, datetime, time, timedelta

from database.db import DatabaseManager


@dataclass(frozen=True, slots=True)
class StudyTrendPoint:
    """Study duration aggregated for one calendar day."""

    day: date
    study_seconds: int


class StatisticsService:
    """Provide read-only study, vocabulary, and goal aggregates."""

    MASTERED_INTERVAL_DAYS = 21

    def __init__(
        self,
        database: DatabaseManager,
        now_provider: Callable[[], datetime] | None = None,
    ) -> None:
        self.database = database
        self._now_provider = now_provider or datetime.now

    def get_today_study_seconds(self) -> int:
        now = self._now_provider()
        start = datetime.combine(now.date(), time.min)
        return self._get_study_seconds_between(start, now)

    def get_week_study_seconds(self) -> int:
        now = self._now_provider()
        week_start = now.date() - timedelta(days=now.weekday())
        start = datetime.combine(week_start, time.min)
        return self._get_study_seconds_between(start, now)

    def get_month_study_seconds(self) -> int:
        now = self._now_provider()
        start = datetime.combine(now.date().replace(day=1), time.min)
        return self._get_study_seconds_between(start, now)

    def get_daily_study_trend(self, days: int = 7) -> list[StudyTrendPoint]:
        return self._get_study_trend(days)

    def get_monthly_study_trend(self, days: int = 30) -> list[StudyTrendPoint]:
        """Return a daily trend covering the rolling monthly window."""
        return self._get_study_trend(days)

    def get_total_words(self) -> int:
        return self._integer_scalar("SELECT COUNT(*) FROM vocabulary_words")

    def get_new_words_count(self) -> int:
        return self._integer_scalar(
            "SELECT COUNT(*) FROM vocabulary_words WHERE last_review IS NULL"
        )

    def get_review_count(self) -> int:
        """Return the sum of stored successful review streak counts."""
        return self._integer_scalar(
            "SELECT COALESCE(SUM(review_count), 0) FROM vocabulary_words"
        )

    def get_mastered_words_count(self) -> int:
        return self._integer_scalar(
            "SELECT COUNT(*) FROM vocabulary_words WHERE interval >= ?",
            (self.MASTERED_INTERVAL_DAYS,),
        )

    def get_goal_completion_rate(self) -> float:
        row = self.database.connect().execute(
            "SELECT COALESCE(AVG(progress), 0) FROM goals"
        ).fetchone()
        return round(float(row[0]), 2)

    def get_completed_tasks_count(self) -> int:
        """Count completed goals until a dedicated task table exists."""
        return self._integer_scalar(
            "SELECT COUNT(*) FROM goals WHERE progress = 100"
        )

    def get_total_tasks_count(self) -> int:
        """Count goals until a dedicated task table exists."""
        return self._integer_scalar("SELECT COUNT(*) FROM goals")

    def _get_study_seconds_between(
        self,
        start: datetime,
        end: datetime,
    ) -> int:
        return self._integer_scalar(
            """
            SELECT COALESCE(SUM(duration_seconds), 0)
            FROM study_sessions
            WHERE end_time IS NOT NULL
              AND duration_seconds IS NOT NULL
              AND start_time >= ?
              AND start_time < ?
            """,
            (
                start.isoformat(timespec="seconds"),
                end.isoformat(timespec="seconds"),
            ),
        )

    def _get_study_trend(self, days: int) -> list[StudyTrendPoint]:
        if days <= 0:
            raise ValueError("Trend days must be greater than zero")

        now = self._now_provider()
        first_day = now.date() - timedelta(days=days - 1)
        start = datetime.combine(first_day, time.min)
        rows = self.database.connect().execute(
            """
            SELECT substr(start_time, 1, 10) AS study_date,
                   COALESCE(SUM(duration_seconds), 0) AS study_seconds
            FROM study_sessions
            WHERE end_time IS NOT NULL
              AND duration_seconds IS NOT NULL
              AND start_time >= ?
              AND start_time < ?
            GROUP BY substr(start_time, 1, 10)
            ORDER BY study_date
            """,
            (
                start.isoformat(timespec="seconds"),
                now.isoformat(timespec="seconds"),
            ),
        ).fetchall()
        seconds_by_day = {
            date.fromisoformat(row["study_date"]): int(row["study_seconds"])
            for row in rows
        }
        return [
            StudyTrendPoint(
                day=first_day + timedelta(days=offset),
                study_seconds=seconds_by_day.get(
                    first_day + timedelta(days=offset), 0
                ),
            )
            for offset in range(days)
        ]

    def _integer_scalar(
        self,
        query: str,
        parameters: tuple[object, ...] = (),
    ) -> int:
        row = self.database.connect().execute(query, parameters).fetchone()
        return int(row[0])
