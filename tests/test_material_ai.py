import os
from datetime import datetime

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pytest

from config.qt_runtime import prepare_qt_runtime

prepare_qt_runtime()

from PyQt6.QtWidgets import QApplication

from database.db import DatabaseManager
from services.ai.mock_provider import MockAIProvider
from services.ai.provider import AIProvider, MaterialInsight, PlanItem
from services.ai.response_parser import PlanResponseParser
from services.material_ai_service import MaterialAIService
from services.study_room_service import StudyRoomService
from services.task_service import TaskService
from services.vocabulary_service import VocabularyService
from ui.components.material_analysis_worker import MaterialAnalysisWorker
from ui.study_room_page import StudyRoomPage


NOW = datetime(2026, 7, 14, 12, 0)


class BrokenMaterialProvider(AIProvider):
    def generate_plan(self, context):
        return []

    def analyze_material(self, text):
        raise TimeoutError("provider timeout")


@pytest.fixture(scope="module")
def qapp():
    app = QApplication.instance() or QApplication([])
    yield app


@pytest.fixture
def material_context(tmp_path):
    database = DatabaseManager(tmp_path / "material-ai.db")
    database.initialize()
    vocabulary = VocabularyService(database)
    study_room = StudyRoomService(database, vocabulary)
    tasks = TaskService(database, now_provider=lambda: NOW)
    source = tmp_path / "transformer-notes.txt"
    source.write_text(
        "Transformer attention uses queries, keys, and values. "
        "Attention supports contextual representation learning.",
        encoding="utf-8",
    )
    material = study_room.import_material(source, imported_at=NOW)
    yield database, study_room, tasks, material
    database.close()


def _valid_response() -> dict[str, object]:
    return {
        "title": "Transformer Notes",
        "summary": "An introduction to attention.",
        "keywords": ["attention", "transformer"],
        "difficulty": "Intermediate",
        "learning_steps": ["Read", "Summarize"],
        "recommended_tasks": [
            {
                "title": "Draw attention diagram",
                "subject": "AI",
                "duration_minutes": 30,
                "priority": "high",
                "description": "Label queries, keys, and values.",
            }
        ],
    }


def test_material_response_parser_builds_insight() -> None:
    insight = PlanResponseParser().validate_material_analysis(_valid_response())

    assert insight.title == "Transformer Notes"
    assert insight.difficulty == "Intermediate"
    assert insight.keywords == ["attention", "transformer"]
    assert insight.recommended_tasks[0].subject == "AI"


def test_invalid_material_response_uses_fallback() -> None:
    fallback = MaterialInsight(
        "Fallback",
        "Local summary",
        ["local"],
        "Beginner",
        ["Read"],
        [PlanItem("Review", "Other", 20)],
    )

    insight = PlanResponseParser().parse_material_analysis(
        '{"title": "missing fields"}', lambda: fallback
    )

    assert insight is fallback


def test_mock_material_insight_generation(material_context) -> None:
    _, study_room, tasks, material = material_context
    service = MaterialAIService(study_room, MockAIProvider(), tasks)

    insight = service.analyze_material(material.id)

    assert insight.summary
    assert insight.keywords
    assert insight.learning_steps
    assert insight.recommended_tasks


def test_provider_failure_does_not_break_material_analysis(material_context) -> None:
    _, study_room, tasks, material = material_context
    service = MaterialAIService(study_room, BrokenMaterialProvider(), tasks)

    insight = service.analyze_material(material.id)

    assert insight.title == material.title
    assert insight.summary.startswith("Transformer attention")


def test_recommended_tasks_are_saved(material_context) -> None:
    _, study_room, tasks, material = material_context
    service = MaterialAIService(study_room, MockAIProvider(), tasks)
    insight = service.analyze_material(material.id)

    created = service.create_recommended_tasks(insight, material.id)

    assert len(created) == len(insight.recommended_tasks)
    assert all(task.status == "pending" for task in created)
    assert material.title in created[0].description


def test_analysis_worker_emits_result(material_context) -> None:
    _, study_room, tasks, material = material_context
    service = MaterialAIService(study_room, MockAIProvider(), tasks)
    worker = MaterialAnalysisWorker(service, material.id)
    results = []
    worker.finished.connect(results.append)

    worker.run()

    assert len(results) == 1
    assert isinstance(results[0], MaterialInsight)


def test_study_room_ai_controls_are_safe_offscreen(
    qapp, material_context
) -> None:
    _, study_room, tasks, material = material_context
    service = MaterialAIService(study_room, MockAIProvider(), tasks)
    page = StudyRoomPage(study_room, service)

    assert page.current_material is not None
    assert page.ai_analysis_button.isEnabled()
    insight = service.analyze_material(material.id)
    page._show_material_insight(insight)

    assert page.insight_dialog is not None
    assert page.insight_dialog.insight.title == insight.title
    page.insight_dialog.close()
    page.deleteLater()
