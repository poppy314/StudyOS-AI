"""Central persistence and presentation data for personal settings."""

from __future__ import annotations

import os
from collections.abc import Mapping
from dataclasses import dataclass

from database.db import DatabaseManager
from database.models import UserProfile
from services.study_service import StudyService


@dataclass(frozen=True, slots=True)
class PersonalSettings:
    profile: UserProfile
    default_language: str
    ai_provider: str
    api_key_configured: bool


class SettingsService:
    DEFAULT_LANGUAGE = "English"
    DEFAULT_PROVIDER = "mock"

    def __init__(
        self,
        database: DatabaseManager,
        study_service: StudyService,
        environment: Mapping[str, str] | None = None,
    ) -> None:
        self.database = database
        self.study = study_service
        self.environment = environment if environment is not None else os.environ

    def get_settings(self) -> PersonalSettings:
        profile = self.study.get_user()
        if profile is None:
            raise LookupError("User profile does not exist")
        return PersonalSettings(
            profile=profile,
            default_language=self.get_value(
                "default_language", self.DEFAULT_LANGUAGE
            ),
            ai_provider=self.get_value("ai_provider", self.DEFAULT_PROVIDER),
            api_key_configured=bool(
                self.environment.get("STUDYOS_AI_API_KEY", "").strip()
            ),
        )

    def save_settings(
        self,
        *,
        name: str,
        daily_hours: float,
        english_level: str,
        spanish_level: str,
        primary_focus: str,
        learning_style: str,
        default_language: str,
        ai_provider: str,
    ) -> PersonalSettings:
        if default_language not in ("English", "Spanish"):
            raise ValueError("Default language must be English or Spanish")
        if ai_provider not in ("mock", "openai"):
            raise ValueError("AI provider must be mock or openai")
        self.study.update_user_profile(
            name=name,
            daily_hours=daily_hours,
            english_level=english_level,
            spanish_level=spanish_level,
            primary_focus=primary_focus,
            learning_style=learning_style,
        )
        self.set_value("default_language", default_language)
        self.set_value("ai_provider", ai_provider)
        return self.get_settings()

    def get_value(self, key: str, default: str) -> str:
        row = self.database.connect().execute(
            "SELECT value FROM app_settings WHERE key = ?", (key,)
        ).fetchone()
        return row["value"] if row else default

    def set_value(self, key: str, value: str) -> None:
        with self.database.transaction() as connection:
            connection.execute(
                """
                INSERT INTO app_settings (key, value) VALUES (?, ?)
                ON CONFLICT(key) DO UPDATE SET value = excluded.value
                """,
                (key, value),
            )
