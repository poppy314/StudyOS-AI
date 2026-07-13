"""Main desktop window."""

from __future__ import annotations

from PyQt6.QtCore import Qt
from PyQt6.QtGui import QFont
from PyQt6.QtWidgets import QLabel, QMainWindow, QVBoxLayout, QWidget

from config.settings import AppSettings, settings


class MainWindow(QMainWindow):
    """Top-level window and future navigation shell for StudyOS AI."""

    def __init__(self, app_settings: AppSettings = settings) -> None:
        super().__init__()
        self.app_settings = app_settings
        self._configure_window()
        self._build_ui()

    def _configure_window(self) -> None:
        self.setWindowTitle(self.app_settings.app_name)
        self.resize(
            self.app_settings.window_width,
            self.app_settings.window_height,
        )

    def _build_ui(self) -> None:
        title = QLabel(self.app_settings.app_name)
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        title.setFont(QFont("", 28, QFont.Weight.Bold))

        subtitle = QLabel(self.app_settings.app_subtitle)
        subtitle.setAlignment(Qt.AlignmentFlag.AlignCenter)
        subtitle.setFont(QFont("", 13))

        layout = QVBoxLayout()
        layout.addStretch()
        layout.addWidget(title)
        layout.addWidget(subtitle)
        layout.addStretch()

        central_widget = QWidget()
        central_widget.setLayout(layout)
        self.setCentralWidget(central_widget)
