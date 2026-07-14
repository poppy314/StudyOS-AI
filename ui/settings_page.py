"""Personal settings, backup, restore, export, and demo-data controls."""

from __future__ import annotations

from PyQt6.QtCore import pyqtSignal
from PyQt6.QtWidgets import (
    QComboBox, QDoubleSpinBox, QFileDialog, QFormLayout, QGroupBox, QHBoxLayout,
    QLabel, QLineEdit, QMessageBox, QPushButton, QVBoxLayout, QWidget,
)

from services.backup_service import BackupService
from services.data_export_service import DataExportService
from services.demo_data_service import DemoDataService
from services.settings_service import SettingsService
from services.study_service import StudyService


class SettingsPage(QWidget):
    settings_changed = pyqtSignal()
    data_changed = pyqtSignal()

    def __init__(self, service: SettingsService, backup_service: BackupService,
                 export_service: DataExportService,
                 demo_service: DemoDataService) -> None:
        super().__init__()
        self.service = service
        self.backups = backup_service
        self.exports = export_service
        self.demo = demo_service
        self._build_ui()

    def _build_ui(self) -> None:
        title = QLabel("Settings")
        title.setObjectName("pageTitle")
        self.name_input = QLineEdit()
        self.hours_input = QDoubleSpinBox()
        self.hours_input.setRange(0.5, 24)
        self.hours_input.setSingleStep(0.5)
        self.english_input = self._combo(StudyService.LANGUAGE_LEVELS)
        self.spanish_input = self._combo(StudyService.LANGUAGE_LEVELS)
        self.focus_input = self._combo(StudyService.PRIMARY_FOCUSES)
        self.style_input = self._combo(StudyService.LEARNING_STYLES)
        self.language_input = self._combo(("English", "Spanish"))
        self.provider_input = QComboBox()
        self.provider_input.addItem("Mock", "mock")
        self.provider_input.addItem("OpenAI", "openai")
        self.key_status = QLabel()

        profile_group = QGroupBox("Personalization")
        form = QFormLayout(profile_group)
        for label, widget in (
            ("User name", self.name_input),
            ("Daily learning time", self.hours_input),
            ("English level", self.english_input),
            ("Spanish level", self.spanish_input),
            ("Primary focus", self.focus_input),
            ("Learning style", self.style_input),
            ("Default language", self.language_input),
            ("AI Provider", self.provider_input),
            ("API Key status", self.key_status),
        ):
            form.addRow(label, widget)
        save = QPushButton("Save Settings")
        save.setObjectName("primaryButton")
        save.clicked.connect(self.save)
        form.addRow("", save)

        data_group = QGroupBox("Data & Release Tools")
        data_layout = QVBoxLayout(data_group)
        buttons = QHBoxLayout()
        for text, slot in (
            ("Create Backup", self.create_backup),
            ("Restore Backup", self.restore_backup),
            ("Export JSON", self.export_json),
            ("Export CSV", self.export_csv),
            ("Load Demo Data", self.load_demo_data),
        ):
            button = QPushButton(text)
            button.clicked.connect(slot)
            buttons.addWidget(button)
        self.data_status = QLabel("Backups are validated before restore.")
        self.data_status.setObjectName("mutedText")
        data_layout.addLayout(buttons)
        data_layout.addWidget(self.data_status)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(32, 28, 32, 28)
        layout.addWidget(title)
        layout.addWidget(profile_group)
        layout.addWidget(data_group)
        layout.addStretch()

    @staticmethod
    def _combo(values) -> QComboBox:
        combo = QComboBox()
        combo.addItems(values)
        return combo

    def refresh(self) -> None:
        try:
            settings = self.service.get_settings()
        except LookupError:
            return
        profile = settings.profile
        self.name_input.setText(profile.name)
        self.hours_input.setValue(profile.daily_hours)
        self.english_input.setCurrentText(profile.english_level)
        self.spanish_input.setCurrentText(profile.spanish_level)
        self.focus_input.setCurrentText(profile.primary_focus)
        self.style_input.setCurrentText(profile.learning_style)
        self.language_input.setCurrentText(settings.default_language)
        self.provider_input.setCurrentIndex(
            self.provider_input.findData(settings.ai_provider)
        )
        self.key_status.setText(
            "Configured" if settings.api_key_configured else "Not configured"
        )

    def save(self) -> None:
        try:
            self.service.save_settings(
                name=self.name_input.text(),
                daily_hours=self.hours_input.value(),
                english_level=self.english_input.currentText(),
                spanish_level=self.spanish_input.currentText(),
                primary_focus=self.focus_input.currentText(),
                learning_style=self.style_input.currentText(),
                default_language=self.language_input.currentText(),
                ai_provider=self.provider_input.currentData(),
            )
        except (ValueError, LookupError) as error:
            QMessageBox.warning(self, "Settings", str(error))
            return
        self.refresh()
        self.settings_changed.emit()
        self.data_status.setText("Settings saved. Provider changes apply on restart.")

    def create_backup(self) -> None:
        default = str(self.backups.backup_directory / "studyos-backup.db")
        path, _ = QFileDialog.getSaveFileName(
            self, "Create Database Backup", default, "SQLite Database (*.db)"
        )
        if path:
            self._run_file_action(
                lambda: self.backups.create_backup(path), "Backup created"
            )

    def restore_backup(self) -> None:
        path, _ = QFileDialog.getOpenFileName(
            self, "Restore Database Backup", str(self.backups.backup_directory),
            "SQLite Database (*.db);;All Files (*)",
        )
        if not path:
            return
        answer = QMessageBox.question(
            self, "Restore backup",
            "Replace current data with this backup? A safety backup will be created first.",
        )
        if answer != QMessageBox.StandardButton.Yes:
            return
        try:
            safety = self.backups.restore_backup(path)
        except (OSError, ValueError) as error:
            QMessageBox.warning(self, "Restore failed", str(error))
            return
        self.refresh()
        self.data_changed.emit()
        suffix = f" Safety backup: {safety}" if safety else ""
        self.data_status.setText(f"Backup restored.{suffix}")

    def export_json(self) -> None:
        path, _ = QFileDialog.getSaveFileName(
            self, "Export StudyOS Data", "studyos-data.json", "JSON (*.json)"
        )
        if path:
            self._run_file_action(
                lambda: self.exports.export_json(path), "JSON export created"
            )

    def export_csv(self) -> None:
        path = QFileDialog.getExistingDirectory(self, "Choose CSV Export Folder")
        if path:
            self._run_file_action(
                lambda: self.exports.export_csv(path), "CSV export created"
            )

    def load_demo_data(self) -> None:
        answer = QMessageBox.question(
            self, "Load demo data",
            "Add the Release 1.0 demonstration dataset to this empty workspace?",
        )
        if answer != QMessageBox.StandardButton.Yes:
            return
        try:
            counts = self.demo.load_demo_data()
        except ValueError as error:
            QMessageBox.warning(self, "Demo data", str(error))
            return
        self.data_changed.emit()
        self.data_status.setText(
            "Demo data loaded: " + ", ".join(
                f"{value} {name}" for name, value in counts.items()
            )
        )

    def _run_file_action(self, action, success: str) -> None:
        try:
            path = action()
        except (OSError, ValueError) as error:
            QMessageBox.warning(self, "Data operation failed", str(error))
            return
        self.data_status.setText(f"{success}: {path}")
