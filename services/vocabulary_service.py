"""Vocabulary library, CSV import, and review orchestration."""

from __future__ import annotations

import csv
import sqlite3
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

from database.db import DatabaseManager
from database.models import VocabularyWord
from modules.spaced_repetition import ReviewRating, calculate_review_schedule


SUPPORTED_LANGUAGES = ("English", "Spanish")
REQUIRED_CSV_COLUMNS = ("word", "meaning", "example", "language", "category")


@dataclass(frozen=True, slots=True)
class ImportResult:
    """Summary returned after a vocabulary CSV import."""

    imported: int
    skipped: int


class VocabularyService:
    """Manage vocabulary cards and apply spaced-repetition feedback."""

    def __init__(self, database: DatabaseManager) -> None:
        self.database = database

    def create_word(
        self,
        *,
        word: str,
        meaning: str,
        example: str = "",
        language: str,
        category: str = "",
        created_at: datetime | None = None,
    ) -> VocabularyWord:
        values = self._validate_word(word, meaning, example, language, category)
        next_review = created_at or datetime.now()

        try:
            with self.database.transaction() as connection:
                cursor = connection.execute(
                    """
                    INSERT INTO vocabulary_words
                        (word, meaning, example, language, category, next_review)
                    VALUES (?, ?, ?, ?, ?, ?)
                    """,
                    (*values, next_review.isoformat(timespec="seconds")),
                )
                word_id = cursor.lastrowid
        except sqlite3.IntegrityError as error:
            raise ValueError(
                f"The word '{values[0]}' already exists in {values[3]}"
            ) from error

        return self.get_word(word_id)  # type: ignore[arg-type]

    def import_csv(
        self,
        csv_path: str | Path,
        imported_at: datetime | None = None,
    ) -> ImportResult:
        """Import valid UTF-8 CSV rows atomically and skip existing cards."""
        path = Path(csv_path)
        if not path.is_file():
            raise ValueError(f"CSV file does not exist: {path}")

        rows: list[tuple[str, str, str, str, str]] = []
        with path.open("r", encoding="utf-8-sig", newline="") as csv_file:
            reader = csv.DictReader(csv_file)
            if reader.fieldnames is None or not set(REQUIRED_CSV_COLUMNS).issubset(
                reader.fieldnames
            ):
                raise ValueError(
                    "CSV must contain: " + ", ".join(REQUIRED_CSV_COLUMNS)
                )
            for line_number, row in enumerate(reader, start=2):
                try:
                    rows.append(
                        self._validate_word(
                            row["word"],
                            row["meaning"],
                            row["example"],
                            row["language"],
                            row["category"],
                        )
                    )
                except ValueError as error:
                    raise ValueError(f"CSV line {line_number}: {error}") from error

        due_at = (imported_at or datetime.now()).isoformat(timespec="seconds")
        imported = 0
        with self.database.transaction() as connection:
            for values in rows:
                cursor = connection.execute(
                    """
                    INSERT OR IGNORE INTO vocabulary_words
                        (word, meaning, example, language, category, next_review)
                    VALUES (?, ?, ?, ?, ?, ?)
                    """,
                    (*values, due_at),
                )
                imported += cursor.rowcount

        return ImportResult(imported=imported, skipped=len(rows) - imported)

    def get_word(self, word_id: int) -> VocabularyWord:
        row = self.database.connect().execute(
            "SELECT * FROM vocabulary_words WHERE id = ?", (word_id,)
        ).fetchone()
        if row is None:
            raise LookupError(f"Vocabulary word {word_id} does not exist")
        return VocabularyWord.from_row(row)

    def list_words(self) -> list[VocabularyWord]:
        rows = self.database.connect().execute(
            """
            SELECT * FROM vocabulary_words
            ORDER BY language, category, word COLLATE NOCASE
            """
        ).fetchall()
        return [VocabularyWord.from_row(row) for row in rows]

    def list_due_words(
        self,
        as_of: datetime | None = None,
        limit: int | None = None,
    ) -> list[VocabularyWord]:
        due_at = (as_of or datetime.now()).isoformat(timespec="seconds")
        query = """
            SELECT * FROM vocabulary_words
            WHERE next_review <= ?
            ORDER BY next_review, id
        """
        parameters: list[object] = [due_at]
        if limit is not None:
            if limit <= 0:
                return []
            query += " LIMIT ?"
            parameters.append(limit)
        rows = self.database.connect().execute(query, parameters).fetchall()
        return [VocabularyWord.from_row(row) for row in rows]

    def review_word(
        self,
        word_id: int,
        rating: ReviewRating,
        reviewed_at: datetime | None = None,
    ) -> VocabularyWord:
        word = self.get_word(word_id)
        schedule = calculate_review_schedule(
            rating=rating,
            review_count=word.review_count,
            ease_factor=word.ease_factor,
            interval=word.interval,
            reviewed_at=reviewed_at or datetime.now(),
        )
        with self.database.transaction() as connection:
            connection.execute(
                """
                UPDATE vocabulary_words
                SET review_count = ?, ease_factor = ?, interval = ?,
                    next_review = ?, last_review = ?
                WHERE id = ?
                """,
                (
                    schedule.review_count,
                    schedule.ease_factor,
                    schedule.interval,
                    schedule.next_review.isoformat(timespec="seconds"),
                    schedule.last_review.isoformat(timespec="seconds"),
                    word_id,
                ),
            )
        return self.get_word(word_id)

    @staticmethod
    def _validate_word(
        word: str,
        meaning: str,
        example: str,
        language: str,
        category: str,
    ) -> tuple[str, str, str, str, str]:
        clean_word = (word or "").strip()
        clean_meaning = (meaning or "").strip()
        normalized_language = (language or "").strip().title()
        if not clean_word:
            raise ValueError("word is required")
        if not clean_meaning:
            raise ValueError("meaning is required")
        if normalized_language not in SUPPORTED_LANGUAGES:
            raise ValueError("language must be English or Spanish")
        return (
            clean_word,
            clean_meaning,
            (example or "").strip(),
            normalized_language,
            (category or "").strip(),
        )
