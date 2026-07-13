from datetime import datetime, timedelta

import pytest

from database.db import DatabaseManager
from modules.spaced_repetition import ReviewRating, calculate_review_schedule
from services.vocabulary_service import VocabularyService


@pytest.fixture
def vocabulary_service(tmp_path):
    database = DatabaseManager(tmp_path / "vocabulary.db")
    database.initialize()
    service = VocabularyService(database)
    yield service
    database.close()


def test_csv_import(vocabulary_service: VocabularyService, tmp_path) -> None:
    csv_path = tmp_path / "words.csv"
    csv_path.write_text(
        "word,meaning,example,language,category\n"
        "resilient,able to recover quickly,She is resilient.,English,Adjectives\n"
        "hola,hello,Hola mundo.,Spanish,Greetings\n",
        encoding="utf-8",
    )

    result = vocabulary_service.import_csv(
        csv_path, imported_at=datetime(2026, 7, 13, 8, 0)
    )

    assert result.imported == 2
    assert result.skipped == 0
    assert {word.language for word in vocabulary_service.list_words()} == {
        "English",
        "Spanish",
    }


def test_word_creation(vocabulary_service: VocabularyService) -> None:
    created_at = datetime(2026, 7, 13, 9, 30)
    word = vocabulary_service.create_word(
        word="practicar",
        meaning="to practice",
        example="Quiero practicar español.",
        language="spanish",
        category="Verbs",
        created_at=created_at,
    )

    assert word.word == "practicar"
    assert word.language == "Spanish"
    assert word.category == "Verbs"
    assert word.review_count == 0
    assert word.next_review == created_at


def test_review_time_calculation() -> None:
    reviewed_at = datetime(2026, 7, 13, 10, 0)

    mastered = calculate_review_schedule(
        rating=ReviewRating.MASTERED,
        review_count=0,
        ease_factor=2.5,
        interval=0,
        reviewed_at=reviewed_at,
    )
    forgotten = calculate_review_schedule(
        rating=ReviewRating.FORGOT,
        review_count=4,
        ease_factor=2.5,
        interval=12,
        reviewed_at=reviewed_at,
    )

    assert mastered.interval == 1
    assert mastered.next_review == reviewed_at + timedelta(days=1)
    assert forgotten.review_count == 0
    assert forgotten.next_review == reviewed_at + timedelta(minutes=10)


def test_review_status_update(vocabulary_service: VocabularyService) -> None:
    reviewed_at = datetime(2026, 7, 13, 11, 0)
    word = vocabulary_service.create_word(
        word="focus",
        meaning="concentration",
        language="English",
        created_at=reviewed_at,
    )

    updated = vocabulary_service.review_word(
        word.id, ReviewRating.VAGUE, reviewed_at=reviewed_at
    )

    assert updated.review_count == 1
    assert updated.ease_factor == 2.35
    assert updated.interval == 0.5
    assert updated.last_review == reviewed_at
    assert updated.next_review == reviewed_at + timedelta(hours=12)
    assert vocabulary_service.list_due_words(as_of=reviewed_at) == []
