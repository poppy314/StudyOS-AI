"""Stable contract implemented by every future AI provider."""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import asdict, dataclass
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from services.learning_context_service import LearningContext


@dataclass(frozen=True, slots=True)
class PlanItem:
    """One provider-generated, task-ready learning activity."""

    title: str
    subject: str
    duration_minutes: int
    priority: str = "medium"
    description: str = ""

    def as_dict(self) -> dict[str, object]:
        return asdict(self)


@dataclass(frozen=True, slots=True)
class MaterialInsight:
    """Validated learning guidance extracted from a study material."""

    title: str
    summary: str
    keywords: list[str]
    difficulty: str
    learning_steps: list[str]
    recommended_tasks: list[PlanItem]

    def as_dict(self) -> dict[str, object]:
        return asdict(self)


class AIProvider(ABC):
    """The only supported entry point for generated learning plans."""

    source = "ai"

    @abstractmethod
    def generate_plan(self, context: "LearningContext") -> Any:
        """Return a structured daily plan for the supplied context."""

    def analyze_material(self, text: str) -> Any:
        """Return structured material analysis; providers may override this."""
        raise NotImplementedError("Material analysis is not supported")
