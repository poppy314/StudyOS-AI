import os
from datetime import datetime

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pytest

from config.qt_runtime import prepare_qt_runtime

prepare_qt_runtime()

from PyQt6.QtWidgets import QApplication

from database.db import DatabaseManager
from services.statistics_service import StatisticsService
from ui.statistics_page import StatisticsPage


NOW = datetime(2026, 7, 15, 12, 0)


@pytest.fixture(scope="module")
def qapp():
    app = QApplication.instance() or QApplication([])
    yield app


def test_statistics_page_loads_data(qapp, tmp_path) -> None:
    database = DatabaseManager(tmp_path / "statistics-page.db")
    database.initialize()
    service = StatisticsService(database, now_provider=lambda: NOW)
    page = StatisticsPage(service)

    assert page.metric_values["study_time"].text() == "0 min"
    assert page.metric_values["vocabulary"].text() == "0"
    assert page.metric_values["reviews"].text() == "0"
    assert page.metric_values["goal_rate"].text() == "0%"
    assert len(page.study_chart.axes.lines[0].get_xdata()) == 7
    assert len(page.insights_chart.axes.flat) == 4

    page.deleteLater()
    database.close()


def test_statistics_page_switches_to_30_days(qapp, tmp_path) -> None:
    database = DatabaseManager(tmp_path / "statistics-range.db")
    database.initialize()
    service = StatisticsService(database, now_provider=lambda: NOW)
    page = StatisticsPage(service)

    page.range_selector.setCurrentIndex(1)

    assert page.range_selector.currentData() == 30
    assert len(page.study_chart.axes.lines[0].get_xdata()) == 30
    assert page.range_label.text() == "2026-06-16 — 2026-07-15"

    page.deleteLater()
    database.close()
