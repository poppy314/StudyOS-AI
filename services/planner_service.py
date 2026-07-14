"""Orchestrate context gathering, plan generation, and task acceptance."""

from __future__ import annotations

from collections.abc import Callable, Iterable
from datetime import date, datetime

from database.models import Task
from services.ai.provider import AIProvider, PlanItem
from services.learning_context_service import LearningContextService
from services.task_service import TaskService


class PlannerService:
    PRIORITIES = {"low": 1, "medium": 2, "high": 3}

    def __init__(
        self,
        context_service: LearningContextService,
        provider: AIProvider,
        task_service: TaskService,
        now_provider: Callable[[], datetime] | None = None,
    ) -> None:
        self.context_service = context_service
        self.provider = provider
        self.tasks = task_service
        self._now_provider = now_provider or datetime.now

    def generate_daily_plan(self) -> list[PlanItem]:
        return self.provider.generate_plan(self.context_service.build_context())

    def accept_plan(
        self,
        plan: Iterable[PlanItem],
        plan_date: date | None = None,
    ) -> list[Task]:
        target_date = plan_date or self._now_provider().date()
        created: list[Task] = []
        for item in plan:
            priority = self.PRIORITIES.get(item.priority.lower())
            if priority is None:
                raise ValueError(f"Unknown plan priority: {item.priority}")
            created.append(
                self.tasks.create_task(
                    title=item.title,
                    description=item.description,
                    subject=item.subject,
                    task_date=target_date,
                    duration_minutes=item.duration_minutes,
                    priority=priority,
                    xp_reward=max(5, item.duration_minutes // 10),
                )
            )
        return created
