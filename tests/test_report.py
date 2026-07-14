from datetime import datetime

from database.db import DatabaseManager
from services.growth_service import GrowthService
from services.report_service import ReportService
from services.statistics_service import StatisticsService
from services.study_service import StudyService
from services.task_service import TaskService


def _services(tmp_path):
    database = DatabaseManager(tmp_path / "report.db"); database.initialize()
    study = StudyService(database); statistics = StatisticsService(database)
    tasks = TaskService(database); growth = GrowthService(statistics, tasks)
    return database, study, statistics, tasks, ReportService(study, statistics, growth, tasks)


def test_empty_report_has_actionable_empty_state(tmp_path) -> None:
    database, _, _, _, report = _services(tmp_path)
    markdown = report.generate_markdown()
    assert "StudyOS AI Growth Report" in markdown
    assert "Start your first learning session" in markdown
    database.close()


def test_report_contains_learning_growth_sections(tmp_path) -> None:
    database, study, statistics, tasks, report = _services(tmp_path)
    study.create_user("Yuting", 2); study.create_goal("AI Project", progress=60)
    task = tasks.create_task("Train model", subject="AI", duration_minutes=45, xp_reward=20); tasks.complete_task(task.id)
    connection = database.connect()
    material_id = connection.execute("INSERT INTO study_materials (title, source_path, file_type, content, imported_at) VALUES ('Paper','paper.txt','TXT','text',?)", (datetime.now().isoformat(timespec="seconds"),)).lastrowid
    connection.execute("INSERT INTO study_sessions (material_id,start_time,end_time,duration_seconds) VALUES (?,?,?,?)", (material_id, "2026-07-14T09:00:00", "2026-07-14T10:00:00", 3600)); connection.commit()
    markdown = report.generate_markdown()
    assert "Learner: Yuting" in markdown and "AI: 45 min" in markdown
    assert "AI project progress: 60.0%" in markdown and "XP: 80" in markdown
    database.close()


def test_markdown_report_exports_utf8_file(tmp_path) -> None:
    database, study, _, _, report = _services(tmp_path); study.create_user("学习者", 1)
    output = report.export_markdown(tmp_path / "exports" / "growth.md")
    assert output.exists() and "学习者" in output.read_text(encoding="utf-8")
    database.close()
