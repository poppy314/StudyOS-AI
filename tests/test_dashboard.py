import os
from datetime import date, datetime, timedelta

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pytest

from config.qt_runtime import prepare_qt_runtime

prepare_qt_runtime()

from PyQt6.QtWidgets import QApplication

from database.db import DatabaseManager
from services.growth_service import GrowthService
from services.statistics_service import StatisticsService, StudyTrendPoint
from services.study_service import StudyService
from services.task_service import TaskService
from ui.components.study_trend_chart import StudyTrendChart
from ui.dashboard_page import DashboardPage


NOW = datetime(2026, 7, 13, 12, 0)


@pytest.fixture(scope="module")
def qapp():
    app = QApplication.instance() or QApplication([])
    yield app


def test_dashboard_loads_statistics(qapp, tmp_path) -> None:
    database = DatabaseManager(tmp_path / "dashboard.db")
    database.initialize()
    study_service = StudyService(database)
    study_service.create_user("Dashboard User", 2, start_date=NOW.date())
    statistics = StatisticsService(database, now_provider=lambda: NOW)
    growth = GrowthService(statistics)
    task_service = TaskService(database, now_provider=lambda: NOW)

    connection = database.connect()
    material_id = connection.execute(
        """
        INSERT INTO study_materials
            (title, source_path, file_type, content, imported_at)
        VALUES ('Dashboard Notes', 'dashboard.txt', 'TXT', 'content', ?)
        """,
        (NOW.isoformat(timespec="seconds"),),
    ).lastrowid
    connection.execute(
        """
        INSERT INTO study_sessions
            (material_id, start_time, end_time, duration_seconds)
        VALUES (?, ?, ?, 7200)
        """,
        (
            material_id,
            NOW.replace(hour=9).isoformat(timespec="seconds"),
            NOW.replace(hour=11).isoformat(timespec="seconds"),
        ),
    )
    connection.executemany(
        """
        INSERT INTO vocabulary_words
            (word, meaning, language, review_count, interval,
             next_review, last_review)
        VALUES (?, 'meaning', ?, ?, 1, ?, ?)
        """,
        (
            (
                "english",
                "English",
                2,
                NOW.isoformat(timespec="seconds"),
                NOW.isoformat(timespec="seconds"),
            ),
            (
                "español",
                "Spanish",
                0,
                NOW.isoformat(timespec="seconds"),
                None,
            ),
        ),
    )
    connection.executemany(
        """
        INSERT INTO goals (title, description, progress, priority)
        VALUES (?, '', ?, 2)
        """,
        (("Done", 100), ("Building", 50)),
    )
    connection.commit()

    page = DashboardPage(
        study_service, growth, task_service, now_provider=lambda: NOW
    )

    assert page.greeting_label.text() == "Good Afternoon Dashboard User"
    assert page.metric_values["today_study"].text() == "120 min"
    assert page.metric_values["week_study"].text() == "120 min"
    assert page.metric_values["english_words"].text() == "1"
    assert page.metric_values["spanish_words"].text() == "1"
    assert page.metric_values["review_count"].text() == "2"
    assert page.metric_values["goal_rate"].text() == "75%"
    assert page.metric_values["streak"].text() == "1 day"
    assert page.level_label.text() == "Lv2 Learner"

    page.deleteLater()
    database.close()


def test_study_trend_chart_generation(qapp) -> None:
    points = [
        StudyTrendPoint(date(2026, 7, 11) + timedelta(days=index), seconds)
        for index, seconds in enumerate((0, 1800, 3600))
    ]
    chart = StudyTrendChart()
    chart.render(points)
    chart.draw()

    line = chart.axes.lines[0]
    assert list(line.get_ydata()) == [0, 30, 60]
    assert [tick.get_text() for tick in chart.axes.get_xticklabels()] == [
        "07-11",
        "07-12",
        "07-13",
    ]

    chart.deleteLater()
