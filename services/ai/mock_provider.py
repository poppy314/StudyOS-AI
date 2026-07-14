"""Offline provider for deterministic planning and material analysis."""

import re
from collections import Counter

from services.ai.provider import AIProvider, PlanItem
from services.learning_context_service import LearningContext
from services.rule_planner import RulePlanner


class MockAIProvider(AIProvider):
    source = "rule"

    def __init__(self, planner: RulePlanner | None = None) -> None:
        self.planner = planner or RulePlanner()

    def generate_plan(self, context: LearningContext) -> list[PlanItem]:
        return self.planner.generate_plan(context)

    def analyze_material(self, text: str) -> dict[str, object]:
        clean = " ".join(text.split())
        title = clean[:60] or "Untitled Material"
        summary = clean[:280] or "No material content was available."
        words = re.findall(r"[A-Za-zÀ-ÿ]{4,}", clean.lower())
        keywords = [word for word, _ in Counter(words).most_common(5)]
        if not keywords:
            keywords = ["learning"]
        difficulty = (
            "Beginner" if len(clean) < 1_000 else
            "Intermediate" if len(clean) < 5_000 else "Advanced"
        )
        return {
            "title": title,
            "summary": summary,
            "keywords": keywords,
            "difficulty": difficulty,
            "learning_steps": [
                "Read the material once for structure.",
                "Review the key concepts and examples.",
                "Summarize the material in your own words.",
            ],
            "recommended_tasks": [
                PlanItem(
                    title="Study material review",
                    subject="Other",
                    duration_minutes=30,
                    priority="medium",
                    description="Review the material and write a short summary.",
                ).as_dict()
            ],
        }
