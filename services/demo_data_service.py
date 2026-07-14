"""Create a deterministic local dataset for release demonstrations."""

from __future__ import annotations

from datetime import datetime, timedelta

from database.db import DatabaseManager
from services.study_service import StudyService
from services.task_service import TaskService
from services.vocabulary_service import VocabularyService


class DemoDataService:
    def __init__(self, database: DatabaseManager, study: StudyService,
                 vocabulary: VocabularyService, tasks: TaskService) -> None:
        self.database = database
        self.study = study
        self.vocabulary = vocabulary
        self.tasks = tasks

    def load_demo_data(self) -> dict[str, int]:
        if self._has_learning_data():
            raise ValueError("Demo data can only be added before learning data exists")
        now = datetime.now().replace(hour=12, minute=0, second=0, microsecond=0)
        if self.study.get_user() is None:
            self.study.create_user(
                "Demo Learner", 2.5, english_level="Intermediate",
                spanish_level="Beginner", primary_focus="AI Development",
            )
        goals = (
            ("Build an AI portfolio", 65, 3),
            ("Speak English confidently", 40, 2),
            ("Complete Spanish A1", 25, 2),
        )
        for title, progress, priority in goals:
            self.study.create_goal(title, progress=progress, priority=priority)
        for word, meaning, language in (
            ("attention", "注意力机制", "English"),
            ("quantization", "量化", "English"),
            ("aprender", "学习", "Spanish"),
            ("objetivo", "目标", "Spanish"),
        ):
            self.vocabulary.create_word(
                word=word, meaning=meaning, language=language, created_at=now
            )
        first = self.tasks.create_task("Review RT-DETR notes", subject="AI", duration_minutes=45, priority=3, xp_reward=20)
        self.tasks.complete_task(first.id, "Reviewed model architecture and loss functions")
        self.tasks.create_task("English shadowing", subject="English", duration_minutes=25)
        self.tasks.create_task("Spanish vocabulary", subject="Spanish", duration_minutes=20)
        with self.database.transaction() as connection:
            material_id = connection.execute(
                """
                INSERT INTO study_materials
                    (title, source_path, file_type, content, imported_at)
                VALUES (?, ?, 'Markdown', ?, ?)
                """,
                ("RT-DETR Demo Notes", "demo://rt-detr-notes.md",
                 "# RT-DETR\nReal-time detection transformer study notes.",
                 now.isoformat(timespec="seconds")),
            ).lastrowid
            for days_ago, minutes in ((0, 45), (1, 35), (2, 50)):
                start = now - timedelta(days=days_ago, minutes=minutes)
                end = start + timedelta(minutes=minutes)
                connection.execute(
                    """
                    INSERT INTO study_sessions
                        (material_id, start_time, end_time, duration_seconds)
                    VALUES (?, ?, ?, ?)
                    """,
                    (material_id, start.isoformat(timespec="seconds"),
                     end.isoformat(timespec="seconds"), minutes * 60),
                )
        return {"goals": 3, "words": 4, "tasks": 3, "sessions": 3}

    def _has_learning_data(self) -> bool:
        connection = self.database.connect()
        return any(
            connection.execute(f"SELECT EXISTS(SELECT 1 FROM {table})").fetchone()[0]
            for table in ("goals", "vocabulary_words", "study_materials", "tasks", "daily_plans")
        )
