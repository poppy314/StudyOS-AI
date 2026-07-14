"""Central prompt construction for every AI-backed workflow."""

from __future__ import annotations

import json

from services.learning_context_service import LearningContext


class PromptBuilder:
    MATERIAL_CHAR_LIMIT = 20_000

    def build_planner_prompt(self, context: LearningContext) -> str:
        context_json = json.dumps(
            context.as_dict(), ensure_ascii=False, default=str, indent=2
        )
        return (
            "Create a practical daily learning plan from the context below. "
            "Return JSON only with a top-level 'plan' array. Each item must contain "
            "title, subject (AI, English, Spanish, or Other), duration_minutes as a "
            "positive integer, priority (low, medium, or high), and description.\n\n"
            "Adjust future plans according to user behavior. Respect the user's "
            "learning style, language levels, preferred subject and preferred "
            "learning time; reduce overload where completion is low.\n\n"
            f"Learning context:\n{context_json}"
        )

    def build_material_analysis_prompt(self, text: str) -> str:
        source = text.strip()
        truncated = len(source) > self.MATERIAL_CHAR_LIMIT
        excerpt = source[: self.MATERIAL_CHAR_LIMIT]
        return (
            "Analyze the study material and return JSON only. Required fields: "
            "title, summary, keywords (array of strings), difficulty (Beginner, "
            "Intermediate, or Advanced), learning_steps (array of strings), and "
            "recommended_tasks. Each recommended task must contain title, subject "
            "(AI, English, Spanish, or Other), duration_minutes, priority, and "
            "description.\n"
            f"Material truncated: {'yes' if truncated else 'no'}\n\n"
            f"Material:\n{excerpt}"
        )
