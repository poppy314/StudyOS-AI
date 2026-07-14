"""Runtime fallback wrapper for unreliable external providers."""

from __future__ import annotations

import logging
from typing import Any

from services.ai.provider import AIProvider
from services.learning_context_service import LearningContext


logger = logging.getLogger(__name__)


class ResilientAIProvider(AIProvider):
    """Use a local provider whenever the primary provider raises an error."""

    source = "ai"

    def __init__(self, primary: AIProvider, fallback: AIProvider) -> None:
        self.primary = primary
        self.fallback = fallback
        self.last_source = primary.source
        self.fallback_used = False

    def generate_plan(self, context: LearningContext) -> Any:
        return self._call("generate_plan", context)

    def analyze_material(self, text: str) -> Any:
        return self._call("analyze_material", text)

    def _call(self, method_name: str, argument: Any) -> Any:
        try:
            result = getattr(self.primary, method_name)(argument)
            self.last_source = self.primary.source
            self.fallback_used = False
            return result
        except Exception as error:
            logger.warning(
                "AI provider failed; using local fallback (%s)",
                type(error).__name__,
            )
            self.last_source = self.fallback.source
            self.fallback_used = True
            return getattr(self.fallback, method_name)(argument)
