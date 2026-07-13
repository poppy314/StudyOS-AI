"""Dashboard 2.0 daily mission and personal growth homepage."""

from __future__ import annotations

from collections.abc import Callable
from datetime import datetime

from PyQt6.QtWidgets import QFrame, QGridLayout, QLabel, QScrollArea, QVBoxLayout, QWidget

from services.growth_service import DashboardSummary, GrowthService
from services.study_service import StudyService
from services.task_service import TaskService
from ui.components.activity_list import ActivityList
from ui.components.dashboard_card import DashboardCard
from ui.components.growth_badge import GrowthBadge
from ui.components.progress_card import ProgressCard
from ui.components.study_trend_chart import StudyTrendChart
from ui.components.task_list import TaskList


class DashboardPage(QWidget):
    """Compose display components from service-provided data."""

    def __init__(
        self,
        study_service: StudyService,
        growth_service: GrowthService,
        task_service: TaskService | None = None,
        now_provider: Callable[[], datetime] | None = None,
        parent=None,
    ) -> None:
        super().__init__(parent)
        self.study_service = study_service
        self.growth_service = growth_service
        self.task_service = task_service or growth_service.tasks
        self._now_provider = now_provider or datetime.now
        self.metric_values: dict[str, QLabel] = {}
        self._build_ui()
        self.refresh()

    def _build_ui(self) -> None:
        content = QWidget()
        layout = QVBoxLayout(content)
        layout.setContentsMargins(28, 26, 28, 26)
        layout.setSpacing(18)

        self.greeting_label = QLabel("Welcome to StudyOS AI")
        self.greeting_label.setObjectName("pageTitle")
        layout.addWidget(self.greeting_label)

        self.growth_badge = GrowthBadge()
        self.level_label = self.growth_badge.level_label
        self.xp_label = self.growth_badge.xp_label
        self.xp_progress = self.growth_badge.progress
        layout.addWidget(self.growth_badge)

        mission_heading = QLabel("Today's Mission")
        mission_heading.setObjectName("sectionTitle")
        layout.addWidget(mission_heading)
        self.task_list = TaskList()
        self.task_list.task_completed.connect(self._complete_task)
        layout.addWidget(self.task_list)

        today_heading = QLabel("Today")
        today_heading.setObjectName("sectionTitle")
        layout.addWidget(today_heading)
        self.progress_card = ProgressCard()
        layout.addWidget(self.progress_card)

        metrics = QGridLayout()
        metrics.setHorizontalSpacing(14)
        metrics.setVerticalSpacing(14)
        definitions = (
            ("today_study", "Today's study"),
            ("week_study", "Last 7 days"),
            ("english_words", "English words"),
            ("spanish_words", "Spanish words"),
            ("review_count", "Vocabulary reviews"),
            ("goal_rate", "Goal completion"),
            ("streak", "Learning streak 🔥"),
        )
        for index, (key, title) in enumerate(definitions):
            card = DashboardCard(title)
            self.metric_values[key] = card.value_label
            metrics.addWidget(card, index // 4, index % 4)
        layout.addLayout(metrics)

        trend_heading = QLabel("Last 7 Days")
        trend_heading.setObjectName("sectionTitle")
        layout.addWidget(trend_heading)
        self.study_chart = StudyTrendChart()
        self.study_chart.setMinimumHeight(230)
        layout.addWidget(self.study_chart)

        activity_heading = QLabel("Recent Activity")
        activity_heading.setObjectName("sectionTitle")
        layout.addWidget(activity_heading)
        self.activity_list = ActivityList()
        layout.addWidget(self.activity_list)
        layout.addStretch()

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        scroll.setWidget(content)
        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.addWidget(scroll)

    def refresh(self) -> None:
        user = self.study_service.get_user()
        if user:
            self.greeting_label.setText(
                f"{self._greeting(self._now_provider().hour)} {user.name}"
            )
        else:
            self.greeting_label.setText("Welcome to StudyOS AI")
        self.task_list.set_tasks(self.task_service.get_today_tasks())
        self._render_summary(self.growth_service.get_dashboard_summary())

    def _complete_task(self, task_id: int) -> None:
        self.task_service.complete_task(task_id)
        self.refresh()

    def _render_summary(self, summary: DashboardSummary) -> None:
        today_minutes = summary.today_study_seconds // 60
        self.metric_values["today_study"].setText(f"{today_minutes} min")
        self.metric_values["week_study"].setText(
            f"{summary.week_study_seconds // 60} min"
        )
        self.metric_values["english_words"].setText(str(summary.english_words))
        self.metric_values["spanish_words"].setText(str(summary.spanish_words))
        self.metric_values["review_count"].setText(str(summary.review_count))
        self.metric_values["goal_rate"].setText(f"{summary.goal_completion_rate:g}%")
        day_label = "day" if summary.study_streak == 1 else "days"
        self.metric_values["streak"].setText(f"{summary.study_streak} {day_label}")
        self.progress_card.set_data(
            today_minutes, summary.review_count, summary.goal_completion_rate
        )
        self.growth_badge.set_growth(summary.growth)
        self.study_chart.render(summary.study_trend)
        self.activity_list.set_activities(summary.recent_activities)

    @staticmethod
    def _greeting(hour: int) -> str:
        if hour < 12:
            return "Good Morning"
        if hour < 18:
            return "Good Afternoon"
        return "Good Evening"
