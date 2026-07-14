import pytest

from database.db import DatabaseManager
from services.demo_data_service import DemoDataService
from services.statistics_service import StatisticsService
from services.study_service import StudyService
from services.task_service import TaskService
from services.vocabulary_service import VocabularyService


def _demo_context(tmp_path):
    database = DatabaseManager(tmp_path / "demo.db")
    database.initialize()
    study = StudyService(database)
    vocabulary = VocabularyService(database)
    tasks = TaskService(database)
    return database, study, DemoDataService(database, study, vocabulary, tasks)


def test_demo_data_populates_release_workflow(tmp_path) -> None:
    database, study, demo = _demo_context(tmp_path)
    counts = demo.load_demo_data()
    statistics = StatisticsService(database)
    assert counts == {"goals": 3, "words": 4, "tasks": 3, "sessions": 3}
    assert study.get_user().name == "Demo Learner"
    assert statistics.get_total_words() == 4
    assert statistics.get_active_study_days() == 3
    database.close()


def test_demo_data_does_not_overwrite_existing_learning_data(tmp_path) -> None:
    database, study, demo = _demo_context(tmp_path)
    study.create_goal("Private goal")
    with pytest.raises(ValueError, match="before learning data exists"):
        demo.load_demo_data()
    assert [goal.title for goal in study.list_goals()] == ["Private goal"]
    database.close()
