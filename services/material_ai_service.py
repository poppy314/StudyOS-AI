"""Material intelligence orchestration and recommended-task creation."""

from __future__ import annotations

import re
from collections import Counter

from database.models import Task
from services.ai.provider import AIProvider, MaterialInsight, PlanItem
from services.ai.response_parser import PlanResponseParser
from services.study_room_service import StudyRoomService
from services.task_service import TaskService


class MaterialAIService:
    """Analyze study materials without coupling Study Room to an AI vendor."""

    PRIORITIES = {"low": 1, "medium": 2, "high": 3}

    def __init__(
        self,
        study_room_service: StudyRoomService,
        provider: AIProvider,
        task_service: TaskService,
        response_parser: PlanResponseParser | None = None,
    ) -> None:
        self.study_room = study_room_service
        self.provider = provider
        self.tasks = task_service
        self.response_parser = response_parser or PlanResponseParser()
        self.last_fallback_used = False

    def analyze_material(self, material_id: int) -> MaterialInsight:
        material = self.study_room.get_material(material_id)
        fallback = lambda: self._local_insight(material.title, material.content)
        try:
            response = self.provider.analyze_material(material.content)
        except Exception:
            self.last_fallback_used = True
            return fallback()
        result = self.response_parser.parse_material_analysis(response, fallback)
        self.last_fallback_used = bool(
            getattr(self.response_parser, "used_fallback", False)
            or getattr(self.provider, "fallback_used", False)
        )
        return result

    def create_recommended_tasks(
        self,
        insight: MaterialInsight,
        material_id: int,
    ) -> list[Task]:
        material = self.study_room.get_material(material_id)
        created: list[Task] = []
        for item in insight.recommended_tasks:
            created.append(
                self.tasks.create_task(
                    title=item.title,
                    description=(
                        f"Material: {material.title}. {item.description}"
                    ).strip(),
                    subject=item.subject,
                    duration_minutes=item.duration_minutes,
                    priority=self.PRIORITIES[item.priority],
                    xp_reward=max(5, item.duration_minutes // 10),
                )
            )
        return created

    @staticmethod
    def _local_insight(title: str, content: str) -> MaterialInsight:
        clean = " ".join(content.split())
        summary = clean[:280] or "No material content was available."
        words = re.findall(r"[A-Za-zÀ-ÿ]{4,}", clean.lower())
        keywords = [word for word, _ in Counter(words).most_common(5)] or [
            "learning"
        ]
        difficulty = (
            "Beginner" if len(clean) < 1_000 else
            "Intermediate" if len(clean) < 5_000 else "Advanced"
        )
        return MaterialInsight(
            title=title,
            summary=summary,
            keywords=keywords,
            difficulty=difficulty,
            learning_steps=[
                "Read the material once for structure.",
                "Review the key concepts and examples.",
                "Summarize the material in your own words.",
            ],
            recommended_tasks=[
                PlanItem(
                    title=f"Review {title}",
                    subject="Other",
                    duration_minutes=30,
                    priority="medium",
                    description="Review the material and write a short summary.",
                )
            ],
        )
