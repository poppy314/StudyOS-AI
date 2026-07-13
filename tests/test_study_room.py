from datetime import datetime, timedelta

import pytest

from database.db import DatabaseManager
from services.study_room_service import StudyRoomService
from services.vocabulary_service import VocabularyService


@pytest.fixture
def study_room_service(tmp_path):
    database = DatabaseManager(tmp_path / "study-room.db")
    database.initialize()
    vocabulary_service = VocabularyService(database)
    service = StudyRoomService(database, vocabulary_service)
    yield service
    database.close()


def test_file_import(study_room_service: StudyRoomService, tmp_path) -> None:
    source = tmp_path / "learning-notes.md"
    source.write_text("# Learning\n\nPractice every day.", encoding="utf-8")

    material = study_room_service.import_material(
        source, imported_at=datetime(2026, 7, 13, 8, 0)
    )

    assert material.title == "learning-notes"
    assert material.file_type == "Markdown"
    assert material.source_path == str(source.resolve())
    assert len(study_room_service.list_materials()) == 1


def test_material_read(study_room_service: StudyRoomService, tmp_path) -> None:
    source = tmp_path / "chapter.txt"
    source.write_text("Language learning through context.", encoding="utf-8")
    imported = study_room_service.import_material(source)

    material = study_room_service.get_material(imported.id)

    assert material.content == "Language learning through context."
    assert material.file_type == "TXT"


def test_session_record(study_room_service: StudyRoomService, tmp_path) -> None:
    source = tmp_path / "session.txt"
    source.write_text("Focused reading.", encoding="utf-8")
    material = study_room_service.import_material(source)
    started_at = datetime(2026, 7, 13, 9, 0)

    active = study_room_service.start_session(material.id, started_at=started_at)
    completed = study_room_service.end_session(
        active.id, ended_at=started_at + timedelta(minutes=25, seconds=10)
    )

    assert completed.material_id == material.id
    assert completed.start_time == started_at
    assert completed.end_time == started_at + timedelta(minutes=25, seconds=10)
    assert completed.duration_seconds == 1510
    assert study_room_service.get_active_session() is None


def test_selected_word_added_to_vocabulary(
    study_room_service: StudyRoomService,
) -> None:
    word = study_room_service.add_word_to_vocabulary(
        word="aprender",
        meaning="to learn",
        example="Quiero aprender español.",
        language="Spanish",
    )

    stored_words = study_room_service.vocabulary_service.list_words()
    assert word.category == "Study Room"
    assert stored_words == [word]
