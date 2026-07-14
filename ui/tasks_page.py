"""Complete task management page backed exclusively by TaskService."""

from __future__ import annotations

from PyQt6.QtCore import QDate, Qt, pyqtSignal
from PyQt6.QtWidgets import (
    QComboBox,
    QDateEdit,
    QDialog,
    QDialogButtonBox,
    QFormLayout,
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

from database.models import Task
from services.task_service import TaskService


class TaskEditDialog(QDialog):
    def __init__(self, task: Task, parent=None) -> None:
        super().__init__(parent)
        self.setWindowTitle("Edit Task")
        self.title_input = QLineEdit(task.title)
        self.description_input = QTextEdit(task.description)
        self.subject_input = QComboBox()
        self.subject_input.addItems(TaskService.SUBJECTS)
        self.subject_input.setCurrentText(task.subject)
        self.duration_input = QSpinBox()
        self.duration_input.setRange(1, 1440)
        self.duration_input.setValue(task.duration_minutes)
        self.priority_input = QSpinBox()
        self.priority_input.setRange(1, 3)
        self.priority_input.setValue(task.priority)
        form = QFormLayout(self)
        form.addRow("Title", self.title_input)
        form.addRow("Description", self.description_input)
        form.addRow("Subject", self.subject_input)
        form.addRow("Duration (min)", self.duration_input)
        form.addRow("Priority", self.priority_input)
        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Save
            | QDialogButtonBox.StandardButton.Cancel
        )
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        form.addRow(buttons)

    def values(self) -> dict[str, object]:
        return {
            "title": self.title_input.text(),
            "description": self.description_input.toPlainText(),
            "subject": self.subject_input.currentText(),
            "duration_minutes": self.duration_input.value(),
            "priority": self.priority_input.value(),
        }


class CompletionNoteDialog(QDialog):
    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.setWindowTitle("Complete Task")
        self.note_input = QTextEdit()
        self.note_input.setPlaceholderText("What went well or remains unclear?")
        layout = QVBoxLayout(self)
        layout.addWidget(QLabel("Completion note"))
        layout.addWidget(self.note_input)
        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok
            | QDialogButtonBox.StandardButton.Cancel
        )
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)


class TasksPage(QWidget):
    tasks_changed = pyqtSignal()

    def __init__(self, task_service: TaskService, parent=None) -> None:
        super().__init__(parent)
        self.task_service = task_service
        self._build_ui()
        self.refresh()

    def _build_ui(self) -> None:
        root = QVBoxLayout(self)
        root.setContentsMargins(28, 26, 28, 26)
        root.setSpacing(14)
        heading = QLabel("Task Management")
        heading.setObjectName("pageTitle")
        root.addWidget(heading)

        filters = QHBoxLayout()
        self.date_filter = QDateEdit(QDate.currentDate())
        self.date_filter.setCalendarPopup(True)
        self.date_filter.setDisplayFormat("yyyy-MM-dd")
        self.date_filter.dateChanged.connect(self.refresh)
        self.status_filter = QComboBox()
        self.status_filter.addItems(("All", "pending", "completed"))
        self.status_filter.currentTextChanged.connect(self.refresh)
        self.all_dates_button = QPushButton("All Dates")
        self.all_dates_button.setCheckable(True)
        self.all_dates_button.setChecked(True)
        self.all_dates_button.toggled.connect(self._toggle_date_filter)
        filters.addWidget(self.date_filter)
        filters.addWidget(self.all_dates_button)
        filters.addWidget(self.status_filter)
        filters.addStretch()
        root.addLayout(filters)
        self.date_filter.setEnabled(False)

        self.table = QTableWidget(0, 7)
        self.table.setHorizontalHeaderLabels(
            ("Date", "Title", "Subject", "Minutes", "Priority", "Status", "Note")
        )
        self.table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.table.horizontalHeader().setStretchLastSection(True)
        self.table.doubleClicked.connect(self.edit_selected)
        root.addWidget(self.table, 1)

        actions = QHBoxLayout()
        actions.addStretch()
        edit_button = QPushButton("Edit")
        edit_button.clicked.connect(self.edit_selected)
        complete_button = QPushButton("Complete")
        complete_button.setObjectName("primaryButton")
        complete_button.clicked.connect(self.complete_selected)
        delete_button = QPushButton("Delete")
        delete_button.clicked.connect(self.delete_selected)
        actions.addWidget(edit_button)
        actions.addWidget(complete_button)
        actions.addWidget(delete_button)
        root.addLayout(actions)

    def refresh(self, *_args) -> None:
        task_date = None
        if not self.all_dates_button.isChecked():
            task_date = self.date_filter.date().toPyDate()
        status = self.status_filter.currentText()
        tasks = self.task_service.list_tasks(
            task_date=task_date,
            status=None if status == "All" else status,
        )
        self.table.setRowCount(len(tasks))
        for row, task in enumerate(tasks):
            values = (
                task.date.isoformat(),
                task.title,
                task.subject,
                str(task.duration_minutes),
                str(task.priority),
                task.status,
                task.completion_note,
            )
            for column, value in enumerate(values):
                item = QTableWidgetItem(value)
                if column == 0:
                    item.setData(Qt.ItemDataRole.UserRole, task.id)
                self.table.setItem(row, column, item)

    def edit_selected(self, *_args) -> None:
        task_id = self._selected_task_id()
        if task_id is None:
            return
        dialog = TaskEditDialog(self.task_service.get_task(task_id), self)
        if dialog.exec() == QDialog.DialogCode.Accepted:
            self.task_service.update_task(task_id, **dialog.values())
            self._changed()

    def complete_selected(self) -> None:
        task_id = self._selected_task_id()
        if task_id is None:
            return
        task = self.task_service.get_task(task_id)
        if task.status == "completed":
            return
        dialog = CompletionNoteDialog(self)
        if dialog.exec() == QDialog.DialogCode.Accepted:
            self.task_service.complete_task(
                task_id, dialog.note_input.toPlainText()
            )
            self._changed()

    def delete_selected(self) -> None:
        task_id = self._selected_task_id()
        if task_id is None:
            return
        answer = QMessageBox.question(self, "Delete Task", "Delete selected task?")
        if answer == QMessageBox.StandardButton.Yes:
            self.task_service.delete_task(task_id)
            self._changed()

    def _selected_task_id(self) -> int | None:
        row = self.table.currentRow()
        if row < 0:
            return None
        return int(self.table.item(row, 0).data(Qt.ItemDataRole.UserRole))

    def _toggle_date_filter(self, all_dates: bool) -> None:
        self.date_filter.setEnabled(not all_dates)
        self.refresh()

    def _changed(self) -> None:
        self.refresh()
        self.tasks_changed.emit()
