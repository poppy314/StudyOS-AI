import os
from datetime import datetime

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pytest

from config.qt_runtime import prepare_qt_runtime

prepare_qt_runtime()

from PyQt6.QtWidgets import QApplication

from database.db import DatabaseManager
from services.task_service import TaskService
from ui.tasks_page import TasksPage


NOW = datetime(2026, 7, 14, 10, 0)


@pytest.fixture(scope="module")
def qapp():
    app = QApplication.instance() or QApplication([])
    yield app


@pytest.fixture
def task_context(tmp_path):
    database = DatabaseManager(tmp_path / "tasks-page.db")
    database.initialize()
    service = TaskService(database, now_provider=lambda: NOW)
    yield service, database
    database.close()


def test_task_editing(task_context) -> None:
    service, _ = task_context
    task = service.create_task("Draft", subject="Other", duration_minutes=20)

    updated = service.update_task(
        task.id,
        title="Read Transformer section",
        description="Focus on attention",
        subject="AI",
        duration_minutes=50,
        priority=3,
    )

    assert updated.title == "Read Transformer section"
    assert updated.description == "Focus on attention"
    assert updated.subject == "AI"
    assert updated.duration_minutes == 50
    assert updated.priority == 3


def test_task_completion_feedback_is_saved(task_context) -> None:
    service, _ = task_context
    task = service.create_task("Read paper", subject="AI")

    completed = service.complete_task(
        task.id, "Finished, but the Transformer section is unclear"
    )

    assert completed.status == "completed"
    assert completed.completion_note == (
        "Finished, but the Transformer section is unclear"
    )
    assert completed.completed_time == NOW


def test_tasks_page_filters_status(qapp, task_context) -> None:
    service, _ = task_context
    pending = service.create_task("Pending task")
    completed = service.create_task("Completed task")
    service.complete_task(completed.id, "Done")
    page = TasksPage(service)

    assert page.table.rowCount() == 2
    page.status_filter.setCurrentText("pending")

    assert page.table.rowCount() == 1
    assert page.table.item(0, 1).text() == pending.title


def test_task_deletion(task_context) -> None:
    service, _ = task_context
    task = service.create_task("Temporary")

    service.delete_task(task.id)

    with pytest.raises(LookupError):
        service.get_task(task.id)
