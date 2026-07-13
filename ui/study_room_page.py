"""Study material reader, TTS controls, and session tracking."""

from __future__ import annotations

from datetime import datetime

from PyQt6.QtCore import Qt, QTimer
from PyQt6.QtTextToSpeech import QTextToSpeech
from PyQt6.QtWidgets import (
    QFileDialog,
    QHBoxLayout,
    QLabel,
    QListWidget,
    QListWidgetItem,
    QMessageBox,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from database.models import StudyMaterial, StudySession
from services.study_room_service import StudyRoomService
from ui.components.selectable_text import SelectableTextBrowser
from ui.word_dialog import AddWordDialog


class StudyRoomPage(QWidget):
    """Import and read local materials inside a timed learning session."""

    def __init__(self, study_room_service: StudyRoomService, parent=None) -> None:
        super().__init__(parent)
        self.study_room_service = study_room_service
        self.current_material: StudyMaterial | None = None
        self.active_session: StudySession | None = None
        self.tts = QTextToSpeech(self)
        self.session_timer = QTimer(self)
        self.session_timer.setInterval(1000)
        self.session_timer.timeout.connect(self._update_session_label)
        self._build_ui()
        self.tts.stateChanged.connect(self._on_tts_state_changed)
        self.refresh()

    def _build_ui(self) -> None:
        page_title = QLabel("Study Room")
        page_title.setObjectName("pageTitle")
        import_button = QPushButton("Import TXT / Markdown")
        import_button.setObjectName("primaryButton")
        import_button.clicked.connect(self._import_material)

        header = QHBoxLayout()
        header.addWidget(page_title)
        header.addStretch()
        header.addWidget(import_button)

        self.material_list = QListWidget()
        self.material_list.setMaximumWidth(240)
        self.material_list.currentItemChanged.connect(self._select_material)

        self.material_title = QLabel("Select a learning material")
        self.material_title.setObjectName("sectionTitle")
        self.session_label = QLabel("No active session")
        self.session_label.setObjectName("mutedText")

        self.start_button = QPushButton("Start learning")
        self.start_button.setObjectName("primaryButton")
        self.start_button.clicked.connect(self._start_session)
        self.end_button = QPushButton("End learning")
        self.end_button.clicked.connect(self._end_session)
        self.tts_button = QPushButton("Read aloud")
        self.tts_button.clicked.connect(self._toggle_tts)

        controls = QHBoxLayout()
        controls.addWidget(self.start_button)
        controls.addWidget(self.end_button)
        controls.addWidget(self.tts_button)
        controls.addStretch()

        self.reader = SelectableTextBrowser()
        self.reader.setOpenExternalLinks(False)
        self.reader.setPlaceholderText(
            "Import a TXT or Markdown file, then select a single word to add it "
            "to your vocabulary library."
        )
        self.reader.word_selected.connect(self._open_word_dialog)

        reader_layout = QVBoxLayout()
        reader_layout.addWidget(self.material_title)
        reader_layout.addWidget(self.session_label)
        reader_layout.addLayout(controls)
        reader_layout.addWidget(self.reader, 1)

        content = QHBoxLayout()
        content.setSpacing(18)
        content.addWidget(self.material_list)
        content.addLayout(reader_layout, 1)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(28, 26, 28, 26)
        layout.setSpacing(16)
        layout.addLayout(header)
        layout.addLayout(content, 1)

    def refresh(self) -> None:
        selected_id = self.current_material.id if self.current_material else None
        materials = self.study_room_service.list_materials()
        self.material_list.clear()
        selected_row = 0
        for row, material in enumerate(materials):
            item = QListWidgetItem(f"{material.title}\n{material.file_type}")
            item.setData(Qt.ItemDataRole.UserRole, material.id)
            self.material_list.addItem(item)
            if material.id == selected_id:
                selected_row = row

        if materials:
            self.material_list.setCurrentRow(selected_row)
        else:
            self.current_material = None
            self.reader.clear()

        self.active_session = self.study_room_service.get_active_session()
        self._sync_session_controls()

    def _select_material(
        self,
        current: QListWidgetItem | None,
        previous: QListWidgetItem | None,
    ) -> None:
        del previous
        if current is None:
            return
        material_id = current.data(Qt.ItemDataRole.UserRole)
        self.current_material = self.study_room_service.get_material(material_id)
        self.material_title.setText(self.current_material.title)
        if self.current_material.file_type == "Markdown":
            self.reader.setMarkdown(self.current_material.content)
        else:
            self.reader.setPlainText(self.current_material.content)
        self.start_button.setEnabled(self.active_session is None)
        self.tts_button.setEnabled(bool(self.reader.toPlainText().strip()))

    def _import_material(self) -> None:
        file_path, _ = QFileDialog.getOpenFileName(
            self,
            "Import study material",
            "",
            "Text and Markdown (*.txt *.md *.markdown);;All files (*)",
        )
        if not file_path:
            return
        try:
            material = self.study_room_service.import_material(file_path)
        except (OSError, ValueError) as error:
            QMessageBox.warning(self, "Import failed", str(error))
            return
        self.current_material = material
        self.refresh()

    def _start_session(self) -> None:
        if self.current_material is None:
            QMessageBox.information(
                self, "Select a material", "Choose a learning material first."
            )
            return
        try:
            self.active_session = self.study_room_service.start_session(
                self.current_material.id
            )
        except ValueError as error:
            QMessageBox.warning(self, "Cannot start session", str(error))
            return
        self._sync_session_controls()

    def _end_session(self) -> None:
        if self.active_session is None:
            return
        session = self.study_room_service.end_session(self.active_session.id)
        self.active_session = None
        self._sync_session_controls()
        minutes, seconds = divmod(session.duration_seconds or 0, 60)
        QMessageBox.information(
            self,
            "Session complete",
            f"Study time: {minutes}m {seconds}s",
        )

    def _sync_session_controls(self) -> None:
        is_active = self.active_session is not None
        self.start_button.setEnabled(not is_active and self.current_material is not None)
        self.end_button.setEnabled(is_active)
        if is_active:
            self.session_timer.start()
            self._update_session_label()
        else:
            self.session_timer.stop()
            self.session_label.setText("No active session")

    def _update_session_label(self) -> None:
        if self.active_session is None:
            return
        elapsed = max(
            0, int((datetime.now() - self.active_session.start_time).total_seconds())
        )
        hours, remainder = divmod(elapsed, 3600)
        minutes, seconds = divmod(remainder, 60)
        self.session_label.setText(
            f"Learning session · {hours:02d}:{minutes:02d}:{seconds:02d}"
        )

    def _toggle_tts(self) -> None:
        if self.tts.state() == QTextToSpeech.State.Speaking:
            self.tts.stop()
            return
        text = self.reader.toPlainText().strip()
        if not text:
            return
        if self.tts.state() == QTextToSpeech.State.Error:
            QMessageBox.warning(
                self, "TTS unavailable", "No working system speech engine was found."
            )
            return
        self.tts.say(text)

    def _on_tts_state_changed(self, state: QTextToSpeech.State) -> None:
        self.tts_button.setText(
            "Stop reading" if state == QTextToSpeech.State.Speaking else "Read aloud"
        )

    def _open_word_dialog(self, word: str) -> None:
        dialog = AddWordDialog(word, self.study_room_service, self)
        dialog.exec()
