"""Central application settings."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parent.parent


@dataclass(frozen=True, slots=True)
class AppSettings:
    """Immutable settings shared by infrastructure and UI layers."""

    app_name: str = "StudyOS AI"
    app_subtitle: str = "Personal Learning Operating System"
    app_version: str = "0.10.0"
    window_width: int = 960
    window_height: int = 640
    database_path: Path = PROJECT_ROOT / "studyos.db"
    log_directory: Path = PROJECT_ROOT / "logs"
    log_file_name: str = "studyos.log"
    log_level: str = "INFO"

    @property
    def log_file_path(self) -> Path:
        """Return the complete path of the application log file."""
        return self.log_directory / self.log_file_name


settings = AppSettings()
