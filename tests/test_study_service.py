from datetime import date

import pytest

from database.db import DatabaseManager
from services.study_service import DEFAULT_GOAL_TITLES, StudyService


@pytest.fixture
def study_service(tmp_path):
    database = DatabaseManager(tmp_path / "study-service.db")
    database.initialize()
    service = StudyService(database)
    yield service
    database.close()


def test_user_creation(study_service: StudyService) -> None:
    profile = study_service.create_user(
        name="Alex",
        daily_hours=2.5,
        start_date=date(2026, 7, 13),
    )

    assert profile.name == "Alex"
    assert profile.daily_hours == 2.5
    assert profile.start_date == date(2026, 7, 13)


def test_goal_save(study_service: StudyService) -> None:
    goal = study_service.create_goal(
        title="Build StudyOS",
        description="Complete the first usable dashboard",
        target_date=date(2026, 8, 31),
        progress=25,
        priority=3,
    )

    stored_goal = study_service.get_goal(goal.id)
    assert stored_goal.title == "Build StudyOS"
    assert stored_goal.description == "Complete the first usable dashboard"
    assert stored_goal.target_date == date(2026, 8, 31)
    assert stored_goal.progress == 25
    assert stored_goal.priority == 3


def test_profile_and_goal_data_read(study_service: StudyService) -> None:
    study_service.initialize_user("Taylor", 3, DEFAULT_GOAL_TITLES)

    profile = study_service.get_user()
    goals = study_service.list_goals()

    assert profile is not None
    assert profile.name == "Taylor"
    assert [goal.title for goal in goals] == list(DEFAULT_GOAL_TITLES)
