from config.settings import PROJECT_ROOT, settings


def test_runtime_paths_are_inside_project_root() -> None:
    assert settings.database_path.parent == PROJECT_ROOT
    assert settings.log_directory.parent == PROJECT_ROOT


def test_application_identity() -> None:
    assert settings.app_name == "StudyOS AI"
    assert settings.app_subtitle == "Personal Learning Operating System"
