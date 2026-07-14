from datetime import datetime, timedelta

import pytest

from database.db import DatabaseManager
from services.ai.mock_provider import MockAIProvider
from services.ai.provider import PlanItem
from services.learning_context_service import LearningContextService
from services.planner_service import PlannerService
from services.rule_planner import RulePlanner
from services.statistics_service import StatisticsService
from services.study_service import StudyService
from services.task_service import TaskService
from services.vocabulary_service import VocabularyService


NOW = datetime(2026, 7, 14, 12, 0)


@pytest.fixture
def planner_context(tmp_path):
    database = DatabaseManager(tmp_path / "planner.db")
    database.initialize()
    study = StudyService(database)
    vocabulary = VocabularyService(database)
    tasks = TaskService(database, now_provider=lambda: NOW)
    statistics = StatisticsService(database, now_provider=lambda: NOW)
    context_service = LearningContextService(
        study,
        vocabulary,
        tasks,
        statistics,
        now_provider=lambda: NOW,
    )
    provider = MockAIProvider()
    planner = PlannerService(
        context_service, provider, tasks, now_provider=lambda: NOW
    )
    yield database, study, vocabulary, tasks, context_service, provider, planner
    database.close()


def test_learning_context_aggregates_local_data(planner_context) -> None:
    database, study, vocabulary, tasks, context_service, _, _ = planner_context
    study.create_user("Yuting", 2, start_date=NOW.date())
    study.create_goal("Build QRT-DETR", priority=3)
    vocabulary.create_word(
        word="quantization",
        meaning="量化",
        language="English",
        created_at=NOW - timedelta(days=1),
    )
    vocabulary.create_word(
        word="aprender",
        meaning="to learn",
        language="Spanish",
        created_at=NOW + timedelta(days=1),
    )
    tasks.create_task("Run experiment", subject="AI", duration_minutes=45)
    material_id = database.connect().execute(
        """
        INSERT INTO study_materials
            (title, source_path, file_type, content, imported_at)
        VALUES ('Paper', 'paper.txt', 'TXT', 'content', ?)
        """,
        (NOW.isoformat(timespec="seconds"),),
    ).lastrowid
    database.connect().execute(
        """
        INSERT INTO study_sessions
            (material_id, start_time, end_time, duration_seconds)
        VALUES (?, ?, ?, 5400)
        """,
        (
            material_id,
            (NOW - timedelta(days=1)).isoformat(timespec="seconds"),
            (NOW - timedelta(days=1) + timedelta(minutes=90)).isoformat(
                timespec="seconds"
            ),
        ),
    )
    database.connect().commit()

    context = context_service.build_context()

    assert context.user == "Yuting"
    assert context.daily_hours == 2
    assert len(context.goals) == 1
    assert len(context.pending_tasks) == 1
    assert context.vocabulary_review_count == 1
    assert context.english_words == 1
    assert context.spanish_words == 1
    assert context.recent_study_hours == 1.5


def test_rule_planner_prioritizes_reviews_and_pending_tasks(planner_context) -> None:
    _, study, vocabulary, tasks, context_service, _, _ = planner_context
    study.create_user("Planner", 2, start_date=NOW.date())
    vocabulary.create_word(
        word="review", meaning="复习", language="English", created_at=NOW
    )
    tasks.create_task(
        "RT-DETR experiment",
        subject="AI",
        duration_minutes=40,
        priority=3,
    )

    plan = RulePlanner().generate_plan(context_service.build_context())

    assert plan[0].title == "Review English Vocabulary"
    assert plan[0].priority == "high"
    assert plan[1].title == "RT-DETR experiment"
    assert plan[1].priority == "high"
    assert sum(item.duration_minutes for item in plan) == 120
    assert {item.subject for item in plan}.issuperset({"AI", "English"})


def test_mock_provider_delegates_to_rule_planner(planner_context) -> None:
    _, _, _, _, context_service, provider, _ = planner_context

    plan = provider.generate_plan(context_service.build_context())

    assert plan
    assert all(isinstance(item, PlanItem) for item in plan)


def test_accept_plan_creates_tasks(planner_context) -> None:
    _, _, _, tasks, _, _, planner = planner_context
    plan = [
        PlanItem("English shadowing", "English", 30, "high"),
        PlanItem("Spanish practice", "Spanish", 20, "medium"),
    ]

    created = planner.accept_plan(plan)

    assert len(created) == 2
    assert [task.status for task in created] == ["pending", "pending"]
    assert [task.priority for task in created] == [3, 2]
    assert [task.date for task in tasks.get_today_tasks()] == [
        NOW.date(),
        NOW.date(),
    ]


def test_empty_database_generates_safe_plan(planner_context) -> None:
    _, _, _, _, context_service, _, planner = planner_context

    context = context_service.build_context()
    plan = planner.generate_daily_plan()

    assert context.user is None
    assert context.daily_hours == 1.0
    assert context.goals == []
    assert context.pending_tasks == []
    assert context.vocabulary_review_count == 0
    assert sum(item.duration_minutes for item in plan) == 60
    assert {item.subject: item.duration_minutes for item in plan} == {
        "AI": 30,
        "English": 15,
        "Spanish": 9,
        "Other": 6,
    }


def test_invalid_plan_priority_is_rejected(planner_context) -> None:
    _, _, _, _, _, _, planner = planner_context

    with pytest.raises(ValueError):
        planner.accept_plan([PlanItem("Bad", "Other", 10, "urgent")])
