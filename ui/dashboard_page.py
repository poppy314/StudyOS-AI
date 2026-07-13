"""Dashboard overview page."""

from __future__ import annotations

from datetime import date

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QProgressBar,
    QScrollArea,
    QVBoxLayout,
    QWidget,
)

from database.models import Goal
from services.study_service import StudyService


class DashboardPage(QWidget):
    """Show the user's learning summary and current goals."""

    def __init__(self, study_service: StudyService, parent=None) -> None:
        super().__init__(parent)
        self.study_service = study_service
        self._build_ui()
        self.refresh()

    def _build_ui(self) -> None:
        self.greeting_label = QLabel("Welcome to StudyOS AI")
        self.greeting_label.setObjectName("pageTitle")

        self.days_value = QLabel("0")
        self.hours_value = QLabel("0")
        self.progress_value = QLabel("0%")

        cards = QHBoxLayout()
        cards.setSpacing(16)
        cards.addWidget(self._stat_card("Learning days", self.days_value))
        cards.addWidget(self._stat_card("Daily hours", self.hours_value))
        cards.addWidget(self._stat_card("Overall progress", self.progress_value))

        goals_heading = QLabel("Your goals")
        goals_heading.setObjectName("sectionTitle")

        self.goals_layout = QVBoxLayout()
        self.goals_layout.setSpacing(12)
        self.goals_layout.addStretch()

        goals_container = QWidget()
        goals_container.setLayout(self.goals_layout)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        scroll.setWidget(goals_container)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(28, 26, 28, 26)
        layout.setSpacing(20)
        layout.addWidget(self.greeting_label)
        layout.addLayout(cards)
        layout.addWidget(goals_heading)
        layout.addWidget(scroll, 1)

    @staticmethod
    def _stat_card(title: str, value_label: QLabel) -> QFrame:
        card = QFrame()
        card.setObjectName("statCard")
        value_label.setObjectName("statValue")
        value_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        title_label = QLabel(title)
        title_label.setAlignment(Qt.AlignmentFlag.AlignCenter)

        layout = QVBoxLayout(card)
        layout.addWidget(value_label)
        layout.addWidget(title_label)
        return card

    def refresh(self) -> None:
        user = self.study_service.get_user()
        goals = self.study_service.list_goals()

        if user is None:
            self.greeting_label.setText("Welcome to StudyOS AI")
            self.days_value.setText("0")
            self.hours_value.setText("0")
        else:
            learning_days = (date.today() - user.start_date).days + 1
            self.greeting_label.setText(f"Welcome back, {user.name}")
            self.days_value.setText(str(max(1, learning_days)))
            self.hours_value.setText(f"{user.daily_hours:g}")

        average_progress = round(
            sum(goal.progress for goal in goals) / len(goals)
        ) if goals else 0
        self.progress_value.setText(f"{average_progress}%")
        self._replace_goal_cards(goals)

    def _replace_goal_cards(self, goals: list[Goal]) -> None:
        while self.goals_layout.count() > 1:
            item = self.goals_layout.takeAt(0)
            widget = item.widget()
            if widget is not None:
                widget.deleteLater()

        if not goals:
            empty_label = QLabel("No goals yet. Add your first goal on the Goals page.")
            empty_label.setObjectName("mutedText")
            self.goals_layout.insertWidget(0, empty_label)
            return

        for index, goal in enumerate(goals):
            self.goals_layout.insertWidget(index, self._goal_card(goal))

    @staticmethod
    def _goal_card(goal: Goal) -> QFrame:
        card = QFrame()
        card.setObjectName("goalCard")

        title = QLabel(goal.title)
        title.setObjectName("goalTitle")
        progress_text = QLabel(f"{goal.progress}%")
        progress_bar = QProgressBar()
        progress_bar.setRange(0, 100)
        progress_bar.setValue(goal.progress)
        progress_bar.setTextVisible(False)

        header = QHBoxLayout()
        header.addWidget(title)
        header.addStretch()
        header.addWidget(progress_text)

        layout = QVBoxLayout(card)
        layout.addLayout(header)
        layout.addWidget(progress_bar)
        return card
