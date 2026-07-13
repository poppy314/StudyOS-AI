"""Statistics 1.0 page."""

from __future__ import annotations

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import (
    QComboBox,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QScrollArea,
    QVBoxLayout,
    QWidget,
)

from services.statistics_service import StatisticsOverview, StatisticsService
from ui.components.statistics_insights_chart import StatisticsInsightsChart
from ui.components.study_trend_chart import StudyTrendChart


class StatisticsPage(QWidget):
    """Display range-aware statistics prepared by StatisticsService."""

    def __init__(self, statistics_service: StatisticsService, parent=None) -> None:
        super().__init__(parent)
        self.statistics_service = statistics_service
        self.metric_values: dict[str, QLabel] = {}
        self._build_ui()
        self.refresh()

    def _build_ui(self) -> None:
        content = QWidget()
        layout = QVBoxLayout(content)
        layout.setContentsMargins(28, 26, 28, 26)
        layout.setSpacing(18)

        title = QLabel("Statistics")
        title.setObjectName("pageTitle")
        self.range_selector = QComboBox()
        self.range_selector.addItem("Last 7 days", 7)
        self.range_selector.addItem("Last 30 days", 30)
        self.range_selector.currentIndexChanged.connect(self.refresh)

        header = QHBoxLayout()
        header.addWidget(title)
        header.addStretch()
        header.addWidget(self.range_selector)
        layout.addLayout(header)

        cards = QGridLayout()
        cards.setSpacing(14)
        for column, (key, label) in enumerate(
            (
                ("study_time", "Study time"),
                ("vocabulary", "Vocabulary"),
                ("reviews", "Reviews"),
                ("goal_rate", "Goal completion"),
            )
        ):
            value = QLabel("0")
            self.metric_values[key] = value
            cards.addWidget(self._stat_card(label, value), 0, column)
        layout.addLayout(cards)

        self.range_label = QLabel()
        self.range_label.setObjectName("mutedText")
        layout.addWidget(self.range_label)

        trend_title = QLabel("Study Trend")
        trend_title.setObjectName("sectionTitle")
        layout.addWidget(trend_title)
        self.study_chart = StudyTrendChart()
        self.study_chart.setMinimumHeight(250)
        layout.addWidget(self.study_chart)

        insight_title = QLabel("Learning Insights")
        insight_title.setObjectName("sectionTitle")
        layout.addWidget(insight_title)
        self.insights_chart = StatisticsInsightsChart()
        self.insights_chart.setMinimumHeight(520)
        layout.addWidget(self.insights_chart)
        layout.addStretch()

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        scroll.setWidget(content)

        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.addWidget(scroll)

    @staticmethod
    def _stat_card(title: str, value: QLabel) -> QFrame:
        card = QFrame()
        card.setObjectName("statCard")
        value.setObjectName("statValue")
        value.setAlignment(Qt.AlignmentFlag.AlignCenter)
        label = QLabel(title)
        label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        card_layout = QVBoxLayout(card)
        card_layout.addWidget(value)
        card_layout.addWidget(label)
        return card

    def refresh(self, index: int | None = None) -> None:
        del index
        days = self.range_selector.currentData()
        overview = self.statistics_service.get_statistics_overview(days)
        self._render_overview(overview)

    def _render_overview(self, overview: StatisticsOverview) -> None:
        self.metric_values["study_time"].setText(
            f"{overview.study_seconds // 60} min"
        )
        total_words = (
            overview.vocabulary_growth["English"]
            + overview.vocabulary_growth["Spanish"]
        )
        self.metric_values["vocabulary"].setText(str(total_words))
        self.metric_values["reviews"].setText(
            str(sum(overview.review_counts.values()))
        )
        self.metric_values["goal_rate"].setText(
            f"{overview.goal_analysis.completion_rate:g}%"
        )
        self.range_label.setText(
            f"{overview.start_date.isoformat()} — {overview.end_date.isoformat()}"
        )
        self.study_chart.render(overview.study_trend)
        self.insights_chart.render(overview)
