"""Dialog for adding a selected reading word to the vocabulary library."""

from __future__ import annotations

from PyQt6.QtWidgets import (
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QFormLayout,
    QLineEdit,
    QMessageBox,
    QTextEdit,
    QVBoxLayout,
)

from services.study_room_service import StudyRoomService


class AddWordDialog(QDialog):
    """Collect local vocabulary details without an external dictionary."""

    def __init__(
        self,
        word: str,
        study_room_service: StudyRoomService,
        parent=None,
    ) -> None:
        super().__init__(parent)
        self.word = word
        self.study_room_service = study_room_service
        self.setWindowTitle("Add word to vocabulary")
        self.setMinimumWidth(420)
        self._build_ui()

    def _build_ui(self) -> None:
        self.word_input = QLineEdit(self.word)
        self.word_input.setReadOnly(True)
        self.meaning_input = QLineEdit()
        self.meaning_input.setPlaceholderText("Enter the meaning")
        self.example_input = QTextEdit()
        self.example_input.setPlaceholderText("Enter an example sentence")
        self.example_input.setMaximumHeight(90)
        self.language_input = QComboBox()
        self.language_input.addItems(["English", "Spanish"])

        form = QFormLayout()
        form.addRow("Word", self.word_input)
        form.addRow("Meaning", self.meaning_input)
        form.addRow("Example", self.example_input)
        form.addRow("Language", self.language_input)

        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Save
            | QDialogButtonBox.StandardButton.Cancel
        )
        buttons.button(QDialogButtonBox.StandardButton.Save).setText(
            "Add to vocabulary"
        )
        buttons.accepted.connect(self._save)
        buttons.rejected.connect(self.reject)

        layout = QVBoxLayout(self)
        layout.addLayout(form)
        layout.addWidget(buttons)

    def _save(self) -> None:
        try:
            self.study_room_service.add_word_to_vocabulary(
                word=self.word,
                meaning=self.meaning_input.text(),
                example=self.example_input.toPlainText(),
                language=self.language_input.currentText(),
            )
        except ValueError as error:
            QMessageBox.warning(self, "Cannot add word", str(error))
            return
        self.accept()
