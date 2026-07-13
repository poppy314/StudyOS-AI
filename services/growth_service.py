"""Dashboard aggregation and dynamic XP growth calculations."""

from __future__ import annotations

from dataclasses import dataclass

from services.statistics_service import (
    RecentActivity,
    StatisticsService,
    StudyTrendPoint,
)
from services.task_service import TaskService


@dataclass(frozen=True, slots=True)
class GrowthLevel:
    level: int
    name: str
    total_xp: int
    progress_percent: int
    next_level_xp: int | None


@dataclass(frozen=True, slots=True)
class DashboardSummary:
    today_study_seconds: int
    week_study_seconds: int
    english_words: int
    spanish_words: int
    review_count: int
    goal_completion_rate: float
    study_streak: int
    growth: GrowthLevel
    study_trend: list[StudyTrendPoint]
    recent_activities: list[RecentActivity]


class GrowthService:
    """Build Dashboard-ready growth data without persisting derived XP."""

    XP_PER_REVIEW = 5
    LEVELS = (
        (1, "Beginner", 0, 100),
        (2, "Learner", 100, 300),
        (3, "Explorer", 300, 600),
        (4, "Builder", 600, 1000),
        (5, "Professional", 1000, None),
    )

    def __init__(
        self,
        statistics_service: StatisticsService,
        task_service: TaskService | None = None,
    ) -> None:
        self.statistics = statistics_service
        self.tasks = task_service or TaskService(statistics_service.database)

    def calculate_total_xp(self) -> int:
        study_xp = self.statistics.get_total_study_minutes()
        vocabulary_xp = self.statistics.get_review_count() * self.XP_PER_REVIEW
        task_xp = self.tasks.get_completed_task_xp()
        return study_xp + vocabulary_xp + task_xp

    def get_growth_level(self, total_xp: int | None = None) -> GrowthLevel:
        xp = self.calculate_total_xp() if total_xp is None else total_xp
        if xp < 0:
            raise ValueError("XP cannot be negative")

        for level, name, minimum, upper_bound in self.LEVELS:
            if upper_bound is None or xp < upper_bound:
                progress = 100 if upper_bound is None else round(
                    (xp - minimum) / (upper_bound - minimum) * 100
                )
                return GrowthLevel(
                    level=level,
                    name=name,
                    total_xp=xp,
                    progress_percent=max(0, min(100, progress)),
                    next_level_xp=upper_bound,
                )
        raise RuntimeError("Growth level configuration is invalid")

    def get_dashboard_summary(self) -> DashboardSummary:
        study_trend = self.statistics.get_daily_study_trend(7)
        return DashboardSummary(
            today_study_seconds=self.statistics.get_today_study_seconds(),
            week_study_seconds=sum(
                point.study_seconds for point in study_trend
            ),
            english_words=self.statistics.get_words_count_by_language("English"),
            spanish_words=self.statistics.get_words_count_by_language("Spanish"),
            review_count=self.statistics.get_review_count(),
            goal_completion_rate=self.statistics.get_goal_completion_rate(),
            study_streak=self.statistics.get_study_streak(),
            growth=self.get_growth_level(),
            study_trend=study_trend,
            recent_activities=self.statistics.get_recent_activities(5),
        )
