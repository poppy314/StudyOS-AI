"""Vocabulary library and flash-card review interface."""

from __future__ import annotations

from functools import partial

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import (
    QFileDialog,
    QFrame,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QListWidget,
    QListWidgetItem,
    QMessageBox,
    QPushButton,
    QTabWidget,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from database.models import VocabularyWord
from modules.spaced_repetition import ReviewRating
from services.vocabulary_service import VocabularyService


class VocabularyPage(QWidget):
    """Review due vocabulary cards and inspect the imported word library."""

    def __init__(self, vocabulary_service: VocabularyService, parent=None) -> None:
        super().__init__(parent)
        self.vocabulary_service = vocabulary_service
        self.current_word: VocabularyWord | None = None
        self._build_ui()
        self.refresh()

    def _build_ui(self) -> None:
        page_title = QLabel("Vocabulary")
        page_title.setObjectName("pageTitle")

        import_button = QPushButton("Import CSV")
        import_button.setObjectName("primaryButton")
        import_button.clicked.connect(self._import_csv)

        header = QHBoxLayout()
        header.addWidget(page_title)
        header.addStretch()
        header.addWidget(import_button)

        tabs = QTabWidget()
        tabs.addTab(self._build_review_tab(), "Today's review")
        tabs.addTab(self._build_library_tab(), "Word library")

        layout = QVBoxLayout(self)
        layout.setContentsMargins(28, 26, 28, 26)
        layout.setSpacing(16)
        layout.addLayout(header)
        layout.addWidget(tabs, 1)

    def _build_review_tab(self) -> QWidget:
        tab = QWidget()
        self.due_count_label = QLabel("0 words due")
        self.due_count_label.setObjectName("sectionTitle")

        self.due_list = QListWidget()
        self.due_list.setMaximumWidth(230)
        self.due_list.currentItemChanged.connect(self._select_due_word)

        self.word_button = QPushButton("All caught up")
        self.word_button.setObjectName("wordCardButton")
        self.word_button.setMinimumHeight(150)
        self.word_button.clicked.connect(self._reveal_answer)

        self.meaning_label = QLabel()
        self.meaning_label.setWordWrap(True)
        self.example_label = QLabel()
        self.example_label.setWordWrap(True)
        self.category_label = QLabel()

        self.answer_panel = QWidget()
        answer_layout = QVBoxLayout(self.answer_panel)
        answer_layout.setContentsMargins(8, 8, 8, 8)
        answer_layout.addWidget(self.meaning_label)
        answer_layout.addWidget(self.example_label)
        answer_layout.addWidget(self.category_label)

        self.feedback_panel = QWidget()
        feedback_layout = QHBoxLayout(self.feedback_panel)
        feedback_layout.setContentsMargins(0, 0, 0, 0)
        for text, rating, object_name in (
            ("Forgot", ReviewRating.FORGOT, "forgotButton"),
            ("Vague", ReviewRating.VAGUE, "vagueButton"),
            ("Mastered", ReviewRating.MASTERED, "masteredButton"),
        ):
            button = QPushButton(text)
            button.setObjectName(object_name)
            button.clicked.connect(partial(self._submit_review, rating))
            feedback_layout.addWidget(button)

        card = QFrame()
        card.setObjectName("reviewCard")
        card_layout = QVBoxLayout(card)
        card_layout.setContentsMargins(28, 24, 28, 24)
        card_layout.setSpacing(16)
        card_layout.addWidget(self.word_button)
        card_layout.addWidget(self.answer_panel)
        card_layout.addStretch()
        card_layout.addWidget(self.feedback_panel)

        content = QHBoxLayout()
        content.setSpacing(18)
        content.addWidget(self.due_list)
        content.addWidget(card, 1)

        layout = QVBoxLayout(tab)
        layout.setContentsMargins(14, 18, 14, 14)
        layout.addWidget(self.due_count_label)
        layout.addLayout(content, 1)
        return tab

    def _build_library_tab(self) -> QWidget:
        tab = QWidget()
        hint = QLabel(
            "CSV columns: word, meaning, example, language, category "
            "(language: English or Spanish)"
        )
        hint.setObjectName("mutedText")

        self.library_table = QTableWidget(0, 7)
        self.library_table.setHorizontalHeaderLabels(
            [
                "Word",
                "Meaning",
                "Example",
                "Language",
                "Category",
                "Reviews",
                "Next review",
            ]
        )
        self.library_table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.library_table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.library_table.horizontalHeader().setSectionResizeMode(
            0, QHeaderView.ResizeMode.ResizeToContents
        )
        self.library_table.horizontalHeader().setSectionResizeMode(
            1, QHeaderView.ResizeMode.Stretch
        )
        self.library_table.horizontalHeader().setSectionResizeMode(
            2, QHeaderView.ResizeMode.Stretch
        )

        layout = QVBoxLayout(tab)
        layout.setContentsMargins(14, 18, 14, 14)
        layout.addWidget(hint)
        layout.addWidget(self.library_table, 1)
        return tab

    def refresh(self) -> None:
        self._refresh_due_words()
        self._refresh_library()

    def _refresh_due_words(self) -> None:
        due_words = self.vocabulary_service.list_due_words()
        self.due_list.clear()
        self.due_count_label.setText(f"{len(due_words)} words due today")
        for word in due_words:
            item = QListWidgetItem(f"{word.word}  ·  {word.language}")
            item.setData(Qt.ItemDataRole.UserRole, word.id)
            self.due_list.addItem(item)

        if due_words:
            self.due_list.setCurrentRow(0)
        else:
            self.current_word = None
            self.word_button.setText("All caught up")
            self.word_button.setEnabled(False)
            self.answer_panel.hide()
            self.feedback_panel.hide()

    def _refresh_library(self) -> None:
        words = self.vocabulary_service.list_words()
        self.library_table.setRowCount(len(words))
        for row, word in enumerate(words):
            values = (
                word.word,
                word.meaning,
                word.example,
                word.language,
                word.category,
                str(word.review_count),
                word.next_review.strftime("%Y-%m-%d %H:%M"),
            )
            for column, value in enumerate(values):
                self.library_table.setItem(row, column, QTableWidgetItem(value))

    def _select_due_word(
        self,
        current: QListWidgetItem | None,
        previous: QListWidgetItem | None,
    ) -> None:
        del previous
        if current is None:
            return
        word_id = current.data(Qt.ItemDataRole.UserRole)
        self.current_word = self.vocabulary_service.get_word(word_id)
        self.word_button.setText(self.current_word.word)
        self.word_button.setEnabled(True)
        self.answer_panel.hide()
        self.feedback_panel.hide()

    def _reveal_answer(self) -> None:
        if self.current_word is None:
            return
        self.meaning_label.setText(f"Meaning: {self.current_word.meaning}")
        example = self.current_word.example or "—"
        category = self.current_word.category or "Uncategorized"
        self.example_label.setText(f"Example: {example}")
        self.category_label.setText(
            f"Category: {category}  ·  Language: {self.current_word.language}"
        )
        self.answer_panel.show()
        self.feedback_panel.show()

    def _submit_review(self, rating: ReviewRating) -> None:
        if self.current_word is None:
            return
        self.vocabulary_service.review_word(self.current_word.id, rating)
        self.refresh()

    def _import_csv(self) -> None:
        file_path, _ = QFileDialog.getOpenFileName(
            self,
            "Import vocabulary CSV",
            "",
            "CSV files (*.csv);;All files (*)",
        )
        if not file_path:
            return
        try:
            result = self.vocabulary_service.import_csv(file_path)
        except (OSError, ValueError) as error:
            QMessageBox.warning(self, "Import failed", str(error))
            return

        self.refresh()
        QMessageBox.information(
            self,
            "Import complete",
            f"Imported: {result.imported}\nSkipped duplicates: {result.skipped}",
        )
