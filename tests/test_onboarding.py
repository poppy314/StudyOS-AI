import os
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pytest
from PyQt6.QtWidgets import QApplication

from database.db import DatabaseManager
from services.study_service import StudyService
from ui.onboarding_dialog import OnboardingDialog


@pytest.fixture(scope="module")
def qapp():
    yield QApplication.instance() or QApplication([])


def test_first_run_has_no_profile(tmp_path) -> None:
    database = DatabaseManager(tmp_path / "first.db"); database.initialize()
    assert StudyService(database).get_user() is None
    database.close()


def test_onboarding_saves_personalized_profile_and_goals(tmp_path, qapp) -> None:
    database = DatabaseManager(tmp_path / "onboarding.db"); database.initialize()
    service = StudyService(database); dialog = OnboardingDialog(service)
    dialog.name_input.setText("Yuting"); dialog.daily_hours_input.setValue(4)
    dialog.goals_input.setPlainText("Build detector\nSpeak English")
    dialog.english_level_input.setCurrentText("Advanced")
    dialog.spanish_level_input.setCurrentText("Intermediate")
    dialog.primary_focus_input.setCurrentText("Language Learning")
    dialog._save()
    profile = service.get_user()
    assert profile is not None and profile.english_level == "Advanced"
    assert profile.primary_focus == "Language Learning"
    assert [goal.title for goal in service.list_goals()] == ["Build detector", "Speak English"]
    database.close()


def test_learning_context_contains_profile_and_behavior(tmp_path) -> None:
    from services.learning_context_service import LearningContextService
    from services.statistics_service import StatisticsService
    from services.task_service import TaskService
    from services.vocabulary_service import VocabularyService
    database = DatabaseManager(tmp_path / "context.db"); database.initialize()
    study = StudyService(database); study.create_user("User", 2, primary_focus="AI Development", learning_style="Reading")
    tasks = TaskService(database); completed = tasks.create_task("Experiment", subject="AI"); tasks.complete_task(completed.id)
    context = LearningContextService(study, VocabularyService(database), tasks, StatisticsService(database)).build_context()
    assert context.user_profile is not None and context.user_profile.learning_style == "Reading"
    assert context.user_profile.preferred_subject == "AI"
    assert context.behavior is not None and context.behavior.most_completed_subject == "AI"
    database.close()


def test_schema_v6_profile_is_repeatably_migrated_to_v7(tmp_path) -> None:
    import sqlite3
    from database.models import CURRENT_SCHEMA_VERSION
    path = tmp_path / "legacy.db"
    connection = sqlite3.connect(path)
    connection.execute("CREATE TABLE user_profile (id INTEGER PRIMARY KEY, name TEXT NOT NULL, start_date TEXT NOT NULL, daily_hours REAL NOT NULL)")
    connection.execute("INSERT INTO user_profile VALUES (1, 'Legacy', '2026-01-01', 2)")
    connection.commit(); connection.close()
    database = DatabaseManager(path); database.initialize(); database.initialize()
    profile = StudyService(database).get_user()
    columns = {row["name"] for row in database.connect().execute("PRAGMA table_info(user_profile)")}
    assert CURRENT_SCHEMA_VERSION == 7 and {"english_level", "primary_focus", "learning_style"} <= columns
    assert profile is not None and profile.english_level == "Beginner"
    database.close()
