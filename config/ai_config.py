"""Environment-backed AI provider configuration."""

from __future__ import annotations

import os
from dataclasses import dataclass
from typing import Mapping

DEFAULT_MODEL = "gpt-5.4-mini"
DEFAULT_TIMEOUT = 20.0
DEFAULT_MAX_RETRIES = 2


@dataclass(frozen=True, slots=True)
class AIConfig:
    """Validated runtime settings for optional AI providers."""

    provider: str = "mock"
    model: str = DEFAULT_MODEL
    api_key: str | None = None
    timeout: float = DEFAULT_TIMEOUT
    max_retries: int = DEFAULT_MAX_RETRIES

    @classmethod
    def from_env(
        cls,
        environment: Mapping[str, str] | None = None,
        default_provider: str = "mock",
    ) -> "AIConfig":
        values = environment if environment is not None else os.environ
        provider = values.get("STUDYOS_AI_PROVIDER", default_provider).strip().lower()
        if provider not in ("mock", "openai"):
            provider = "mock"
        model = values.get("STUDYOS_AI_MODEL", DEFAULT_MODEL).strip() or DEFAULT_MODEL
        api_key = values.get("STUDYOS_AI_API_KEY", "").strip() or None
        timeout = cls._positive_float(
            values.get("STUDYOS_AI_TIMEOUT"), DEFAULT_TIMEOUT
        )
        max_retries = cls._nonnegative_int(
            values.get("STUDYOS_AI_MAX_RETRIES"), DEFAULT_MAX_RETRIES
        )
        return cls(provider, model, api_key, timeout, max_retries)

    @staticmethod
    def _positive_float(value: str | None, default: float) -> float:
        try:
            parsed = float(value) if value is not None else default
        except ValueError:
            return default
        return parsed if parsed > 0 else default

    @staticmethod
    def _nonnegative_int(value: str | None, default: int) -> int:
        try:
            parsed = int(value) if value is not None else default
        except ValueError:
            return default
        return parsed if parsed >= 0 else default
