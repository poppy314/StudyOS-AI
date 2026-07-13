"""Infrastructure-level database model definitions.

Business models will be added in later sprints within their owning modules.
"""

from __future__ import annotations

from dataclasses import dataclass


CURRENT_SCHEMA_VERSION = 1

SCHEMA_METADATA_TABLE_SQL = """
CREATE TABLE IF NOT EXISTS schema_metadata (
    version INTEGER PRIMARY KEY,
    applied_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
)
"""


@dataclass(frozen=True, slots=True)
class SchemaMetadata:
    """Represents an applied database schema version."""

    version: int
    applied_at: str
