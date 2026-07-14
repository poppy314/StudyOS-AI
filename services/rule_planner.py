"""Deterministic offline daily learning planner."""

from __future__ import annotations

from services.ai.provider import PlanItem
from services.learning_context_service import LearningContext


class RulePlanner:
    """Generate useful plans without a network or language model."""

    SUBJECT_RATIOS = {
        "AI": 0.50,
        "English": 0.25,
        "Spanish": 0.15,
        "Other": 0.10,
    }
    DEFAULT_TITLES = {
        "AI": "AI Project Focus",
        "English": "English Practice",
        "Spanish": "Spanish Practice",
        "Other": "Learning Review",
    }

    def generate_plan(self, context: LearningContext) -> list[PlanItem]:
        budget = max(30, round(context.daily_hours * 60))
        plan: list[PlanItem] = []
        remaining = budget

        if context.vocabulary_review_count > 0 and remaining > 0:
            review_minutes = min(
                remaining,
                max(10, min(45, context.vocabulary_review_count * 2)),
            )
            language = "English" if context.english_words else "Spanish"
            plan.append(
                PlanItem(
                    title=f"Review {language} Vocabulary",
                    subject=language,
                    duration_minutes=review_minutes,
                    priority="high",
                    description=(
                        f"Review {context.vocabulary_review_count} due vocabulary cards"
                    ),
                )
            )
            remaining -= review_minutes

        for task in sorted(
            context.pending_tasks,
            key=lambda item: (-item.priority, item.date, item.id),
        ):
            if remaining <= 0:
                break
            duration = min(task.duration_minutes, remaining)
            plan.append(
                PlanItem(
                    title=task.title,
                    subject=task.subject,
                    duration_minutes=duration,
                    priority="high" if task.priority >= 2 else "medium",
                    description=task.description,
                )
            )
            remaining -= duration

        if remaining > 0:
            allocations = self._allocate_remaining(remaining)
            for subject, minutes in allocations.items():
                if minutes > 0:
                    plan.append(
                        PlanItem(
                            title=self.DEFAULT_TITLES[subject],
                            subject=subject,
                            duration_minutes=minutes,
                            priority="medium",
                        )
                    )
        return plan

    def _allocate_remaining(self, minutes: int) -> dict[str, int]:
        subjects = list(self.SUBJECT_RATIOS)
        allocations = {
            subject: int(minutes * ratio)
            for subject, ratio in self.SUBJECT_RATIOS.items()
        }
        allocated = sum(allocations.values())
        for subject in subjects[: minutes - allocated]:
            allocations[subject] += 1
        return allocations
