"""Offline provider that delegates to the deterministic rule planner."""

from services.ai.provider import AIProvider, PlanItem
from services.learning_context_service import LearningContext
from services.rule_planner import RulePlanner


class MockAIProvider(AIProvider):
    source = "rule"

    def __init__(self, planner: RulePlanner | None = None) -> None:
        self.planner = planner or RulePlanner()

    def generate_plan(self, context: LearningContext) -> list[PlanItem]:
        return self.planner.generate_plan(context)
