"""OpenAI Responses API implementation of the AI provider contract."""

from __future__ import annotations

from typing import Any

from openai import OpenAI
from pydantic import BaseModel, ConfigDict, Field

from config.ai_config import AIConfig
from services.ai.prompt_builder import PromptBuilder
from services.ai.provider import AIProvider
from services.learning_context_service import LearningContext


class _PlanItemResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    title: str
    subject: str
    duration_minutes: int = Field(gt=0)
    priority: str
    description: str = ""


class _PlanResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    plan: list[_PlanItemResponse]


class _MaterialResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    title: str
    summary: str
    keywords: list[str]
    difficulty: str
    learning_steps: list[str]
    recommended_tasks: list[_PlanItemResponse]


class OpenAIProvider(AIProvider):
    """Generate structured responses through the official synchronous SDK."""

    source = "ai"

    def __init__(
        self,
        config: AIConfig,
        prompt_builder: PromptBuilder | None = None,
        client: Any | None = None,
    ) -> None:
        if client is None and not config.api_key:
            raise ValueError("An API key is required for OpenAIProvider")
        self.config = config
        self.prompt_builder = prompt_builder or PromptBuilder()
        self.client = client or OpenAI(
            api_key=config.api_key,
            timeout=config.timeout,
            max_retries=config.max_retries,
        )

    def generate_plan(self, context: LearningContext) -> Any:
        response = self.client.responses.parse(
            model=self.config.model,
            input=self.prompt_builder.build_planner_prompt(context),
            text_format=_PlanResponse,
        )
        return self._extract_response(response)

    def analyze_material(self, text: str) -> Any:
        response = self.client.responses.parse(
            model=self.config.model,
            input=self.prompt_builder.build_material_analysis_prompt(text),
            text_format=_MaterialResponse,
        )
        return self._extract_response(response)

    @staticmethod
    def _extract_response(response: Any) -> Any:
        parsed = getattr(response, "output_parsed", None)
        if parsed is not None:
            return parsed.model_dump() if hasattr(parsed, "model_dump") else parsed
        return getattr(response, "output_text", "")
