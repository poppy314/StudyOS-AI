import os
from datetime import datetime

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pytest

from config.qt_runtime import prepare_qt_runtime

prepare_qt_runtime()

from PyQt6.QtWidgets import QApplication

from database.db import DatabaseManager
from services.growth_service import GrowthLevel
from services.statistics_service import RecentActivity
from services.task_service import TaskService
from ui.components.activity_list import ActivityList
from ui.components.growth_badge import GrowthBadge
from ui.components.progress_card import ProgressCard
from ui.components.task_list import TaskList


NOW = datetime(2026, 7, 13, 9, 30)


@pytest.fixture(scope="module")
def qapp():
    app = QApplication.instance() or QApplication([])
    yield app


def test_progress_card_renders_values(qapp) -> None:
    card = ProgressCard()
    card.set_data(120, 35, 65)

    assert card.values["study"].text() == "120 min"
    assert card.values["reviews"].text() == "35"
    assert card.values["goals"].text() == "65%"


def test_growth_badge_renders_level(qapp) -> None:
    badge = GrowthBadge()
    badge.set_growth(GrowthLevel(3, "Explorer", 450, 50, 600))

    assert badge.level_label.text() == "Lv3 Explorer"
    assert badge.xp_label.text() == "450 XP"
    assert badge.progress.value() == 50


def test_activity_list_renders_recent_items(qapp) -> None:
    activity_list = ActivityList()
    activity_list.set_activities(
        [RecentActivity(NOW, "Study Room", "Paper", "45 min")]
    )

    assert activity_list.item_count() == 1


def test_task_list_emits_completion(qapp, tmp_path) -> None:
    database = DatabaseManager(tmp_path / "task-component.db")
    database.initialize()
    service = TaskService(database, now_provider=lambda: NOW)
    task = service.create_task("Spanish vocabulary", subject="Spanish")
    task_list = TaskList()
    completed_ids = []
    task_list.task_completed.connect(completed_ids.append)
    task_list.set_tasks([task])

    task_list.checkboxes[task.id].setChecked(True)

    assert completed_ids == [task.id]
    database.close()
