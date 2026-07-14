"""Validate provider responses and fall back to a safe local plan."""

from __future__ import annotations

import json
from collections.abc import Callable
from typing import Any

from services.ai.provider import PlanItem


class PlanResponseParser:
    SUBJECTS = ("AI", "English", "Spanish", "Other")
    PRIORITIES = ("low", "medium", "high")

    def __init__(self) -> None:
        self.used_fallback = False

    def parse(
        self,
        response: Any,
        fallback: Callable[[], list[PlanItem]],
    ) -> list[PlanItem]:
        self.used_fallback = False
        try:
            return self.validate(response)
        except (KeyError, TypeError, ValueError, json.JSONDecodeError):
            self.used_fallback = True
            return fallback()

    def validate(self, response: Any) -> list[PlanItem]:
        payload = json.loads(response) if isinstance(response, str) else response
        if isinstance(payload, dict):
            payload = payload.get("plan")
        if not isinstance(payload, list):
            raise ValueError("Plan response must be a list")
        items = [self._parse_item(item) for item in payload]
        if not items:
            raise ValueError("Plan response cannot be empty")
        return items

    def _parse_item(self, item: Any) -> PlanItem:
        if isinstance(item, PlanItem):
            candidate = item
        elif isinstance(item, dict):
            candidate = PlanItem(
                title=str(item["title"]).strip(),
                subject=str(item["subject"]),
                duration_minutes=int(item["duration_minutes"]),
                priority=str(item.get("priority", "medium")).lower(),
                description=str(item.get("description", "")).strip(),
            )
        else:
            raise TypeError("Plan item must be an object")
        if not candidate.title:
            raise ValueError("Plan title is required")
        if candidate.subject not in self.SUBJECTS:
            raise ValueError("Invalid plan subject")
        if candidate.duration_minutes <= 0:
            raise ValueError("Plan duration must be positive")
        if candidate.priority.lower() not in self.PRIORITIES:
            raise ValueError("Invalid plan priority")
        return PlanItem(
            candidate.title,
            candidate.subject,
            candidate.duration_minutes,
            candidate.priority.lower(),
            candidate.description,
        )
