"""Create the configured provider without exposing credentials to callers."""

from __future__ import annotations

import logging
from typing import Any

from config.ai_config import AIConfig
from services.ai.mock_provider import MockAIProvider
from services.ai.openai_provider import OpenAIProvider
from services.ai.prompt_builder import PromptBuilder
from services.ai.provider import AIProvider
from services.ai.resilient_provider import ResilientAIProvider


logger = logging.getLogger(__name__)


def create_ai_provider(
    config: AIConfig,
    prompt_builder: PromptBuilder | None = None,
    client: Any | None = None,
) -> AIProvider:
    fallback = MockAIProvider()
    if config.provider != "openai":
        return fallback
    if not config.api_key and client is None:
        logger.info("OpenAI API key is not configured; using MockAIProvider")
        return fallback
    try:
        primary = OpenAIProvider(config, prompt_builder, client)
    except Exception as error:
        logger.warning(
            "OpenAI provider initialization failed; using MockAIProvider (%s)",
            type(error).__name__,
        )
        return fallback
    return ResilientAIProvider(primary, fallback)
