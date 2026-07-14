"""Central application settings."""

from __future__ import annotations

from dataclasses import dataclass
import os
from pathlib import Path
import sys


PROJECT_ROOT = Path(__file__).resolve().parent.parent


def _default_data_directory() -> Path:
    if getattr(sys, "frozen", False):
        local_app_data = Path(os.environ.get("LOCALAPPDATA", Path.home()))
        return local_app_data / "StudyOS AI"
    return PROJECT_ROOT


DATA_DIRECTORY = _default_data_directory()


@dataclass(frozen=True, slots=True)
class AppSettings:
    """Immutable settings shared by infrastructure and UI layers."""

    app_name: str = "StudyOS AI"
    app_subtitle: str = "Personal Learning Operating System"
    app_version: str = "1.0.0"
    window_width: int = 960
    window_height: int = 640
    data_directory: Path = DATA_DIRECTORY
    database_path: Path = DATA_DIRECTORY / "studyos.db"
    log_directory: Path = DATA_DIRECTORY / "logs"
    backup_directory: Path = DATA_DIRECTORY / "backups"
    export_directory: Path = DATA_DIRECTORY / "exports"
    log_file_name: str = "studyos.log"
    log_level: str = "INFO"

    @property
    def log_file_path(self) -> Path:
        """Return the complete path of the application log file."""
        return self.log_directory / self.log_file_name


settings = AppSettings()
