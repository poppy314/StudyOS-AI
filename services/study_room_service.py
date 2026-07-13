"""Local study materials, reading sessions, and vocabulary capture."""

from __future__ import annotations

from datetime import datetime
from pathlib import Path

from database.db import DatabaseManager
from database.models import StudyMaterial, StudySession, VocabularyWord
from services.vocabulary_service import VocabularyService


SUPPORTED_MATERIAL_TYPES = {
    ".txt": "TXT",
    ".md": "Markdown",
    ".markdown": "Markdown",
}


class StudyRoomService:
    """Coordinate imported reading materials and timed study sessions."""

    def __init__(
        self,
        database: DatabaseManager,
        vocabulary_service: VocabularyService,
    ) -> None:
        self.database = database
        self.vocabulary_service = vocabulary_service

    def import_material(
        self,
        file_path: str | Path,
        imported_at: datetime | None = None,
    ) -> StudyMaterial:
        path = Path(file_path).expanduser().resolve()
        file_type = SUPPORTED_MATERIAL_TYPES.get(path.suffix.lower())
        if file_type is None:
            raise ValueError("Only TXT and Markdown files are supported")
        if not path.is_file():
            raise ValueError(f"Study file does not exist: {path}")

        try:
            content = path.read_text(encoding="utf-8-sig")
        except UnicodeDecodeError as error:
            raise ValueError("Study files must use UTF-8 encoding") from error

        timestamp = imported_at or datetime.now()
        with self.database.transaction() as connection:
            cursor = connection.execute(
                """
                INSERT INTO study_materials
                    (title, source_path, file_type, content, imported_at)
                VALUES (?, ?, ?, ?, ?)
                """,
                (
                    path.stem,
                    str(path),
                    file_type,
                    content,
                    timestamp.isoformat(timespec="seconds"),
                ),
            )
            material_id = cursor.lastrowid
        return self.get_material(material_id)  # type: ignore[arg-type]

    def get_material(self, material_id: int) -> StudyMaterial:
        row = self.database.connect().execute(
            "SELECT * FROM study_materials WHERE id = ?", (material_id,)
        ).fetchone()
        if row is None:
            raise LookupError(f"Study material {material_id} does not exist")
        return StudyMaterial.from_row(row)

    def list_materials(self) -> list[StudyMaterial]:
        rows = self.database.connect().execute(
            "SELECT * FROM study_materials ORDER BY imported_at DESC, id DESC"
        ).fetchall()
        return [StudyMaterial.from_row(row) for row in rows]

    def start_session(
        self,
        material_id: int,
        started_at: datetime | None = None,
    ) -> StudySession:
        self.get_material(material_id)
        if self.get_active_session() is not None:
            raise ValueError("End the active study session before starting another")

        timestamp = started_at or datetime.now()
        with self.database.transaction() as connection:
            cursor = connection.execute(
                """
                INSERT INTO study_sessions (material_id, start_time)
                VALUES (?, ?)
                """,
                (material_id, timestamp.isoformat(timespec="seconds")),
            )
            session_id = cursor.lastrowid
        return self.get_session(session_id)  # type: ignore[arg-type]

    def end_session(
        self,
        session_id: int,
        ended_at: datetime | None = None,
    ) -> StudySession:
        session = self.get_session(session_id)
        if session.end_time is not None:
            raise ValueError("Study session has already ended")

        timestamp = ended_at or datetime.now()
        duration = int((timestamp - session.start_time).total_seconds())
        if duration < 0:
            raise ValueError("Session end time cannot be before its start time")

        with self.database.transaction() as connection:
            connection.execute(
                """
                UPDATE study_sessions
                SET end_time = ?, duration_seconds = ?
                WHERE id = ?
                """,
                (timestamp.isoformat(timespec="seconds"), duration, session_id),
            )
        return self.get_session(session_id)

    def get_session(self, session_id: int) -> StudySession:
        row = self.database.connect().execute(
            "SELECT * FROM study_sessions WHERE id = ?", (session_id,)
        ).fetchone()
        if row is None:
            raise LookupError(f"Study session {session_id} does not exist")
        return StudySession.from_row(row)

    def get_active_session(self) -> StudySession | None:
        row = self.database.connect().execute(
            """
            SELECT * FROM study_sessions
            WHERE end_time IS NULL
            ORDER BY start_time DESC, id DESC
            LIMIT 1
            """
        ).fetchone()
        return StudySession.from_row(row) if row else None

    def list_sessions(self) -> list[StudySession]:
        rows = self.database.connect().execute(
            "SELECT * FROM study_sessions ORDER BY start_time DESC, id DESC"
        ).fetchall()
        return [StudySession.from_row(row) for row in rows]

    def add_word_to_vocabulary(
        self,
        *,
        word: str,
        meaning: str,
        example: str,
        language: str,
    ) -> VocabularyWord:
        """Add a selected reading word through the existing vocabulary service."""
        return self.vocabulary_service.create_word(
            word=word,
            meaning=meaning,
            example=example,
            language=language,
            category="Study Room",
        )
