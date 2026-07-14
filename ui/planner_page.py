"""Editable provider-neutral daily learning planner page."""

from __future__ import annotations

from PyQt6.QtCore import pyqtSignal
from PyQt6.QtWidgets import (
    QComboBox,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QScrollArea,
    QSpinBox,
    QVBoxLayout,
    QWidget,
)

from services.ai.provider import PlanItem
from services.planner_service import PlannerService
from services.task_service import TaskService


class PlanItemEditor(QFrame):
    delete_requested = pyqtSignal(object)

    def __init__(self, item: PlanItem, parent=None) -> None:
        super().__init__(parent)
        self.setObjectName("plannerCard")
        self.title_input = QLineEdit(item.title)
        self.subject_input = QComboBox()
        self.subject_input.addItems(TaskService.SUBJECTS)
        self.subject_input.setCurrentText(item.subject)
        self.duration_input = QSpinBox()
        self.duration_input.setRange(1, 1440)
        self.duration_input.setValue(item.duration_minutes)
        self.priority_input = QComboBox()
        self.priority_input.addItems(("high", "medium", "low"))
        self.priority_input.setCurrentText(item.priority)
        self.description = item.description
        delete_button = QPushButton("Delete")
        delete_button.clicked.connect(lambda: self.delete_requested.emit(self))
        layout = QHBoxLayout(self)
        layout.addWidget(self.title_input, 2)
        layout.addWidget(self.subject_input)
        layout.addWidget(self.duration_input)
        layout.addWidget(QLabel("min"))
        layout.addWidget(self.priority_input)
        layout.addWidget(delete_button)

    def to_plan_item(self) -> PlanItem:
        return PlanItem(
            self.title_input.text().strip(),
            self.subject_input.currentText(),
            self.duration_input.value(),
            self.priority_input.currentText(),
            self.description,
        )


class PlannerPage(QWidget):
    tasks_created = pyqtSignal()

    def __init__(self, planner_service: PlannerService, parent=None) -> None:
        super().__init__(parent)
        self.planner_service = planner_service
        self.current_plan: list[PlanItem] = []
        self.editors: list[PlanItemEditor] = []
        self._build_ui()
        self.regenerate()

    def _build_ui(self) -> None:
        content = QWidget()
        layout = QVBoxLayout(content)
        layout.setContentsMargins(28, 26, 28, 26)
        layout.setSpacing(16)
        heading = QLabel("Today's AI Plan")
        heading.setObjectName("pageTitle")
        layout.addWidget(heading)
        subtitle = QLabel("Generated locally; adjust the plan before accepting it.")
        subtitle.setObjectName("mutedText")
        layout.addWidget(subtitle)
        self.plan_layout = QVBoxLayout()
        self.plan_layout.setSpacing(10)
        layout.addLayout(self.plan_layout)

        actions = QHBoxLayout()
        self.add_button = QPushButton("Add Task")
        self.add_button.clicked.connect(self.add_plan_item)
        self.regenerate_button = QPushButton("Regenerate")
        self.regenerate_button.clicked.connect(self.regenerate)
        self.accept_button = QPushButton("Accept Plan")
        self.accept_button.setObjectName("primaryButton")
        self.accept_button.clicked.connect(self.accept_plan)
        actions.addWidget(self.add_button)
        actions.addStretch()
        actions.addWidget(self.regenerate_button)
        actions.addWidget(self.accept_button)
        layout.addLayout(actions)
        self.status_label = QLabel("")
        self.status_label.setObjectName("mutedText")
        layout.addWidget(self.status_label)
        layout.addStretch()

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        scroll.setWidget(content)
        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.addWidget(scroll)

    def refresh(self) -> None:
        self.regenerate()

    def regenerate(self) -> None:
        self.current_plan = self.planner_service.generate_daily_plan()
        self._render_plan(self.current_plan)
        self.accept_button.setEnabled(bool(self.editors))
        self.status_label.setText(
            "AI unavailable, switched to offline mode"
            if self.planner_service.last_fallback_used else ""
        )

    def add_plan_item(self) -> None:
        self._add_editor(PlanItem("New learning task", "Other", 30))
        self.accept_button.setEnabled(True)

    def accept_plan(self) -> None:
        final_plan = [editor.to_plan_item() for editor in self.editors]
        try:
            created = self.planner_service.accept_plan(final_plan)
        except ValueError as error:
            self.status_label.setText(str(error))
            return
        self.current_plan = final_plan
        self.accept_button.setEnabled(False)
        self.status_label.setText(f"Added {len(created)} tasks to today's mission.")
        self.tasks_created.emit()

    def remove_editor(self, editor: PlanItemEditor) -> None:
        if editor in self.editors:
            self.editors.remove(editor)
            self.plan_layout.removeWidget(editor)
            editor.deleteLater()
        self.accept_button.setEnabled(bool(self.editors))

    def _render_plan(self, plan: list[PlanItem]) -> None:
        while self.plan_layout.count():
            item = self.plan_layout.takeAt(0)
            if item.widget() is not None:
                item.widget().deleteLater()
        self.editors.clear()
        for item in plan:
            self._add_editor(item)
        if not plan:
            empty = QLabel("No plan items are needed today. Add one if desired.")
            empty.setObjectName("mutedText")
            self.plan_layout.addWidget(empty)

    def _add_editor(self, item: PlanItem) -> None:
        editor = PlanItemEditor(item)
        editor.delete_requested.connect(self.remove_editor)
        self.editors.append(editor)
        self.plan_layout.addWidget(editor)
