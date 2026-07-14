"""Provider-neutral daily learning planner page."""

from __future__ import annotations

from PyQt6.QtCore import pyqtSignal
from PyQt6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QScrollArea,
    QVBoxLayout,
    QWidget,
)

from services.ai.provider import PlanItem
from services.planner_service import PlannerService


class PlannerPage(QWidget):
    tasks_created = pyqtSignal()

    def __init__(self, planner_service: PlannerService, parent=None) -> None:
        super().__init__(parent)
        self.planner_service = planner_service
        self.current_plan: list[PlanItem] = []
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
        subtitle = QLabel("Generated locally by the rule planner — no AI API required.")
        subtitle.setObjectName("mutedText")
        layout.addWidget(subtitle)

        self.plan_layout = QVBoxLayout()
        self.plan_layout.setSpacing(10)
        layout.addLayout(self.plan_layout)

        actions = QHBoxLayout()
        actions.addStretch()
        self.regenerate_button = QPushButton("Regenerate")
        self.regenerate_button.clicked.connect(self.regenerate)
        self.accept_button = QPushButton("Accept Plan")
        self.accept_button.setObjectName("primaryButton")
        self.accept_button.clicked.connect(self.accept_plan)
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
        self._render_plan()
        self.accept_button.setEnabled(bool(self.current_plan))
        self.status_label.setText("")

    def accept_plan(self) -> None:
        created = self.planner_service.accept_plan(self.current_plan)
        self.accept_button.setEnabled(False)
        self.status_label.setText(f"Added {len(created)} tasks to today's mission.")
        self.tasks_created.emit()

    def _render_plan(self) -> None:
        while self.plan_layout.count():
            item = self.plan_layout.takeAt(0)
            if item.widget() is not None:
                item.widget().deleteLater()

        if not self.current_plan:
            empty = QLabel("No plan items are needed today.")
            empty.setObjectName("mutedText")
            self.plan_layout.addWidget(empty)
            return
        for item in self.current_plan:
            self.plan_layout.addWidget(self._plan_card(item))

    @staticmethod
    def _plan_card(item: PlanItem) -> QFrame:
        card = QFrame()
        card.setObjectName("plannerCard")
        priority = QLabel(f"🔥 {item.priority.title()} Priority")
        priority.setObjectName("plannerPriority")
        title = QLabel(item.title)
        title.setObjectName("goalTitle")
        details = QLabel(f"{item.subject} · {item.duration_minutes} min")
        details.setObjectName("mutedText")
        layout = QVBoxLayout(card)
        layout.setContentsMargins(16, 13, 16, 13)
        layout.addWidget(priority)
        layout.addWidget(title)
        layout.addWidget(details)
        return card
