"""Aggregate local learning data into a provider-neutral context."""

from __future__ import annotations

import json
from collections import Counter
from collections.abc import Callable
from dataclasses import asdict, dataclass
from datetime import datetime

from database.models import Goal, Task
from services.statistics_service import StatisticsService
from services.study_service import StudyService
from services.task_service import TaskService
from services.vocabulary_service import VocabularyService


@dataclass(frozen=True, slots=True)
class UserLearningProfile:
    learning_style: str
    preferred_subject: str
    language_level: dict[str, str]
    primary_focus: str
    default_language: str


@dataclass(frozen=True, slots=True)
class LearningBehavior:
    average_completion_rate: float
    most_completed_subject: str | None
    preferred_learning_time: str | None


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
    completion_rate: float
    overdue_tasks_count: int
    average_daily_minutes: float
    preferred_subject: str | None
    user_profile: UserLearningProfile | None = None
    behavior: LearningBehavior | None = None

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
        settings_service=None,
        now_provider: Callable[[], datetime] | None = None,
    ) -> None:
        self.study = study_service
        self.vocabulary = vocabulary_service
        self.tasks = task_service
        self.statistics = statistics_service
        self.settings = settings_service
        self._now_provider = now_provider or datetime.now

    def build_context(self) -> LearningContext:
        now = self._now_provider()
        profile = self.study.get_user()
        trend = self.statistics.get_daily_study_trend(7)
        recent_seconds = sum(point.study_seconds for point in trend)
        default_language = (
            self.settings.get_value("default_language", "English")
            if self.settings else "English"
        )
        focus_subject = {
            "AI Development": "AI",
            "Language Learning": default_language,
            "Career Preparation": "Other",
        }.get(profile.primary_focus if profile else "", "Other")
        completion_rate = self.tasks.get_recent_completion_rate(7)
        most_completed = self.tasks.get_most_completed_subject()
        return LearningContext(
            user=profile.name if profile else None,
            daily_hours=profile.daily_hours if profile else 1.0,
            goals=self.study.list_goals(),
            pending_tasks=self.tasks.list_pending_tasks(),
            vocabulary_review_count=len(self.vocabulary.list_due_words(as_of=now)),
            english_words=self.statistics.get_words_count_by_language("English"),
            spanish_words=self.statistics.get_words_count_by_language("Spanish"),
            recent_study_hours=round(recent_seconds / 3600, 2),
            completion_rate=completion_rate,
            overdue_tasks_count=self.tasks.get_overdue_tasks_count(),
            average_daily_minutes=round(recent_seconds / 7 / 60, 2),
            preferred_subject=self._get_preferred_subject(),
            user_profile=(
                UserLearningProfile(
                    learning_style=profile.learning_style,
                    preferred_subject=focus_subject,
                    language_level={
                        "English": profile.english_level,
                        "Spanish": profile.spanish_level,
                    },
                    primary_focus=profile.primary_focus,
                    default_language=default_language,
                ) if profile else None
            ),
            behavior=LearningBehavior(
                average_completion_rate=completion_rate,
                most_completed_subject=most_completed,
                preferred_learning_time=self.statistics.get_preferred_learning_time(),
            ),
        )

    def _get_preferred_subject(self) -> str | None:
        rows = self.statistics.database.connect().execute(
            "SELECT content FROM daily_plans WHERE accepted = 1"
        ).fetchall()
        modifications: Counter[str] = Counter()
        for row in rows:
            try:
                content = json.loads(row["content"])
                generated = content.get("generated") or []
                final = content.get("final") or []
                subjects = {
                    str(item.get("subject"))
                    for item in generated + final
                    if isinstance(item, dict) and item.get("subject")
                }
                for subject in subjects:
                    before = self._subject_items(generated, subject)
                    after = self._subject_items(final, subject)
                    if before != after:
                        modifications[subject] += 1
            except (AttributeError, TypeError, ValueError, json.JSONDecodeError):
                continue
        if not modifications:
            return None
        return sorted(modifications, key=lambda item: (-modifications[item], item))[0]

    @staticmethod
    def _subject_items(items: list[object], subject: str) -> list[str]:
        return sorted(
            json.dumps(item, sort_keys=True, ensure_ascii=False)
            for item in items
            if isinstance(item, dict) and item.get("subject") == subject
        )
