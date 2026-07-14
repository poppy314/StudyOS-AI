from config.settings import PROJECT_ROOT, settings
from database.db import DatabaseManager
from services.settings_service import SettingsService
from services.study_service import StudyService


def test_runtime_paths_are_inside_project_root() -> None:
    assert settings.database_path.parent == PROJECT_ROOT
    assert settings.log_directory.parent == PROJECT_ROOT


def test_application_identity() -> None:
    assert settings.app_name == "StudyOS AI"
    assert settings.app_subtitle == "Personal Learning Operating System"
    assert settings.app_version == "1.0.0"


def test_personal_settings_save_profile_and_preferences(tmp_path) -> None:
    database = DatabaseManager(tmp_path / "settings.db"); database.initialize()
    study = StudyService(database); study.create_user("Yuting", 2)
    service = SettingsService(database, study, environment={})
    saved = service.save_settings(name="Yu", daily_hours=3.5,
        english_level="Advanced", spanish_level="Intermediate",
        primary_focus="Language Learning", learning_style="Practice",
        default_language="Spanish", ai_provider="openai")
    assert saved.profile.name == "Yu"
    assert saved.profile.daily_hours == 3.5
    assert saved.default_language == "Spanish"
    assert saved.ai_provider == "openai"
    database.close()


def test_settings_only_report_api_key_status(tmp_path) -> None:
    database = DatabaseManager(tmp_path / "key.db"); database.initialize()
    study = StudyService(database); study.create_user("User", 1)
    service = SettingsService(database, study, environment={"STUDYOS_AI_API_KEY": "secret"})
    assert service.get_settings().api_key_configured is True
    assert service.get_value("api_key", "missing") == "missing"
    database.close()


def test_invalid_personal_setting_is_rejected(tmp_path) -> None:
    database = DatabaseManager(tmp_path / "invalid.db"); database.initialize()
    study = StudyService(database); study.create_user("User", 1)
    service = SettingsService(database, study, environment={})
    try:
        service.save_settings(name="User", daily_hours=1, english_level="Beginner",
            spanish_level="Beginner", primary_focus="AI Development",
            learning_style="Balanced", default_language="French", ai_provider="mock")
    except ValueError as error:
        assert "Default language" in str(error)
    else:
        raise AssertionError("invalid language was accepted")
    database.close()
