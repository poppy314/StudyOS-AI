"""Aggregate local learning data into a provider-neutral context."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import asdict, dataclass
from datetime import datetime

from database.models import Goal, Task
from services.statistics_service import StatisticsService
from services.study_service import StudyService
from services.task_service import TaskService
from services.vocabulary_service import VocabularyService


@dataclass(frozen=True, slots=True)
class LearningContext:
    user: str | None
    daily_hours: float
    goals: list[Goal]
    pending_tasks: list[Task]
    vocabulary_review_count: int
    english_words: int
    spanish_words: int
    recent_study_hours: float

    def as_dict(self) -> dict[str, object]:
        return asdict(self)


class LearningContextService:
    """Build one read-only snapshot for planners and future LLM providers."""

    def __init__(
        self,
        study_service: StudyService,
        vocabulary_service: VocabularyService,
        task_service: TaskService,
        statistics_service: StatisticsService,
        now_provider: Callable[[], datetime] | None = None,
    ) -> None:
        self.study = study_service
        self.vocabulary = vocabulary_service
        self.tasks = task_service
        self.statistics = statistics_service
        self._now_provider = now_provider or datetime.now

    def build_context(self) -> LearningContext:
        now = self._now_provider()
        profile = self.study.get_user()
        trend = self.statistics.get_daily_study_trend(7)
        recent_seconds = sum(point.study_seconds for point in trend)
        return LearningContext(
            user=profile.name if profile else None,
            daily_hours=profile.daily_hours if profile else 1.0,
            goals=self.study.list_goals(),
            pending_tasks=self.tasks.list_pending_tasks(),
            vocabulary_review_count=len(self.vocabulary.list_due_words(as_of=now)),
            english_words=self.statistics.get_words_count_by_language("English"),
            spanish_words=self.statistics.get_words_count_by_language("Spanish"),
            recent_study_hours=round(recent_seconds / 3600, 2),
        )
