import json

import pytest

from database.db import DatabaseManager
from services.backup_service import BackupService
from services.data_export_service import DataExportService
from services.study_service import StudyService


@pytest.fixture
def data_context(tmp_path):
    database = DatabaseManager(tmp_path / "studyos.db")
    database.initialize()
    study = StudyService(database)
    study.create_user("学习者", 2)
    study.create_goal("Original goal", progress=25)
    yield database, study, BackupService(database, tmp_path / "backups")
    database.close()


def test_backup_is_consistent_and_restorable(data_context, tmp_path) -> None:
    database, study, backups = data_context
    backup = backups.create_backup()
    study.create_goal("Later goal")
    safety = backups.restore_backup(backup)
    assert safety is not None and safety.exists()
    assert [goal.title for goal in study.list_goals()] == ["Original goal"]
    assert database.connect().execute("PRAGMA quick_check").fetchone()[0] == "ok"


def test_invalid_backup_is_rejected(data_context, tmp_path) -> None:
    _, _, backups = data_context
    invalid = tmp_path / "invalid.db"
    invalid.write_text("not sqlite", encoding="utf-8")
    with pytest.raises(ValueError, match="valid SQLite"):
        backups.restore_backup(invalid)


def test_json_export_contains_versioned_personal_data(data_context, tmp_path) -> None:
    database, _, _ = data_context
    destination = DataExportService(database).export_json(tmp_path / "data.json")
    payload = json.loads(destination.read_text(encoding="utf-8"))
    assert payload["format_version"] == 1
    assert payload["schema_version"] == 7
    assert payload["tables"]["user_profile"][0]["name"] == "学习者"
    assert "schema_metadata" not in payload["tables"]


def test_csv_export_writes_every_supported_table(data_context, tmp_path) -> None:
    database, _, _ = data_context
    service = DataExportService(database)
    directory = service.export_csv(tmp_path / "csv")
    assert {path.stem for path in directory.glob("*.csv")} == set(service.TABLES)
    assert "学习者" in (directory / "user_profile.csv").read_text(encoding="utf-8-sig")
