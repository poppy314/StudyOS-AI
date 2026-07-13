"""Dashboard 2.0 personal growth homepage."""

from __future__ import annotations

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import (
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QProgressBar,
    QScrollArea,
    QVBoxLayout,
    QWidget,
)

from services.growth_service import DashboardSummary, GrowthService
from services.statistics_service import RecentActivity
from services.study_service import StudyService
from ui.components.study_trend_chart import StudyTrendChart


class DashboardPage(QWidget):
    """Display statistics and growth data prepared by service classes."""

    def __init__(
        self,
        study_service: StudyService,
        growth_service: GrowthService,
        parent=None,
    ) -> None:
        super().__init__(parent)
        self.study_service = study_service
        self.growth_service = growth_service
        self.metric_values: dict[str, QLabel] = {}
        self._build_ui()
        self.refresh()

    def _build_ui(self) -> None:
        content = QWidget()
        content_layout = QVBoxLayout(content)
        content_layout.setContentsMargins(28, 26, 28, 26)
        content_layout.setSpacing(20)

        self.greeting_label = QLabel("Welcome to StudyOS AI")
        self.greeting_label.setObjectName("pageTitle")
        content_layout.addWidget(self.greeting_label)

        content_layout.addWidget(self._build_growth_card())

        progress_heading = QLabel("Today's Progress")
        progress_heading.setObjectName("sectionTitle")
        content_layout.addWidget(progress_heading)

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
            ("streak", "Study streak"),
        )
        for index, (key, title) in enumerate(definitions):
            value = QLabel("0")
            self.metric_values[key] = value
            metrics.addWidget(self._stat_card(title, value), index // 4, index % 4)
        content_layout.addLayout(metrics)

        trend_heading = QLabel("Last 7 Days")
        trend_heading.setObjectName("sectionTitle")
        content_layout.addWidget(trend_heading)
        self.study_chart = StudyTrendChart()
        self.study_chart.setMinimumHeight(230)
        content_layout.addWidget(self.study_chart)

        activity_heading = QLabel("Recent Activity")
        activity_heading.setObjectName("sectionTitle")
        content_layout.addWidget(activity_heading)
        self.activity_layout = QVBoxLayout()
        self.activity_layout.setSpacing(10)
        content_layout.addLayout(self.activity_layout)
        content_layout.addStretch()

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        scroll.setWidget(content)

        root_layout = QVBoxLayout(self)
        root_layout.setContentsMargins(0, 0, 0, 0)
        root_layout.addWidget(scroll)

    def _build_growth_card(self) -> QFrame:
        card = QFrame()
        card.setObjectName("growthCard")
        self.level_label = QLabel("Lv1 Beginner")
        self.level_label.setObjectName("growthLevel")
        self.xp_label = QLabel("0 XP")
        self.xp_label.setAlignment(Qt.AlignmentFlag.AlignRight)
        self.xp_progress = QProgressBar()
        self.xp_progress.setRange(0, 100)
        self.xp_progress.setTextVisible(False)

        header = QHBoxLayout()
        header.addWidget(self.level_label)
        header.addStretch()
        header.addWidget(self.xp_label)

        layout = QVBoxLayout(card)
        layout.setContentsMargins(20, 18, 20, 18)
        layout.addLayout(header)
        layout.addWidget(self.xp_progress)
        return card

    @staticmethod
    def _stat_card(title: str, value_label: QLabel) -> QFrame:
        card = QFrame()
        card.setObjectName("statCard")
        value_label.setObjectName("statValue")
        value_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        title_label = QLabel(title)
        title_label.setAlignment(Qt.AlignmentFlag.AlignCenter)

        layout = QVBoxLayout(card)
        layout.setContentsMargins(12, 14, 12, 14)
        layout.addWidget(value_label)
        layout.addWidget(title_label)
        return card

    def refresh(self) -> None:
        user = self.study_service.get_user()
        self.greeting_label.setText(
            f"Welcome back, {user.name}" if user else "Welcome to StudyOS AI"
        )
        summary = self.growth_service.get_dashboard_summary()
        self._render_summary(summary)

    def _render_summary(self, summary: DashboardSummary) -> None:
        self.metric_values["today_study"].setText(
            self._format_minutes(summary.today_study_seconds)
        )
        self.metric_values["week_study"].setText(
            self._format_minutes(summary.week_study_seconds)
        )
        self.metric_values["english_words"].setText(str(summary.english_words))
        self.metric_values["spanish_words"].setText(str(summary.spanish_words))
        self.metric_values["review_count"].setText(str(summary.review_count))
        self.metric_values["goal_rate"].setText(
            f"{summary.goal_completion_rate:g}%"
        )
        day_label = "day" if summary.study_streak == 1 else "days"
        self.metric_values["streak"].setText(
            f"{summary.study_streak} {day_label}"
        )

        growth = summary.growth
        self.level_label.setText(f"Lv{growth.level} {growth.name}")
        self.xp_label.setText(f"{growth.total_xp} XP")
        self.xp_progress.setValue(growth.progress_percent)
        self.study_chart.render(summary.study_trend)
        self._render_activities(summary.recent_activities)

    def _render_activities(self, activities: list[RecentActivity]) -> None:
        while self.activity_layout.count():
            item = self.activity_layout.takeAt(0)
            widget = item.widget()
            if widget is not None:
                widget.deleteLater()

        if not activities:
            label = QLabel("No learning activity yet.")
            label.setObjectName("mutedText")
            self.activity_layout.addWidget(label)
            return

        for activity in activities:
            self.activity_layout.addWidget(self._activity_card(activity))

    @staticmethod
    def _activity_card(activity: RecentActivity) -> QFrame:
        card = QFrame()
        card.setObjectName("activityCard")
        date_label = QLabel(activity.occurred_at.strftime("%m-%d"))
        date_label.setObjectName("activityDate")
        type_label = QLabel(activity.activity_type)
        type_label.setObjectName("goalTitle")
        detail_label = QLabel(f"{activity.title} · {activity.detail}")
        detail_label.setObjectName("mutedText")

        layout = QHBoxLayout(card)
        layout.addWidget(date_label)
        layout.addWidget(type_label)
        layout.addWidget(detail_label, 1)
        return card

    @staticmethod
    def _format_minutes(seconds: int) -> str:
        return f"{seconds // 60} min"
