"""Goal creation and progress management page."""

from __future__ import annotations

from datetime import date

from PyQt6.QtCore import QDate, Qt, pyqtSignal
from PyQt6.QtWidgets import (
    QComboBox,
    QDateEdit,
    QFormLayout,
    QHeaderView,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QSpinBox,
    QTableWidget,
    QTableWidgetItem,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)

from services.study_service import StudyService


PRIORITY_LABELS = {1: "Low", 2: "Medium", 3: "High"}


class GoalsPage(QWidget):
    """Create goals, inspect stored data, and update completion progress."""

    goals_changed = pyqtSignal()

    def __init__(self, study_service: StudyService, parent=None) -> None:
        super().__init__(parent)
        self.study_service = study_service
        self._build_ui()
        self.refresh()

    def _build_ui(self) -> None:
        title = QLabel("Goals")
        title.setObjectName("pageTitle")

        self.title_input = QLineEdit()
        self.title_input.setPlaceholderText("What do you want to achieve?")
        self.description_input = QTextEdit()
        self.description_input.setMaximumHeight(72)

        self.target_date_input = QDateEdit()
        self.target_date_input.setCalendarPopup(True)
        self.target_date_input.setDate(QDate.currentDate().addMonths(3))
        self.target_date_input.setDisplayFormat("yyyy-MM-dd")

        self.priority_input = QComboBox()
        self.priority_input.addItem("Low", 1)
        self.priority_input.addItem("Medium", 2)
        self.priority_input.addItem("High", 3)
        self.priority_input.setCurrentIndex(1)

        add_button = QPushButton("Add goal")
        add_button.setObjectName("primaryButton")
        add_button.clicked.connect(self._add_goal)

        form = QFormLayout()
        form.addRow("Title", self.title_input)
        form.addRow("Description", self.description_input)
        form.addRow("Target date", self.target_date_input)
        form.addRow("Priority", self.priority_input)
        form.addRow("", add_button)

        self.goals_table = QTableWidget(0, 5)
        self.goals_table.setHorizontalHeaderLabels(
            ["Goal", "Description", "Target date", "Progress", "Priority"]
        )
        self.goals_table.setSelectionBehavior(
            QTableWidget.SelectionBehavior.SelectRows
        )
        self.goals_table.setSelectionMode(QTableWidget.SelectionMode.SingleSelection)
        self.goals_table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.goals_table.horizontalHeader().setStretchLastSection(True)
        self.goals_table.horizontalHeader().setSectionResizeMode(
            0, QHeaderView.ResizeMode.Stretch
        )
        self.goals_table.horizontalHeader().setSectionResizeMode(
            1, QHeaderView.ResizeMode.Stretch
        )

        self.progress_input = QSpinBox()
        self.progress_input.setRange(0, 100)
        self.progress_input.setSuffix("%")
        update_button = QPushButton("Update selected goal")
        update_button.clicked.connect(self._update_progress)

        progress_row = QHBoxLayout()
        progress_row.addWidget(QLabel("Progress"))
        progress_row.addWidget(self.progress_input)
        progress_row.addWidget(update_button)
        progress_row.addStretch()

        layout = QVBoxLayout(self)
        layout.setContentsMargins(28, 26, 28, 26)
        layout.setSpacing(16)
        layout.addWidget(title)
        layout.addLayout(form)
        layout.addWidget(self.goals_table, 1)
        layout.addLayout(progress_row)

    def refresh(self) -> None:
        goals = self.study_service.list_goals()
        self.goals_table.setRowCount(len(goals))
        for row_index, goal in enumerate(goals):
            title_item = QTableWidgetItem(goal.title)
            title_item.setData(Qt.ItemDataRole.UserRole, goal.id)
            values = (
                title_item,
                QTableWidgetItem(goal.description),
                QTableWidgetItem(
                    goal.target_date.isoformat() if goal.target_date else "—"
                ),
                QTableWidgetItem(f"{goal.progress}%"),
                QTableWidgetItem(PRIORITY_LABELS[goal.priority]),
            )
            for column, item in enumerate(values):
                self.goals_table.setItem(row_index, column, item)

    def _add_goal(self) -> None:
        selected_date = self.target_date_input.date()
        target_date = date(
            selected_date.year(), selected_date.month(), selected_date.day()
        )
        try:
            self.study_service.create_goal(
                title=self.title_input.text(),
                description=self.description_input.toPlainText(),
                target_date=target_date,
                priority=self.priority_input.currentData(),
            )
        except ValueError as error:
            QMessageBox.warning(self, "Cannot add goal", str(error))
            return

        self.title_input.clear()
        self.description_input.clear()
        self.refresh()
        self.goals_changed.emit()

    def _update_progress(self) -> None:
        selected_row = self.goals_table.currentRow()
        if selected_row < 0:
            QMessageBox.information(self, "Select a goal", "Choose a goal first.")
            return

        goal_id = self.goals_table.item(selected_row, 0).data(
            Qt.ItemDataRole.UserRole
        )
        try:
            self.study_service.update_goal_progress(
                goal_id, self.progress_input.value()
            )
        except (ValueError, LookupError) as error:
            QMessageBox.warning(self, "Cannot update goal", str(error))
            return

        self.refresh()
        self.goals_changed.emit()
