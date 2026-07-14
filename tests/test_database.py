import sqlite3

import pytest

from database.db import DatabaseManager
from database.models import CURRENT_SCHEMA_VERSION


@pytest.fixture
def database(tmp_path):
    manager = DatabaseManager(tmp_path / "test.db")
    yield manager
    manager.close()


def test_initialize_creates_schema_metadata(database: DatabaseManager) -> None:
    database.initialize()

    row = database.connect().execute(
        "SELECT version FROM schema_metadata"
    ).fetchone()

    assert row is not None
    assert row["version"] == CURRENT_SCHEMA_VERSION
    tables = {
        item["name"]
        for item in database.connect().execute(
            "SELECT name FROM sqlite_master WHERE type = 'table'"
        ).fetchall()
    }
    assert {
        "user_profile",
        "goals",
        "vocabulary_words",
        "study_materials",
        "study_sessions",
        "tasks",
        "daily_plans",
    }.issubset(tables)


def test_initialize_is_idempotent(database: DatabaseManager) -> None:
    database.initialize()
    database.initialize()

    row = database.connect().execute(
        "SELECT COUNT(*) AS count FROM schema_metadata"
    ).fetchone()

    assert row["count"] == 1


def test_transaction_commits(database: DatabaseManager) -> None:
    database.initialize()
    with database.transaction() as connection:
        connection.execute("CREATE TABLE sample (value TEXT NOT NULL)")
        connection.execute("INSERT INTO sample (value) VALUES (?)", ("saved",))

    row = database.connect().execute("SELECT value FROM sample").fetchone()
    assert row["value"] == "saved"


def test_transaction_rolls_back_on_error(database: DatabaseManager) -> None:
    database.initialize()
    database.connect().execute("CREATE TABLE sample (value TEXT NOT NULL)")
    database.connect().commit()

    with pytest.raises(sqlite3.IntegrityError):
        with database.transaction() as connection:
            connection.execute("INSERT INTO sample (value) VALUES (?)", ("temporary",))
            connection.execute("INSERT INTO sample (value) VALUES (NULL)")

    row = database.connect().execute(
        "SELECT COUNT(*) AS count FROM sample"
    ).fetchone()
    assert row["count"] == 0
