import json
import sqlite3
from datetime import datetime, timedelta

import pytest

from database.db import DatabaseManager
from database.models import CURRENT_SCHEMA_VERSION
from services.ai.mock_provider import MockAIProvider
from services.ai.provider import AIProvider, PlanItem
from services.learning_context_service import LearningContextService
from services.planner_service import PlannerService
from services.statistics_service import StatisticsService
from services.study_service import StudyService
from services.task_service import TaskService
from services.vocabulary_service import VocabularyService


NOW = datetime(2026, 7, 14, 12, 0)


class InvalidProvider(AIProvider):
    source = "ai"

    def generate_plan(self, context):
        return '{"plan": [{"title": "Broken", "duration_minutes": -5}]}'


def _services(database: DatabaseManager, provider=None):
    study = StudyService(database)
    vocabulary = VocabularyService(database)
    tasks = TaskService(database, now_provider=lambda: NOW)
    statistics = StatisticsService(database, now_provider=lambda: NOW)
    context = LearningContextService(
        study, vocabulary, tasks, statistics, now_provider=lambda: NOW
    )
    planner = PlannerService(
        context,
        provider or MockAIProvider(),
        tasks,
        now_provider=lambda: NOW,
    )
    return study, vocabulary, tasks, statistics, context, planner


@pytest.fixture
def history_context(tmp_path):
    database = DatabaseManager(tmp_path / "history.db")
    database.initialize()
    yield database, _services(database)
    database.close()


def test_generated_plan_is_saved(history_context) -> None:
    _, (_, _, _, _, _, planner) = history_context

    generated = planner.generate_daily_plan()
    history = planner.list_plan_history()
    content = json.loads(history[0].content)

    assert len(history) == 1
    assert history[0].source == "rule"
    assert history[0].accepted is False
    assert content["generated"] == [item.as_dict() for item in generated]
    assert content["final"] is None


def test_accept_plan_creates_tasks_and_marks_history(history_context) -> None:
    _, (_, _, tasks, _, _, planner) = history_context
    generated = planner.generate_daily_plan()
    final = [
        PlanItem(
            generated[0].title,
            generated[0].subject,
            generated[0].duration_minutes + 10,
            generated[0].priority,
        )
    ]

    created = planner.accept_plan(final)
    history = planner.get_plan(planner.last_plan_id)
    content = json.loads(history.content)

    assert len(created) == 1
    assert len(tasks.get_today_tasks()) == 1
    assert history.accepted is True
    assert content["final"] == [final[0].as_dict()]


def test_context_includes_behavior_fields(history_context) -> None:
    database, (_, _, tasks, _, context_service, planner) = history_context
    overdue = tasks.create_task(
        "Late task", task_date=NOW.date() - timedelta(days=1), subject="AI"
    )
    completed = tasks.create_task("Done task", subject="English")
    tasks.complete_task(completed.id)
    plan = planner.generate_daily_plan()
    english = next(item for item in plan if item.subject == "English")
    adjusted = [
        item if item is not english else PlanItem(
            item.title, item.subject, item.duration_minutes + 5, item.priority
        )
        for item in plan
    ]
    planner.accept_plan(adjusted)
    material_id = database.connect().execute(
        """
        INSERT INTO study_materials
            (title, source_path, file_type, content, imported_at)
        VALUES ('Notes', 'notes.txt', 'TXT', 'content', ?)
        """,
        (NOW.isoformat(timespec="seconds"),),
    ).lastrowid
    database.connect().execute(
        """
        INSERT INTO study_sessions
            (material_id, start_time, end_time, duration_seconds)
        VALUES (?, ?, ?, 4200)
        """,
        (
            material_id,
            (NOW - timedelta(days=1)).isoformat(timespec="seconds"),
            (NOW - timedelta(days=1) + timedelta(minutes=70)).isoformat(
                timespec="seconds"
            ),
        ),
    )
    database.connect().commit()

    context = context_service.build_context()

    assert context.overdue_tasks_count >= 1
    assert context.completion_rate > 0
    assert context.average_daily_minutes == 10
    assert context.preferred_subject == "English"
    assert overdue.status == "pending"


def test_invalid_provider_response_falls_back(tmp_path) -> None:
    database = DatabaseManager(tmp_path / "fallback.db")
    database.initialize()
    *_, planner = _services(database, InvalidProvider())

    plan = planner.generate_daily_plan()
    history = planner.get_plan(planner.last_plan_id)

    assert plan
    assert all(item.duration_minutes > 0 for item in plan)
    assert history.source == "rule"
    database.close()


def test_version_five_database_migrates_repeatably(tmp_path) -> None:
    path = tmp_path / "migration.db"
    connection = sqlite3.connect(path)
    connection.execute(
        """
        CREATE TABLE tasks (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL, description TEXT NOT NULL DEFAULT '',
            subject TEXT NOT NULL, date TEXT NOT NULL,
            duration_minutes INTEGER NOT NULL, status TEXT NOT NULL,
            priority INTEGER NOT NULL, xp_reward INTEGER NOT NULL,
            created_time TEXT NOT NULL
        )
        """
    )
    connection.commit()
    connection.close()
    database = DatabaseManager(path)

    database.initialize()
    database.initialize()
    columns = {
        row["name"]
        for row in database.connect().execute("PRAGMA table_info(tasks)").fetchall()
    }
    version = database.connect().execute(
        "SELECT MAX(version) FROM schema_metadata"
    ).fetchone()[0]

    assert {"completion_note", "completed_time"}.issubset(columns)
    assert version == CURRENT_SCHEMA_VERSION == 7
    database.close()
