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


@dataclass(frozen=True, slots=True)
class RecentActivity:
    """A display-ready recent learning event."""

    occurred_at: datetime
    activity_type: str
    title: str
    detail: str


@dataclass(frozen=True, slots=True)
class GoalCompletionAnalysis:
    """Goal progress distribution for Statistics 1.0."""

    total: int
    completed: int
    in_progress: int
    not_started: int
    completion_rate: float


@dataclass(frozen=True, slots=True)
class StatisticsOverview:
    """Range-aware data bundle consumed by the Statistics page."""

    start_date: date
    end_date: date
    study_seconds: int
    study_trend: list[StudyTrendPoint]
    vocabulary_growth: dict[str, int]
    review_counts: dict[str, int]
    goal_analysis: GoalCompletionAnalysis
    learning_type_distribution: dict[str, int]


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

    def get_total_study_minutes(self) -> int:
        """Return earned whole study minutes across completed sessions."""
        return self._integer_scalar(
            """
            SELECT COALESCE(SUM(CAST(duration_seconds / 60 AS INTEGER)), 0)
            FROM study_sessions
            WHERE end_time IS NOT NULL AND duration_seconds IS NOT NULL
            """
        )

    def get_active_study_days(self) -> int:
        return self._integer_scalar(
            """
            SELECT COUNT(DISTINCT substr(start_time, 1, 10))
            FROM study_sessions
            WHERE end_time IS NOT NULL AND duration_seconds IS NOT NULL
            """
        )

    def get_preferred_learning_time(self) -> str | None:
        rows = self.database.connect().execute(
            """
            SELECT CAST(substr(start_time, 12, 2) AS INTEGER) AS hour,
                   COALESCE(SUM(duration_seconds), 0) AS seconds
            FROM study_sessions
            WHERE end_time IS NOT NULL AND duration_seconds IS NOT NULL
            GROUP BY hour
            """
        ).fetchall()
        if not rows:
            return None
        totals = {"Morning": 0, "Afternoon": 0, "Evening": 0}
        for row in rows:
            hour = int(row["hour"])
            bucket = "Morning" if 5 <= hour < 12 else "Afternoon" if hour < 18 else "Evening"
            totals[bucket] += int(row["seconds"])
        return max(totals, key=lambda name: (totals[name], name))

    def get_daily_study_trend(self, days: int = 7) -> list[StudyTrendPoint]:
        return self._get_study_trend(days)

    def get_monthly_study_trend(self, days: int = 30) -> list[StudyTrendPoint]:
        """Return a daily trend covering the rolling monthly window."""
        return self._get_study_trend(days)

    def get_study_seconds_for_range(
        self,
        start_date: date,
        end_date: date,
    ) -> int:
        start, end_exclusive = self._range_boundaries(start_date, end_date)
        return self._get_study_seconds_between(start, end_exclusive)

    def get_study_trend_for_range(
        self,
        start_date: date,
        end_date: date,
    ) -> list[StudyTrendPoint]:
        start, end_exclusive = self._range_boundaries(start_date, end_date)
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
                end_exclusive.isoformat(timespec="seconds"),
            ),
        ).fetchall()
        seconds_by_day = {
            date.fromisoformat(row["study_date"]): int(row["study_seconds"])
            for row in rows
        }
        day_count = (end_date - start_date).days + 1
        return [
            StudyTrendPoint(
                day=start_date + timedelta(days=offset),
                study_seconds=seconds_by_day.get(
                    start_date + timedelta(days=offset), 0
                ),
            )
            for offset in range(day_count)
        ]

    def get_total_words(self) -> int:
        return self._integer_scalar("SELECT COUNT(*) FROM vocabulary_words")

    def get_words_count_by_language(self, language: str) -> int:
        normalized = language.strip().title()
        if normalized not in ("English", "Spanish"):
            raise ValueError("Language must be English or Spanish")
        return self._integer_scalar(
            "SELECT COUNT(*) FROM vocabulary_words WHERE language = ?",
            (normalized,),
        )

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

    def get_vocabulary_growth_statistics(self) -> dict[str, int]:
        """Return the current vocabulary state available in schema version 4."""
        return {
            "English": self.get_words_count_by_language("English"),
            "Spanish": self.get_words_count_by_language("Spanish"),
            "New": self.get_new_words_count(),
            "Mastered": self.get_mastered_words_count(),
        }

    def get_review_statistics(
        self,
        start_date: date | None = None,
        end_date: date | None = None,
    ) -> dict[str, int]:
        query = """
            SELECT language, COALESCE(SUM(review_count), 0) AS reviews
            FROM vocabulary_words
        """
        parameters: tuple[object, ...] = ()
        if start_date is not None or end_date is not None:
            if start_date is None or end_date is None:
                raise ValueError("Both start_date and end_date are required")
            start, end_exclusive = self._range_boundaries(start_date, end_date)
            query += " WHERE last_review >= ? AND last_review < ?"
            parameters = (
                start.isoformat(timespec="seconds"),
                end_exclusive.isoformat(timespec="seconds"),
            )
        query += " GROUP BY language"
        rows = self.database.connect().execute(query, parameters).fetchall()
        counts = {"English": 0, "Spanish": 0}
        counts.update({row["language"]: int(row["reviews"]) for row in rows})
        return counts

    def get_goal_completion_rate(self) -> float:
        row = self.database.connect().execute(
            "SELECT COALESCE(AVG(progress), 0) FROM goals"
        ).fetchone()
        return round(float(row[0]), 2)

    def get_completed_tasks_count(self) -> int:
        return self._integer_scalar(
            "SELECT COUNT(*) FROM tasks WHERE status = 'completed'"
        )

    def get_total_tasks_count(self) -> int:
        return self._integer_scalar("SELECT COUNT(*) FROM tasks")

    def get_goal_completion_analysis(self) -> GoalCompletionAnalysis:
        row = self.database.connect().execute(
            """
            SELECT COUNT(*) AS total,
                   SUM(CASE WHEN progress = 100 THEN 1 ELSE 0 END) AS completed,
                   SUM(CASE WHEN progress > 0 AND progress < 100 THEN 1 ELSE 0 END)
                       AS in_progress,
                   SUM(CASE WHEN progress = 0 THEN 1 ELSE 0 END) AS not_started,
                   COALESCE(AVG(progress), 0) AS completion_rate
            FROM goals
            """
        ).fetchone()
        return GoalCompletionAnalysis(
            total=int(row["total"]),
            completed=int(row["completed"] or 0),
            in_progress=int(row["in_progress"] or 0),
            not_started=int(row["not_started"] or 0),
            completion_rate=round(float(row["completion_rate"]), 2),
        )

    def get_learning_type_distribution(
        self,
        start_date: date,
        end_date: date,
    ) -> dict[str, int]:
        """Return comparable activity units for study sessions and reviews."""
        start, end_exclusive = self._range_boundaries(start_date, end_date)
        parameters = (
            start.isoformat(timespec="seconds"),
            end_exclusive.isoformat(timespec="seconds"),
        )
        study_sessions = self._integer_scalar(
            """
            SELECT COUNT(*) FROM study_sessions
            WHERE end_time IS NOT NULL
              AND duration_seconds IS NOT NULL
              AND start_time >= ?
              AND start_time < ?
            """,
            parameters,
        )
        vocabulary_reviews = self._integer_scalar(
            """
            SELECT COALESCE(SUM(review_count), 0) FROM vocabulary_words
            WHERE last_review >= ? AND last_review < ?
            """,
            parameters,
        )
        return {
            "Study Room sessions": study_sessions,
            "Vocabulary reviews": vocabulary_reviews,
        }

    def get_statistics_overview(self, days: int = 7) -> StatisticsOverview:
        if days <= 0:
            raise ValueError("Statistics days must be greater than zero")
        end_date = self._now_provider().date()
        start_date = end_date - timedelta(days=days - 1)
        return StatisticsOverview(
            start_date=start_date,
            end_date=end_date,
            study_seconds=self.get_study_seconds_for_range(start_date, end_date),
            study_trend=self.get_study_trend_for_range(start_date, end_date),
            vocabulary_growth=self.get_vocabulary_growth_statistics(),
            review_counts=self.get_review_statistics(start_date, end_date),
            goal_analysis=self.get_goal_completion_analysis(),
            learning_type_distribution=self.get_learning_type_distribution(
                start_date, end_date
            ),
        )

    def get_study_streak(self) -> int:
        """Count consecutive study dates ending at the latest recorded date."""
        now = self._now_provider()
        rows = self.database.connect().execute(
            """
            SELECT DISTINCT substr(start_time, 1, 10) AS study_date
            FROM study_sessions
            WHERE end_time IS NOT NULL
              AND duration_seconds IS NOT NULL
              AND start_time < ?
            ORDER BY study_date DESC
            """,
            (now.isoformat(timespec="seconds"),),
        ).fetchall()
        if not rows:
            return 0

        dates = [date.fromisoformat(row["study_date"]) for row in rows]
        streak = 1
        for previous, current in zip(dates, dates[1:]):
            if previous - current != timedelta(days=1):
                break
            streak += 1
        return streak

    def get_recent_activities(self, limit: int = 5) -> list[RecentActivity]:
        if limit <= 0:
            return []

        session_rows = self.database.connect().execute(
            """
            SELECT s.start_time, s.duration_seconds, m.title
            FROM study_sessions AS s
            JOIN study_materials AS m ON m.id = s.material_id
            WHERE s.end_time IS NOT NULL AND s.duration_seconds IS NOT NULL
            ORDER BY s.start_time DESC
            LIMIT ?
            """,
            (limit,),
        ).fetchall()
        activities = [
            RecentActivity(
                occurred_at=datetime.fromisoformat(row["start_time"]),
                activity_type="Study Room",
                title=row["title"],
                detail=self._format_duration(row["duration_seconds"]),
            )
            for row in session_rows
        ]

        vocabulary_rows = self.database.connect().execute(
            """
            SELECT substr(last_review, 1, 10) AS review_date,
                   MAX(last_review) AS latest_review,
                   COUNT(*) AS reviewed_words
            FROM vocabulary_words
            WHERE last_review IS NOT NULL
            GROUP BY substr(last_review, 1, 10)
            ORDER BY latest_review DESC
            LIMIT ?
            """,
            (limit,),
        ).fetchall()
        activities.extend(
            RecentActivity(
                occurred_at=datetime.fromisoformat(row["latest_review"]),
                activity_type="Vocabulary",
                title="Vocabulary review",
                detail=f"Reviewed {row['reviewed_words']} words",
            )
            for row in vocabulary_rows
        )
        activities.sort(key=lambda item: item.occurred_at, reverse=True)
        return activities[:limit]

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

    @staticmethod
    def _range_boundaries(
        start_date: date,
        end_date: date,
    ) -> tuple[datetime, datetime]:
        if start_date > end_date:
            raise ValueError("start_date cannot be after end_date")
        start = datetime.combine(start_date, time.min)
        end_exclusive = datetime.combine(end_date + timedelta(days=1), time.min)
        return start, end_exclusive

    @staticmethod
    def _format_duration(duration_seconds: int) -> str:
        minutes = duration_seconds // 60
        if minutes:
            return f"{minutes} min"
        return f"{duration_seconds} sec"
