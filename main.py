"""StudyOS AI application entry point."""

from __future__ import annotations

import logging
import sys

from config.logging_config import configure_logging
from config.ai_config import AIConfig
from config.qt_runtime import prepare_qt_runtime
from config.settings import settings
from database.db import DatabaseManager
from services.growth_service import GrowthService
from services.ai.factory import create_ai_provider
from services.learning_context_service import LearningContextService
from services.material_ai_service import MaterialAIService
from services.planner_service import PlannerService
from services.statistics_service import StatisticsService
from services.study_room_service import StudyRoomService
from services.study_service import StudyService
from services.task_service import TaskService
from services.vocabulary_service import VocabularyService


# Prepare native Windows libraries before importing any PyQt6 module.
prepare_qt_runtime()

from PyQt6.QtWidgets import QApplication  # noqa: E402

from ui.main_window import MainWindow  # noqa: E402


def run() -> int:
    """Initialize infrastructure and start the desktop application."""
    configure_logging()
    logger = logging.getLogger(__name__)
    database = DatabaseManager(settings.database_path)

    try:
        database.initialize()

        app = QApplication(sys.argv)
        app.setApplicationName(settings.app_name)
        app.setApplicationVersion(settings.app_version)

        study_service = StudyService(database)
        vocabulary_service = VocabularyService(database)
        study_room_service = StudyRoomService(database, vocabulary_service)
        statistics_service = StatisticsService(database)
        task_service = TaskService(database)
        growth_service = GrowthService(statistics_service, task_service)
        ai_provider = create_ai_provider(AIConfig.from_env())
        context_service = LearningContextService(
            study_service,
            vocabulary_service,
            task_service,
            statistics_service,
        )
        planner_service = PlannerService(
            context_service, ai_provider, task_service
        )
        material_ai_service = MaterialAIService(
            study_room_service, ai_provider, task_service
        )
        window = MainWindow(
            study_service,
            vocabulary_service,
            study_room_service,
            growth_service,
            statistics_service,
            task_service,
            planner_service,
            material_ai_service,
        )
        if window.startup_cancelled:
            logger.info("First-run setup was cancelled")
            return 0
        window.show()
        logger.info("%s started", settings.app_name)
        return app.exec()
    except Exception:
        logger.exception("Application failed to start")
        return 1
    finally:
        database.close()


if __name__ == "__main__":
    raise SystemExit(run())
