"""Orchestrate context, provider validation, plan history, and acceptance."""

from __future__ import annotations

import json
from collections.abc import Callable, Iterable
from datetime import date, datetime

from database.models import DailyPlan, Task
from services.ai.provider import AIProvider, PlanItem
from services.ai.response_parser import PlanResponseParser
from services.learning_context_service import LearningContextService
from services.rule_planner import RulePlanner
from services.task_service import TaskService


class PlannerService:
    PRIORITIES = {"low": 1, "medium": 2, "high": 3}

    def __init__(
        self,
        context_service: LearningContextService,
        provider: AIProvider,
        task_service: TaskService,
        now_provider: Callable[[], datetime] | None = None,
        response_parser: PlanResponseParser | None = None,
        fallback_planner: RulePlanner | None = None,
    ) -> None:
        self.context_service = context_service
        self.provider = provider
        self.tasks = task_service
        self._now_provider = now_provider or datetime.now
        self.response_parser = response_parser or PlanResponseParser()
        self.fallback_planner = fallback_planner or RulePlanner()
        self.last_plan_id: int | None = None
        self.last_fallback_used = False

    def generate_daily_plan(self) -> list[PlanItem]:
        context = self.context_service.build_context()
        raw_response = self.provider.generate_plan(context)
        plan = self.response_parser.parse(
            raw_response,
            fallback=lambda: self.fallback_planner.generate_plan(context),
        )
        self.last_fallback_used = bool(
            self.response_parser.used_fallback
            or getattr(self.provider, "fallback_used", False)
        )
        now = self._now_provider()
        content = self._serialize_content(plan)
        source = (
            "rule"
            if self.response_parser.used_fallback
            else getattr(
                self.provider,
                "last_source",
                getattr(self.provider, "source", "ai"),
            )
        )
        with self.tasks.database.transaction() as connection:
            cursor = connection.execute(
                """
                INSERT INTO daily_plans
                    (date, content, source, created_time, accepted)
                VALUES (?, ?, ?, ?, 0)
                """,
                (
                    now.date().isoformat(),
                    content,
                    source,
                    now.isoformat(timespec="seconds"),
                ),
            )
        self.last_plan_id = cursor.lastrowid
        return plan

    def accept_plan(
        self,
        plan: Iterable[PlanItem],
        plan_date: date | None = None,
        plan_id: int | None = None,
    ) -> list[Task]:
        final_plan = self.response_parser.validate(list(plan))
        target_date = plan_date or self._now_provider().date()
        created: list[Task] = []
        for item in final_plan:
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

        history_id = plan_id if plan_id is not None else self.last_plan_id
        if history_id is not None:
            history = self.get_plan(history_id)
            content = json.loads(history.content)
            content["final"] = [item.as_dict() for item in final_plan]
            with self.tasks.database.transaction() as connection:
                connection.execute(
                    """
                    UPDATE daily_plans SET content = ?, accepted = 1 WHERE id = ?
                    """,
                    (json.dumps(content, ensure_ascii=False), history_id),
                )
        return created

    def get_plan(self, plan_id: int) -> DailyPlan:
        row = self.tasks.database.connect().execute(
            "SELECT * FROM daily_plans WHERE id = ?", (plan_id,)
        ).fetchone()
        if row is None:
            raise LookupError(f"Daily plan {plan_id} does not exist")
        return DailyPlan.from_row(row)

    def list_plan_history(self, plan_date: date | None = None) -> list[DailyPlan]:
        query = "SELECT * FROM daily_plans"
        parameters: tuple[object, ...] = ()
        if plan_date is not None:
            query += " WHERE date = ?"
            parameters = (plan_date.isoformat(),)
        query += " ORDER BY created_time DESC, id DESC"
        rows = self.tasks.database.connect().execute(query, parameters).fetchall()
        return [DailyPlan.from_row(row) for row in rows]

    @staticmethod
    def _serialize_content(plan: list[PlanItem]) -> str:
        return json.dumps(
            {"generated": [item.as_dict() for item in plan], "final": None},
            ensure_ascii=False,
        )
