from datetime import date, datetime, timedelta

import pytest

from database.db import DatabaseManager
from services.task_service import TaskService


NOW = datetime(2026, 7, 13, 9, 30)


@pytest.fixture
def task_context(tmp_path):
    database = DatabaseManager(tmp_path / "tasks.db")
    database.initialize()
    service = TaskService(database, now_provider=lambda: NOW)
    yield service, database
    database.close()


def test_create_task(task_context) -> None:
    service, _ = task_context
    task = service.create_task(
        "Read RT-DETR paper", "Section 3", "AI", duration_minutes=45,
        priority=3, xp_reward=20,
    )

    assert task.title == "Read RT-DETR paper"
    assert task.subject == "AI"
    assert task.date == NOW.date()
    assert task.status == "pending"
    assert task.xp_reward == 20


def test_complete_task(task_context) -> None:
    service, _ = task_context
    task = service.create_task("English shadowing", subject="English")

    completed = service.complete_task(task.id)

    assert completed.status == "completed"
    assert service.get_completed_tasks_count() == 1


def test_today_tasks_exclude_other_dates(task_context) -> None:
    service, _ = task_context
    today = service.create_task("Today", subject="Spanish")
    service.create_task(
        "Tomorrow", task_date=NOW.date() + timedelta(days=1)
    )

    assert service.get_today_tasks() == [today]


def test_today_tasks_prioritize_pending_and_priority(task_context) -> None:
    service, _ = task_context
    low = service.create_task("Low", priority=1)
    high = service.create_task("High", priority=3)
    service.complete_task(high.id)

    tasks = service.get_today_tasks(date(2026, 7, 13))

    assert [task.id for task in tasks] == [low.id, high.id]


def test_completed_task_xp_is_summed(task_context) -> None:
    service, _ = task_context
    first = service.create_task("First", xp_reward=8)
    service.create_task("Pending", xp_reward=100)
    third = service.create_task("Third", xp_reward=12)
    service.complete_task(first.id)
    service.complete_task(third.id)

    assert service.get_completed_task_xp() == 20


@pytest.mark.parametrize(
    "changes",
    (
        {"title": ""},
        {"subject": "Math"},
        {"duration_minutes": 0},
        {"priority": 4},
        {"xp_reward": -1},
    ),
)
def test_invalid_task_is_rejected(task_context, changes) -> None:
    service, _ = task_context
    values = {
        "title": "Valid",
        "subject": "Other",
        "duration_minutes": 30,
        "priority": 2,
        "xp_reward": 10,
    }
    values.update(changes)

    with pytest.raises(ValueError):
        service.create_task(**values)


def test_missing_task_cannot_be_completed(task_context) -> None:
    service, _ = task_context

    with pytest.raises(LookupError):
        service.complete_task(999)
