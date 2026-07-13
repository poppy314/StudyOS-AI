"""Checkable list of today's learning tasks."""

from PyQt6.QtCore import pyqtSignal
from PyQt6.QtWidgets import QCheckBox, QHBoxLayout, QLabel, QVBoxLayout, QWidget

from database.models import Task


class TaskList(QWidget):
    task_completed = pyqtSignal(int)

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.items_layout = QVBoxLayout(self)
        self.items_layout.setContentsMargins(0, 0, 0, 0)
        self.items_layout.setSpacing(8)
        self.checkboxes: dict[int, QCheckBox] = {}

    def set_tasks(self, tasks: list[Task]) -> None:
        self._clear()
        if not tasks:
            label = QLabel("No tasks scheduled for today.")
            label.setObjectName("mutedText")
            self.items_layout.addWidget(label)
            return

        for task in tasks:
            row = QWidget()
            checkbox = QCheckBox(task.title)
            checkbox.setChecked(task.status == "completed")
            checkbox.setEnabled(task.status != "completed")
            checkbox.toggled.connect(
                lambda checked, task_id=task.id: self._on_toggled(task_id, checked)
            )
            detail = QLabel(
                f"{task.subject} · {task.duration_minutes} min · +{task.xp_reward} XP"
            )
            detail.setObjectName("mutedText")
            layout = QHBoxLayout(row)
            layout.setContentsMargins(6, 3, 6, 3)
            layout.addWidget(checkbox, 1)
            layout.addWidget(detail)
            self.items_layout.addWidget(row)
            self.checkboxes[task.id] = checkbox

    def task_count(self) -> int:
        return len(self.checkboxes)

    def _on_toggled(self, task_id: int, checked: bool) -> None:
        if checked:
            self.task_completed.emit(task_id)

    def _clear(self) -> None:
        self.checkboxes.clear()
        while self.items_layout.count():
            item = self.items_layout.takeAt(0)
            if item.widget() is not None:
                item.widget().deleteLater()
