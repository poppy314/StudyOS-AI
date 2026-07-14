from pathlib import Path

from config.settings import PROJECT_ROOT, settings


def test_release_metadata_and_build_files() -> None:
    assert settings.app_version == "1.0.0"
    assert (PROJECT_ROOT / "StudyOS-AI.spec").is_file()
    assert (PROJECT_ROOT / "build_release.ps1").is_file()
    assert (PROJECT_ROOT / "RELEASE_CHECKLIST.md").is_file()


def test_open_source_governance_files_are_present() -> None:
    expected = (
        "LICENSE", "CONTRIBUTING.md", "CODE_OF_CONDUCT.md", "SECURITY.md",
        ".github/workflows/tests.yml",
        ".github/ISSUE_TEMPLATE/bug_report.yml",
        ".github/ISSUE_TEMPLATE/feature_request.yml",
        ".github/PULL_REQUEST_TEMPLATE.md",
    )
    assert all((PROJECT_ROOT / path).is_file() for path in expected)
    assert "Apache License" in (PROJECT_ROOT / "LICENSE").read_text(encoding="utf-8")


def test_pyinstaller_and_release_outputs_are_declared() -> None:
    requirements = (PROJECT_ROOT / "requirements.txt").read_text(encoding="utf-8")
    spec = (PROJECT_ROOT / "StudyOS-AI.spec").read_text(encoding="utf-8")
    gitignore = (PROJECT_ROOT / ".gitignore").read_text(encoding="utf-8")
    assert "pyinstaller>=6.0,<7.0" in requirements.lower()
    assert "name='StudyOS-AI'" in spec or 'name="StudyOS-AI"' in spec
    assert "console=False" in spec
    assert "collect_all('PyQt6')" in spec
    assert "COLLECT(" in spec
    assert "dist/" in gitignore and "build/" in gitignore


def test_release_script_collects_qt_plugins_in_one_folder() -> None:
    script = (PROJECT_ROOT / "build_release.ps1").read_text(encoding="utf-8")
    assert '--collect-all "PyQt6"' in script
    assert '--windowed' in script
    assert "dist\\StudyOS-AI\\StudyOS-AI.exe" in script


def test_development_data_paths_remain_inside_project() -> None:
    assert settings.data_directory == PROJECT_ROOT
    assert settings.backup_directory.parent == PROJECT_ROOT
    assert settings.export_directory.parent == PROJECT_ROOT
